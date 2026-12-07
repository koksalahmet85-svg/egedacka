"""BIST100 ve seçimler: seçim öncesi/sonrası getiri ve oynaklık (TL ve USD). Sadece araştırma."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
import portfolio_engine as pe

xu = pe.fetch_one("XU100.IS", period="max", start="2005-01-01")["close"]
fx = pe.fetch_one("TRY=X", start="2005-01-01")["close"]
df = pd.concat({"xu": xu, "fx": fx}, axis=1).sort_index().ffill().dropna()
df["usd"] = df.xu / df.fx
ret = np.log(df.usd).diff()
ELECTIONS = {"2007-07-22": "Genel", "2011-06-12": "Genel", "2014-03-30": "Yerel", "2014-08-10": "Cumhurbaşkanlığı",
             "2015-06-07": "Genel (çoğunluk kaybı)", "2015-11-01": "Tekrar genel", "2017-04-16": "Referandum",
             "2018-06-24": "Genel+CB", "2019-03-31": "Yerel", "2023-05-14": "Genel+CB 1.tur", "2024-03-31": "Yerel"}
def r(s, a, b):
    i = s.index.searchsorted(a); j = min(s.index.searchsorted(b), len(s) - 1)
    return s.iloc[j] / s.iloc[i] - 1
rows = []
for d, k in ELECTIONS.items():
    e = pd.Timestamp(d)
    if e < df.index[0] + pd.Timedelta(days=90): continue
    pre = r(df.usd, e - pd.Timedelta(days=90), e - pd.Timedelta(days=1))
    p20 = r(df.usd, e, e + pd.Timedelta(days=30)); p90 = r(df.usd, e, e + pd.Timedelta(days=90)); p180 = r(df.usd, e, e + pd.Timedelta(days=180))
    tl90 = r(df.xu, e, e + pd.Timedelta(days=90))
    j = df.index.searchsorted(e)
    vol_pre = ret.iloc[j-60:j].std() * np.sqrt(252); vol_post = ret.iloc[j:j+60].std() * np.sqrt(252)
    rows.append({"tarih": d, "tür": k, "önce 3ay $": pre, "sonra 1ay $": p20, "sonra 3ay $": p90, "sonra 6ay $": p180,
                 "sonra 3ay TL": tl90, "vol önce": vol_pre, "vol sonra": vol_post})
R = pd.DataFrame(rows)
f = R.copy()
for c in f.columns[2:]: f[c] = f[c].map("{:+.0%}".format)
print(f.to_string(index=False))
# karşılaştırma: tüm 3 aylık dönemler
all3 = (df.usd.shift(-63) / df.usd - 1).dropna(); all6 = (df.usd.shift(-126) / df.usd - 1).dropna()
print(f"\nTüm dönemler ($): 3 ay medyan {all3.median():+.1%}, std {all3.std():.1%} | 6 ay medyan {all6.median():+.1%}, std {all6.std():.1%}")
print(f"Seçim sonrası 3 ay ($): medyan {R['sonra 3ay $'].median():+.1%}, std {R['sonra 3ay $'].std():.1%}, pozitif {(R['sonra 3ay $']>0).mean():.0%}")
print(f"Seçim sonrası 6 ay ($): medyan {R['sonra 6ay $'].median():+.1%}, std {R['sonra 6ay $'].std():.1%}, pozitif {(R['sonra 6ay $']>0).mean():.0%}")
print(f"Oynaklık: seçim öncesi 60g ort {R['vol önce'].mean():.0%} → sonrası {R['vol sonra'].mean():.0%} | tüm dönem ort {ret.rolling(60).std().mean()*np.sqrt(252):.0%}")
# politika rejimi: 2023 Haziran ortodoks dönüş, 2021 Eylül faiz indirimleri, 2018 kur krizi
for d, k in {"2018-08-10": "Kur krizi", "2021-09-23": "Faiz indirimi döngüsü başlangıcı", "2021-11-23": "Kur şoku", "2023-06-03": "Ortodoks politikaya dönüş (yeni ekonomi yönetimi)", "2025-03-19": "Mart 2025 siyasi şok"}.items():
    e = pd.Timestamp(d)
    print(f"  {d} {k:52s} sonra 3 ay $ {r(df.usd, e, e+pd.Timedelta(days=90)):+.0%} | 6 ay $ {r(df.usd, e, e+pd.Timedelta(days=180)):+.0%} | 6 ay TL {r(df.xu, e, e+pd.Timedelta(days=180)):+.0%}")
print(f"\nBugün: XU100 {df.xu.iloc[-1]:,.0f} | dolar bazında 52h zirveden {df.usd.iloc[-1]/df.usd.iloc[-252:].max()-1:+.0%} | 3 ay $ {df.usd.iloc[-1]/df.usd.iloc[-63]-1:+.0%} | 60g yıllık vol {ret.iloc[-60:].std()*np.sqrt(252):.0%}")
