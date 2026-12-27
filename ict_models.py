"""Four ICT models on 5-minute NQ bars, New York time.
Usage: python ict_models.py m1.csv [more.csv]"""
import sys
import pandas as pd

COST, RR, MIN_RISK = 2.0, 2.0, 5.0
# name: (reference range start, end, trade window start, end)
MODELS = {"Silver Bullet": ("09:30", "09:59", "10:00", "10:59"),
          "London Judas": ("20:00", "23:59", "02:00", "04:59"),
          "NY sweep of London": ("02:00", "04:59", "07:00", "09:59"),
          "Prev-day high/low": ("prev", "", "09:30", "11:59")}


def trade(w, after, hi, lo, bias):
    h, l, c = w.high.values, w.low.values, w.close.values
    swept = None
    for i in range(len(w)):
        if swept is None:
            if (h[i] > hi) != (l[i] < lo):  # one side taken first
                swept, d, start = True, (1 if l[i] < lo else -1), i
                if bias and d != bias:
                    return None
            continue
        if i < start + 2:
            continue
        ext = l[start:i + 1].min() if d == 1 else h[start:i + 1].max()
        shift = c[i] > h[max(start - 3, 0):i - 1].max() if d == 1 else c[i] < l[max(start - 3, 0):i - 1].min()
        gap = l[i] > h[i - 2] if d == 1 else h[i] < l[i - 2]
        if not (shift and gap):
            continue
        entry = l[i] if d == 1 else h[i]
        risk = d * (entry - ext)
        if risk < MIN_RISK:
            return None
        stop, target, filled = ext, entry + d * RR * risk, False
        for n, b in enumerate(after.loc[after.index > w.index[i]].itertuples()):
            if not filled:
                if b.Index > w.index[-1]:
                    return None
                if not (b.low <= entry if d == 1 else b.high >= entry):
                    continue
                filled, first = True, n
            if (b.low <= stop) if d == 1 else (b.high >= stop):
                return -1 - COST / risk
            if n > first and ((b.high >= target) if d == 1 else (b.low <= target)):
                return RR - COST / risk
        return (d * (after.close.iloc[-1] - entry) - COST) / risk if filled else None
    return None


for path in sys.argv[1:]:
    df = pd.read_csv(path)
    df.index = pd.to_datetime(df.timestamp, unit="ms", utc=True).dt.tz_convert("America/New_York")
    df = df.resample("5min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    # trading day starts 18:00 New York
    days = {k: g for k, g in df.groupby((df.index + pd.Timedelta(hours=6)).date)}
    rth = df.between_time("09:30", "15:59").resample("1D").agg({"high": "max", "low": "min", "close": "last"}).dropna()
    avg = rth.close.rolling(20).mean()
    prev = {}
    for k in sorted(days):
        past = rth[rth.index.date < k]
        if len(past) >= 20:
            p = past.iloc[-1]
            prev[k] = (p.high, p.low, 1 if p.close > avg[past.index[-1]] else -1)
    print(path[-30:])
    for name, (a, b, s, e) in MODELS.items():
        for use_bias in (False, True):
            res = []
            for k, (hi, lo, bias) in prev.items():
                g = days[k]
                if a != "prev":
                    ref = g.between_time(a, b)
                    if len(ref) < 4:
                        continue
                    hi, lo = ref.high.max(), ref.low.min()
                w = g.between_time(s, e)
                if len(w) < 6:
                    continue
                r = trade(w, g.loc[w.index[0]:].between_time("00:00", "15:59"), hi, lo, bias if use_bias else 0)
                if r is not None:
                    res.append(r)
            x = pd.Series(res, dtype=float)
            eq = x.cumsum()
            print(f"  {name}{' +bias' if use_bias else ''}: n={len(x)} win={100*(x > 0).mean():.1f} "
                  f"R={x.sum():.1f} dd={(eq.cummax().clip(lower=0)-eq).max():.1f}")
