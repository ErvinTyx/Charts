# AI Agent Guide: MTF Dashboard

Multi-timeframe bias dashboard using EMA trend + RSI/MACD momentum analysis on financial markets.

## Quick Start

```bash
pip install -r requirements.txt
python app.py
# Open http://localhost:5000
```

## Architecture

**Backend** ([app.py](app.py)):
- Flask server with two routes: `/` (HTML template) and `/api/analyze`
- `analyze(df)` function: Core signal logic using `pandas-ta` for technical indicators
- Supports 6 timeframes: 15m, 30m, 1H, 4H, 1D, 1W
- Returns structured JSON with trend, momentum, and bias scores

**Frontend** ([templates/index.html](templates/index.html)):
- Lightweight-charts library for candlestick + MACD visualization
- Real-time symbol search (crypto, stock, forex, index)
- 60-second auto-refresh
- Interactive timeframe tabs
- Dark theme with color-coded signals (bull/bear/neutral)

## Key Concepts

### Technical Indicators
- **EMA Trend**: Fast (24) > Mid (52) > Slow (104) determines uptrend/downtrend
- **RSI Momentum**: 14-period RSI; overbought ≥70, oversold ≤30
- **MACD**: Fast(12), Slow(26), Signal(9); DIF/DEA both above/below zero for confirmation
- **Bias Score**: Combined trend + momentum score ranging -2 (Strong Bear) to +2 (Strong Bull)

### Configuration

Edit these constants in [app.py](app.py) for tuning:
```python
DEFAULT_SYMBOL = "BTC-USD"  # Default: Bitcoin in USD
TIMEFRAMES = {...}          # Define available TF periods
EMA_FAST, EMA_MID, EMA_SLOW # Trend line periods
RSI_LEN, RSI_OB, RSI_OS     # RSI settings
MACD_FAST, MACD_SLOW, MACD_SIG  # MACD settings
```

### Symbol Format
- **Crypto**: `BTC-USD`, `ETH-USD`
- **Stock**: `AAPL`, `TSLA`
- **Forex**: `EURUSD=X`
- **Index**: `^GSPC` (S&P 500)

See [README.md](README.md) for more examples.

## Common Tasks

### Add a new technical indicator
1. Import from `pandas_ta` in [app.py](app.py)
2. Calculate in `analyze(df)` function
3. Add to returned dict
4. Update frontend display in [templates/index.html](templates/index.html)

### Change analysis parameters
- Modify `EMA_*`, `RSI_*`, `MACD_*` constants
- Test with multiple symbols across timeframes
- Verify signal quality before committing

### Update UI styling
- CSS variables at top of [templates/index.html](templates/index.html) (--bg, --bull, --bear, etc.)
- Chart layout: `#priceChartDiv` (candlestick), `#macdChartDiv` (MACD)
- Responsive design via flexbox; test on mobile

### Add new timeframe
1. Add to `TIMEFRAMES` dict with yfinance period/interval
2. Frontend automatically scales (hardcoded 6 TFs; update table if adding more)

## Development Notes

- **Data source**: yfinance (free, no API key needed)
- **Tech stack**: Flask 3.0+, pandas 2.0+, pandas-ta 0.3.14b+, lightweight-charts JS
- **No database**: All data fetched on-demand from Yahoo Finance
- **Stateless**: Each request is independent; suitable for deployment
- **Rate limits**: yfinance has implicit limits; 60-second refresh is reasonable

## Testing

Verify indicator calculations:
```python
import yfinance as yf
import pandas_ta as ta
from app import analyze

df = yf.download("BTC-USD", period="1y", interval="1d")
result = analyze(df)
print(result)
```

Check all timeframes on the dashboard UI at http://localhost:5000.
