import pandas as pd
import re

# ----------------- ayarlar -----------------
LEFT_XLSX  = r"C:\Users\Teoman\Desktop\Tumummmmm.xlsx"
RIGHT_XLSX = r"C:\Users\Teoman\Desktop\kodeslesmeler.xlsx"
OUT_XLSX   = r"C:\Users\Teoman\Desktop\soncikti.xlsx"
UNMATCHED  = r"C:\Users\Teoman\Desktop\unmatched.xlsx"
OVERWRITE_EXISTING = True
# -------------------------------------------

def norm(s: str) -> str:
    """Küçük/büyük, fazladan boşluk ve noktalama farklarını azaltır."""
    if pd.isna(s):
        return ""
    s = str(s).strip().lower()
    s = re.sub(r'\s+', ' ', s)
    s = re.sub(r'[^\w\sçğıöşü-]', '', s)
    return s

# 1)ku
left  = pd.read_excel(LEFT_XLSX)
right = pd.read_excel(RIGHT_XLSX)

# 2)normalizasyon
left["__key__"]  = left["Sehir"].map(norm)
right["__key__"] = right["Sehirin"].map(norm)

# 3)aynı şehre 1+ ID varsa uyar, ilki alınır
dups = right[right.duplicated("__key__", keep=False)].sort_values("__key__")
if not dups.empty:
    print("[UYARI] Birden çok ID bulunan şehir(ler) var, ilk görülen alınacak:")
    print(dups[["Sehirin","ID"]].to_string(index=False))

# 4)eşleştir left join
right_unique = right.drop_duplicates("__key__")[
    ["__key__", "Sehirin", "ID"]
].rename(columns={"ID": "__MatchedID__", "Sehirin": "__SehirinMatch__"})

merged = left.merge(right_unique, on="__key__", how="left")

# 5)BulunduguAdliyeID
if OVERWRITE_EXISTING:
    merged["BulunduguAdliyeID"] = merged["__MatchedID__"]
else:
    merged["BulunduguAdliyeID"] = merged["BulunduguAdliyeID"].where(
        merged["BulunduguAdliyeID"].notna() & (merged["BulunduguAdliyeID"].astype(str).str.len() > 0),
        merged["__MatchedID__"]
    )

# 6)eşleşmeyen
unmatched = merged[merged["__MatchedID__"].isna()].copy()
if not unmatched.empty:
    print(f"[BİLGİ] Eşleşmeyen satır sayısı: {len(unmatched)}")
    unmatched.to_excel(UNMATCHED, index=False)

# 7)geçici sütunları temizle
merged = merged.drop(columns=["__key__", "__MatchedID__"], errors="ignore")
merged.to_excel(OUT_XLSX, index=False)
print(f"[OK] Güncellenmiş dosya: {OUT_XLSX}")
