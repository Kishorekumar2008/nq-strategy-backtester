"""NQ 9:30 New York opening range tests. Usage: python orb_nq.py m1.csv
CSV: Dukascopy 1-minute (timestamp in ms UTC, open, high, low, close)."""
import sys
import pandas as pd

COST = 2.0  # points per round trip: check your broker


def day_trade(day, mins, mode, rr):
    o, c = day.between_time("09:30", "15:59"), None
    first = o[o.index.time < (pd.Timestamp("09:30") + pd.Timedelta(minutes=mins)).time()]
    rest = o.iloc[len(first):]
    if len(first) < mins * .8 or len(rest) < 60:
        return None
    hi, lo = first.high.max(), first.low.min()
    d = 0
    if mode == "candle":  # trade the direction of the first candle
        d = 1 if first.close.iloc[-1] > first.open.iloc[0] else -1 if first.close.iloc[-1] < first.open.iloc[0] else 0
        start, entry = 0, rest.open.iloc[0]
    else:                 # first 1-min close outside the range, enter next open
        for i in range(len(rest) - 1):
            c = rest.close.iloc[i]
            if c > hi or c < lo:
                d, start, entry = (1 if c > hi else -1), i + 1, rest.open.iloc[i + 1]
                break
    if d == 0:
        return None
    stop = lo if d == 1 else hi
    risk = d * (entry - stop)
    if risk <= 0:
        return None
    target, exit_ = entry + d * rr * risk, rest.close.iloc[-1]
    for b in rest.iloc[start:].itertuples():
        if (b.low <= stop) if d == 1 else (b.high >= stop):
            exit_ = min(stop, b.open) if d == 1 else max(stop, b.open)
            break
        if (b.high >= target) if d == 1 else (b.low <= target):
            exit_ = target
            break
    return (d * (exit_ - entry) - COST) / risk


if __name__ == "__main__":
    df = pd.read_csv(sys.argv[1])
    df.index = pd.to_datetime(df.timestamp, unit="ms", utc=True).dt.tz_convert("America/New_York")
    days = [g for _, g in df.groupby(df.index.date)]
    for name, mins, mode, rr in [("5m candle, 10R/close", 5, "candle", 10),
                                 ("5m breakout, 2R", 5, "break", 2),
                                 ("15m breakout, 2R", 15, "break", 2),
                                 ("30m breakout, 2R", 30, "break", 2)]:
        r = pd.Series([x for g in days if (x := day_trade(g, mins, mode, rr)) is not None])
        eq = r.cumsum()
        half = len(r) // 2
        print(f"{name}: trades={len(r)} win%={100*(r > 0).mean():.1f} totalR={r.sum():.1f} "
              f"H1={r[:half].sum():.1f} H2={r[half:].sum():.1f} "
              f"maxDD={(eq.cummax().clip(lower=0) - eq).max():.1f} "
              f"t={r.mean() / r.std() * len(r) ** .5:.2f}")
