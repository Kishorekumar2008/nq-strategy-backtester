"""Backtest: liquidity sweep -> market structure shift -> fair value gap entry.
Run: python ict_backtest.py data.csv
CSV columns: time,open,high,low,close  (oldest first, e.g. 15-minute bars)
"""
import sys
import pandas as pd

LOOKBACK = 20   # bars that define the liquidity high/low
SHIFT = 5       # bars whose high/low must break to confirm the shift
WAIT = 10       # max bars to wait at each step
RR = 2.0        # reward : risk
COST = 2.0      # points per round trip. SET FOR YOUR BROKER


def backtest(df):
    o, h, l, c = (df[x].to_numpy() for x in ("open", "high", "low", "close"))
    trades, i, n = [], LOOKBACK, len(df)
    while i < n:
        swept_low = l[i] < l[i - LOOKBACK:i].min() < c[i]
        swept_high = h[i] > h[i - LOOKBACK:i].max() > c[i]
        if swept_low == swept_high:
            i += 1
            continue
        d = 1 if swept_low else -1
        stop = l[i] if d == 1 else h[i]
        level = h[i - SHIFT:i].max() if d == 1 else l[i - SHIFT:i].min()

        # structure shift: close beyond the recent opposite level
        mss = next((j for j in range(i + 1, min(i + WAIT, n))
                    if d * (c[j] - level) > 0), None)
        if mss is None:
            i += 1
            continue

        # most recent fair value gap in the move (known once bar k has closed)
        entry = None
        for k in range(mss, i + 1, -1):
            if d == 1 and l[k] > h[k - 2]:
                entry = l[k]
                break
            if d == -1 and h[k] < l[k - 2]:
                entry = h[k]
                break
        if entry is None or d * (entry - stop) <= 0:
            i += 1
            continue

        # limit order: fill only on bars after the shift
        fill = None
        for j in range(mss + 1, min(mss + WAIT, n)):
            if (d == 1 and l[j] <= entry) or (d == -1 and h[j] >= entry):
                fill = j
                break
        if fill is None:
            i = mss + 1
            continue

        risk = d * (entry - stop)
        target = entry + d * RR * risk
        j, result = fill, None
        while j < n:
            hit_stop = l[j] <= stop if d == 1 else h[j] >= stop
            # no target on the fill bar: order of prices inside it is unknown
            hit_target = j > fill and (h[j] >= target if d == 1 else l[j] <= target)
            if hit_stop:          # if both hit in one bar, assume the loss
                result = -1.0
                break
            if hit_target:
                result = RR
                break
            j += 1
        if result is None:
            break
        trades.append((df["time"].iloc[fill], d, result - COST / risk))
        i = j + 1
    return pd.DataFrame(trades, columns=["time", "side", "R"])


def report(name, t):
    if t.empty:
        print(f"{name}: no trades")
        return
    eq = t["R"].cumsum()
    dd = (eq.cummax().clip(lower=0) - eq).max()
    print(f"{name}: trades={len(t)} win%={100 * (t.R > 0).mean():.1f} "
          f"avgR={t.R.mean():.3f} totalR={eq.iloc[-1]:.1f} maxDD={dd:.1f}R")


if __name__ == "__main__":
    data = pd.read_csv(sys.argv[1]).rename(columns={"timestamp": "time"})
    cut = int(len(data) * 0.7)
    report("In-sample (tune here)", backtest(data.iloc[:cut].reset_index(drop=True)))
    report("Out-of-sample (final check)", backtest(data.iloc[cut:].reset_index(drop=True)))
