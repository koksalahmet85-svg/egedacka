"""TUPRS: yıl sonu → 2 ay mevsimsellik testi (TL, USD, XU100'e göre). Sadece araştırma."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
import portfolio_engine as pe

tu = pe.fetch_one("TUPRS.IS", start="2010-01-01")["adj"]
xu = pe.fetch_one("XU100.IS", start="2010-01-01")["close"]
fx = pe.fetch_one("TRY=X", start="2010-01-01")["close"]
df = pd.concat({"tu": tu, "xu": xu, "fx": fx}, axis=1).sort_index().ffill().dropna()
print("Veri:", df.index[0].date(), "→", df.index[-1].date())

def window(start_md, months=2, label=""):
    rows = []
    for y in range(2011, 2026):
        s = pd.Timestamp(f"{y}-{start_md}")
        e = s + pd.DateOffset(months=months)
        a = df[df.index >= s].iloc[0]; b = df[df.index <= e].iloc[-1]
        rows.append({"yil": y, "TUPRS_TL": b.tu / a.tu - 1, "XU100": b.xu / a.xu - 1,
                     "TUPRS_USD": (b.tu / b.fx) / (a.tu / a.fx) - 1})
    r = pd.DataFrame(rows).set_index("yil"); r["fark"] = r.TUPRS_TL - r.XU100
    return r

r = window("12-08")
print("\n8 Aralık → 8 Şubat (yaklaşık 2 ay):")
print((r * 100).round(1).to_string())
def summ(x):
    t = x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))
    return f"ort {x.mean():+.1%} | medyan {x.median():+.1%} | pozitif {(x>0).mean():.0%} | t={t:.2f} | en kötü {x.min():+.1%}"
for c in ["TUPRS_TL", "TUPRS_USD", "fark"]:
    print(f"  {c:10s} {summ(r[c])}")

# Tüm 2 aylık başlangıç tarihleri ile karşılaştır (her ayın 8'i)
print("\nAynı ölçü, her ayın 8'inde başlayan 2 aylık dönemler (TUPRS − XU100 farkı, 2011-2025):")
for m in range(1, 13):
    rr = window(f"{m:02d}-08")
    print(f"  {m:2d}. ay başlangıç: TUPRS {rr.TUPRS_TL.mean():+6.1%} | XU100'e göre {rr.fark.mean():+6.1%} | pozitif fark {(rr.fark>0).mean():.0%}")

# Rastgele dönem karşılaştırması (bootstrap): rastgele 15 adet 2 aylık TUPRS-XU100 farkı ortalaması
lr = np.log(df.tu).diff(42) - np.log(df.xu).diff(42)
lr = (np.exp(lr) - 1).dropna()
rng = np.random.default_rng(0)
sims = [lr.sample(15, random_state=int(rng.integers(1e9))).mean() for _ in range(5000)]
obs = r.fark.mean()
print(f"\nRastgele 15 adet 2 aylık dönemin ortalama farkı ≥ {obs:+.1%} olma olasılığı: {(np.array(sims) >= obs).mean():.0%}")

# Güncel durum
last = df.iloc[-1]; sma200 = df.tu.rolling(200).mean().iloc[-1]
print(f"\nGüncel: TUPRS {pe.fetch_one('TUPRS.IS', period='5d')['close'].iloc[-1]:.2f} TL | SMA200 üstü: {df.tu.iloc[-1] > sma200} "
      f"| 3 ay {df.tu.iloc[-1]/df.tu.iloc[-64]-1:+.1%} | 12 ay {df.tu.iloc[-1]/df.tu.iloc[-253]-1:+.1%} "
      f"| 52h zirveden {df.tu.iloc[-1]/df.tu.iloc[-253:].max()-1:+.1%} | yıllık vol {np.log(df.tu).diff().iloc[-252:].std()*np.sqrt(252):.0%}")
print(f"XU100 SMA200 üstü: {df.xu.iloc[-1] > df.xu.rolling(200).mean().iloc[-1]} | 3 ay {df.xu.iloc[-1]/df.xu.iloc[-64]-1:+.1%} | USDTRY {last.fx:.2f}")
