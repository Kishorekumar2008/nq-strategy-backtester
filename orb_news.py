"""15m opening range breakout with news and trend filters.
Usage: python orb_news.py m1_2025.csv m1_2026.csv   (needs orb_nq.py beside it)"""
import sys
import pandas as pd
from orb_nq import day_trade, COST

# US release dates: CPI, jobs report, Fed decisions
NEWS = {
    2025: "1-10 1-15 1-29 2-7 2-12 3-7 3-12 3-19 4-4 4-10 5-2 5-7 5-13 6-6 6-11 6-18 7-3 7-15 7-30 "
          "8-1 8-12 9-5 9-11 9-17 10-24 10-29 11-20 12-10 12-16 12-18",
    2026: "1-9 1-13 1-28 2-11 2-13 3-6 3-11 3-18 4-3 4-10 4-29 5-8 5-12 6-5 6-10 6-17 7-2 7-14 7-29 "
          "8-7 8-12 9-4 9-11 9-16 10-2 10-14 10-28 11-6 11-10 12-4 12-9 12-10",
}
news = {pd.Timestamp(f"{y}-{d}").date() for y, s in NEWS.items() for d in s.split()}


def show(name, rows):
    r = pd.Series(rows, dtype=float)
    if len(r) < 2:
        print(f"  {name}: too few trades")
        return
    eq = r.cumsum()
    print(f"  {name}: trades={len(r)} win%={100*(r > 0).mean():.1f} totalR={r.sum():.1f} "
          f"maxDD={(eq.cummax().clip(lower=0)-eq).max():.1f} t={r.mean()/r.std()*len(r)**.5:.2f}")


for path in sys.argv[1:]:
    df = pd.read_csv(path)
    df.index = pd.to_datetime(df.timestamp, unit="ms", utc=True).dt.tz_convert("America/New_York")
    closes = df.between_time("09:30", "15:59").close.resample("1D").last().dropna()
    # trend known before the open: yesterday's close vs its 20-day average
    trend = (closes > closes.rolling(20).mean()).astype(int).mul(2).sub(1)
    trend[closes.rolling(20).mean().isna()] = 0
    trend = trend.shift()
    trend.index = trend.index.date
    out = {k: [] for k in ["all days", "skip news days", "news days only",
                           "skip news + with trend"]}
    for date, g in df.groupby(df.index.date):
        r = day_trade(g, 15, "break", 2)
        if r is not None:
            out["all days"].append(r)
            out["news days only" if date in news else "skip news days"].append(r)
        if date not in news and date in trend.index and trend[date] in (1, -1):
            # direction of the breakout = first close outside the opening range
            s = g.between_time("09:30", "15:59")
            first, rest = s.between_time("09:30", "09:44"), s.between_time("09:45", "15:59")
            brk = rest[(rest.close > first.high.max()) | (rest.close < first.low.min())]
            if r is not None and len(brk):
                side = 1 if brk.close.iloc[0] > first.high.max() else -1
                if side == trend[date]:
                    out["skip news + with trend"].append(r)
    print(path[-30:])
    for k, v in out.items():
        show(k, v)
