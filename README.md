# MTF Summary Dashboard

Multi-timeframe bias dashboard — EMA trend + RSI/MACD momentum.  
Runs locally, data from Yahoo Finance (free).

## Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run
python app.py

# 3. Open browser
http://localhost:5000
```

## Symbols

| Type   | Example         |
|--------|-----------------|
| Crypto | `BTC-USD`       |
| Stock  | `AAPL`, `TSLA`  |
| Forex  | `EURUSD=X`      |
| Index  | `^GSPC` (S&P500)|

## Timeframes analyzed

15m · 30m · 1H · 4H · 1D · 1W

## Rules

**Trend** — EMA 20/50/200 stacked → Bullish / Bearish / Neutral  
**Momentum** — RSI zone + MACD DIF & DEA both above/below zero  
**Bias** — combined score −2 to +2  
**Overall** — sum across all 6 TFs  

## Change default symbol

Edit `DEFAULT_SYMBOL` in `app.py`.  
Or just type any symbol in the dashboard search box.

## Auto-refresh

Dashboard refreshes every 60 seconds automatically.
