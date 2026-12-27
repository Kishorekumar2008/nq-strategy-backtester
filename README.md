# NQ Strategy Backtester

Do popular retail trading strategies hold up on data they were not chosen on?
I tested them on 1-minute Nasdaq 100 CFD data (Dukascopy `usatechidxusd`, bid prices).

**Conclusion: none showed a dependable edge.** This is a research project, not trading advice.

## Main finding

Four ICT-style models, with and without a daily trend filter, on 5-minute bars.
The best of the eight versions on 2025-2026 was then run unchanged on 2022-2024.

NY sweep of London range + trend filter:

| Period | Trades | Result |
|---|---|---|
| 2025 | 53 | +8.1R |
| 2026 (to 24 Dec) | 49 | +21.2R |
| 2022-2024 | 154 | **-30.4R** |
| Total | 256 | -1.1R |

R = the amount risked on one trade.

## 9:30 New York opening range, 15-minute breakout, 2R target

| Version | 2025 | 2026 |
|---|---|---|
| All days | +26.9R | -21.7R |
| Skip CPI, jobs and Fed days | +21.0R | -12.8R |
| News days only | +5.9R | -8.9R |
| Skip news days, trade with trend | +13.1R | +2.6R |

The filters were added after seeing the 2026 loss, so 2026 is not a clean test of them.

## Method and limits

- Costs: 2 points per round trip (`multi_strategy.py`: 1 point per unit of position changed).
- Simplified fills. Bid prices only. No live trading.
- Testing many variants and keeping the best finds lucky ones. Untouched data exposes this.
- ICT rules here are my mechanical simplification of a discretionary method.

## Run it

```
pip install -r requirements.txt
npx dukascopy-node -i usatechidxusd -from 2025-01-01 -to 2026-01-01 -t m1 -f csv
python ict_models.py download/usatechidxusd-m1-bid-2025-01-01-2026-01-01.csv
python orb_nq.py download/usatechidxusd-m1-bid-2025-01-01-2026-01-01.csv
```

| File | What it does |
|---|---|
| `ict_models.py` | Four ICT session models |
| `orb_nq.py` | Opening range tests |
| `orb_news.py` | News and trend filters (pass the 2025 and 2026 files) |
| `ict_backtest.py` | Single sweep, structure shift and FVG setup; runs on the bars you give it |
| `multi_strategy.py` | 1,034 indicator variants with train, validation and test split |

The last two run on whatever candle size the CSV has. Resample first for other timeframes.

Built with AI assistance.
