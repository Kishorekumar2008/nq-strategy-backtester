"""Test 1000+ strategy variants and vote on a signal. Paper trading only.
Run: python multi_strategy.py data.csv   (columns: time,open,high,low,close; oldest first)
"""
import sys
import numpy as np
import pandas as pd

COST = 1.0  # points per unit of position changed. SET FOR YOUR BROKER


def hold(long, short):
    """Enter on a condition and stay until the opposite one."""
    s = pd.Series(np.nan, index=long.index)
    s[long], s[short] = 1.0, -1.0
    return s.ffill().fillna(0)


def strategies(df):
    c, h, l = df.close, df.high, df.low
    fast = [3, 5, 8, 10, 13, 15, 20, 25, 30, 40]
    slow = [30, 50, 60, 80, 100, 120, 150, 200, 250, 300]
    for f in fast:
        for s in slow:
            if f >= s:
                continue
            a, b = c.rolling(f).mean(), c.rolling(s).mean()
            yield f"SMA {f}/{s}", hold(a > b, a < b)
            a, b = c.ewm(span=f, min_periods=f).mean(), c.ewm(span=s, min_periods=s).mean()
            yield f"EMA {f}/{s}", hold(a > b, a < b)
            m = a - b
            for g in (5, 9):
                sig = m.ewm(span=g).mean()
                yield f"MACD {f}/{s}/{g}", hold(m > sig, m < sig)
    d = c.diff()
    for n in range(5, 71):
        up, down = d.clip(lower=0).rolling(n).mean(), (-d.clip(upper=0)).rolling(n).mean()
        rsi = 100 * up / (up + down)
        for x in (15, 20, 25, 30, 35):
            yield f"RSI {n}/{x}", hold(rsi < x, rsi > 100 - x)
    for n in range(10, 201, 5):
        mean, std = c.rolling(n).mean(), c.rolling(n).std()
        for k in (1.0, 1.5, 2.0, 2.5, 3.0):
            yield f"Bollinger {n}/{k}", hold(c < mean - k * std, c > mean + k * std)
        yield f"Breakout {n}", hold(c > h.rolling(n).max().shift(), c < l.rolling(n).min().shift())
        yield f"Momentum {n}", hold(c > c.shift(n), c < c.shift(n))
        yield f"Fade {n}", hold(c < c.shift(n), c > c.shift(n))


def score(pnl):
    return pnl.mean() / pnl.std() * np.sqrt(len(pnl)) if pnl.std() > 0 else 0.0


if __name__ == "__main__":
    df = pd.read_csv(sys.argv[1])
    n = len(df)
    a, b = int(n * 0.6), int(n * 0.8)
    move = df.close.diff().fillna(0)
    results = []
    for name, pos in strategies(df):
        held = pos.shift().fillna(0)          # act on the next bar
        pnl = held * move - COST * held.diff().abs().fillna(0)
        results.append((score(pnl[:a]), score(pnl[a:b]), name, pos))
    print(f"Tested {len(results)} variants")

    best = sorted(results, key=lambda r: r[0], reverse=True)[:100]
    best = [r for r in best if r[0] > 0 and r[1] > 0]
    best = sorted(best, key=lambda r: r[1], reverse=True)[:20]
    if not best:
        sys.exit("NO TRADE: nothing survived validation")

    vote = sum(r[3] for r in best) / len(best)
    pos = pd.Series(np.where(vote > 0.5, 1, np.where(vote < -0.5, -1, 0)), index=df.index)
    held = pos.shift().fillna(0)
    pnl = (held * move - COST * held.diff().abs().fillna(0))[b:]
    print(f"Survivors: {len(best)}")
    print(f"Unseen data: net={pnl.sum():.1f} price units, t-score={score(pnl):.2f}")
    signal = {1: "BUY", -1: "SELL", 0: "NO TRADE"}[int(pos.iloc[-1])]
    if pnl.sum() <= 0:
        signal = "NO TRADE (failed on unseen data)"
    print(f"Signal: {signal} | agreement={abs(vote.iloc[-1]):.0%} (not a win probability)")
