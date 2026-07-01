from flask import Flask, jsonify, render_template
import yfinance as yf
import pandas as pd
import pandas_ta as ta

app = Flask(__name__)

# ── Config ────────────────────────────────────────────────────────────────────
DEFAULT_SYMBOL = "BTC-USD"

TIMEFRAMES = {
    "15m":  {"period": "5d",  "interval": "15m"},
    "30m":  {"period": "10d", "interval": "30m"},
    "1H":   {"period": "30d", "interval": "1h"},
    "4H":   {"period": "60d", "interval": "4h"},
    "1D":   {"period": "1y",  "interval": "1d"},
    "1W":   {"period": "5y",  "interval": "1wk"},
}

EMA_FAST  = 24
EMA_MID   = 52
EMA_SLOW  = 104
RSI_LEN   = 14
RSI_OB    = 70
RSI_OS    = 30
MACD_FAST = 12
MACD_SLOW = 26
MACD_SIG  = 9

# ── Signal logic ──────────────────────────────────────────────────────────────
def analyze(df):
    if df is None or len(df) < EMA_SLOW:
        return None

    close = df["Close"]

    # EMA trend
    e_fast = ta.ema(close, length=EMA_FAST)
    e_mid  = ta.ema(close, length=EMA_MID)
    e_slow = ta.ema(close, length=EMA_SLOW)

    last_close = float(close.iloc[-1])
    lef = float(e_fast.iloc[-1])
    lem = float(e_mid.iloc[-1])
    les = float(e_slow.iloc[-1])

    trend_bull = last_close > lef > lem > les
    trend_bear = last_close < lef < lem < les
    trend_score = 1 if trend_bull else (-1 if trend_bear else 0)

    # RSI
    rsi = ta.rsi(close, length=RSI_LEN)
    rsi_val = float(rsi.iloc[-1])

    # MACD — DIF = macd line, DEA = signal line
    macd_df = ta.macd(close, fast=MACD_FAST, slow=MACD_SLOW, signal=MACD_SIG)
    dif = float(macd_df.iloc[-1, 0])   # MACD_{fast}_{slow}_{sig}
    dea = float(macd_df.iloc[-1, 1])   # MACDs_...

    both_bull = dif > 0 and dea > 0
    both_bear = dif < 0 and dea < 0

    mom_bull = rsi_val > 50 and rsi_val < RSI_OB and both_bull
    mom_bear = rsi_val < 50 and rsi_val > RSI_OS and both_bear
    mom_score = 1 if mom_bull else (-1 if mom_bear else 0)

    combined = trend_score + mom_score  # -2 to +2

    # MACD zone label
    if both_bull:
        macd_zone = "DIF▲DEA"
        macd_side = "bull"
    elif both_bear:
        macd_zone = "DIF▼DEA"
        macd_side = "bear"
    else:
        macd_zone = "Mixed"
        macd_side = "neutral"

    bias_map = {2: "Strong Bull", 1: "Bullish", 0: "Neutral", -1: "Bearish", -2: "Strong Bear"}
    bias_side_map = {2: "bull", 1: "bull", 0: "neutral", -1: "bear", -2: "bear"}

    return {
        "bias":       bias_map.get(combined, "Neutral"),
        "bias_side":  bias_side_map.get(combined, "neutral"),
        "trend":      trend_score,
        "mom":        mom_score,
        "rsi":        round(rsi_val, 1),
        "macd_zone":  macd_zone,
        "macd_side":  macd_side,
        "dif":        round(dif, 6),
        "dea":        round(dea, 6),
        "ema_fast":   round(lef, 4),
        "ema_mid":    round(lem, 4),
        "ema_slow":   round(les, 4),
        "score":      combined,
    }

# ── Routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/summary")
def summary():
    return summary_for(DEFAULT_SYMBOL)

@app.route("/api/summary/<symbol>")
def summary_for(symbol):
    results = {}
    errors  = []

    for label, cfg in TIMEFRAMES.items():
        try:
            df = yf.download(
                symbol,
                period=cfg["period"],
                interval=cfg["interval"],
                progress=False,
                auto_adjust=True,
            )
            if df.empty:
                errors.append(f"{label}: no data")
                results[label] = None
                continue
            # yfinance sometimes returns MultiIndex columns
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            results[label] = analyze(df)
        except Exception as e:
            errors.append(f"{label}: {str(e)}")
            results[label] = None

    # Overall confluence score
    scores = [v["score"] for v in results.values() if v is not None]
    total  = sum(scores)
    max_s  = len(scores) * 2
    if total >= max_s * 0.6:
        overall_bias, overall_side = "Strong Bull", "bull"
    elif total > 0:
        overall_bias, overall_side = "Bullish", "bull"
    elif total <= -max_s * 0.6:
        overall_bias, overall_side = "Strong Bear", "bear"
    elif total < 0:
        overall_bias, overall_side = "Bearish", "bear"
    else:
        overall_bias, overall_side = "Neutral", "neutral"

    return jsonify({
        "symbol":       symbol.upper(),
        "timeframes":   results,
        "overall_bias": overall_bias,
        "overall_side": overall_side,
        "overall_score": total,
        "overall_max":  max_s,
        "errors":       errors,
    })

# ── Chart data route ──────────────────────────────────────────────────────────
def _fetch_df(symbol, tf):
    cfg = TIMEFRAMES.get(tf)
    if not cfg:
        return None
    df = yf.download(symbol, period=cfg["period"], interval=cfg["interval"],
                     progress=False, auto_adjust=True)
    if df.empty:
        return None
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.dropna()
    return df

def _safe(v):
    """Return float or None — avoids NaN in JSON."""
    import math
    if v is None:
        return None
    try:
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else round(f, 8)
    except Exception:
        return None

@app.route("/api/chart/<symbol>/<tf>")
def chart_data(symbol, tf):
    from flask import request
    df = _fetch_df(symbol, tf)
    if df is None:
        return jsonify({"error": "no data"}), 404

    close = df["Close"]

    # custom macd inputs: /api/chart/BTC-USD/1H?fast=12&slow=26&signal=9
    m_fast = request.args.get("fast", MACD_FAST, type=int)
    m_slow = request.args.get("slow", MACD_SLOW, type=int)
    m_sig  = request.args.get("signal", MACD_SIG, type=int)

    ema24  = ta.ema(close, length=EMA_FAST)
    ema52  = ta.ema(close, length=EMA_MID)
    ema104 = ta.ema(close, length=EMA_SLOW)

    macd_df  = ta.macd(close, fast=m_fast, slow=m_slow, signal=m_sig)
    dif_col  = macd_df.columns[0]
    dea_col  = macd_df.columns[1]
    hist_col = macd_df.columns[2]

    candles, e24, e52, e104, dif_s, dea_s, hist_s = [], [], [], [], [], [], []
    prev_hist = None

    for i, (idx, row) in enumerate(df.iterrows()):
        try:
            ts = int(idx.timestamp())
        except Exception:
            continue

        o = _safe(row.get("Open")); h = _safe(row.get("High"))
        l = _safe(row.get("Low"));  c = _safe(row.get("Close"))
        if None in (o, h, l, c):
            continue
        candles.append({"time": ts, "open": o, "high": h, "low": l, "close": c})

        v24  = _safe(ema24.iloc[i]);  v52  = _safe(ema52.iloc[i]);  v104 = _safe(ema104.iloc[i])
        if v24  is not None: e24.append({"time": ts, "value": v24})
        if v52  is not None: e52.append({"time": ts, "value": v52})
        if v104 is not None: e104.append({"time": ts, "value": v104})

        vdif = _safe(macd_df[dif_col].iloc[i])
        vdea = _safe(macd_df[dea_col].iloc[i])
        vhist = _safe(macd_df[hist_col].iloc[i])
        if vdif is not None: dif_s.append({"time": ts, "value": vdif})
        if vdea is not None: dea_s.append({"time": ts, "value": vdea})

        if vhist is not None:
            # 4-zone: label only, front-end picks color from settings
            if vhist >= 0:
                zone = "up_rising" if (prev_hist is None or vhist >= prev_hist) else "up_falling"
            else:
                zone = "down_falling" if (prev_hist is None or vhist <= prev_hist) else "down_rising"
            hist_s.append({"time": ts, "value": vhist, "zone": zone})
            prev_hist = vhist

    return jsonify({
        "candles": candles, "ema24": e24, "ema52": e52, "ema104": e104,
        "dif": dif_s, "dea": dea_s, "hist": hist_s,
        "macd_params": {"fast": m_fast, "slow": m_slow, "signal": m_sig},
    })

if __name__ == "__main__":
    app.run(debug=True, port=5000)
