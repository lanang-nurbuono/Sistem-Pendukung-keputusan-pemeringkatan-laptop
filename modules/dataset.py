"""Penyimpanan, impor Excel, dan validasi data mentah."""
import json
from pathlib import Path
import pandas as pd

DIR = Path(__file__).resolve().parent.parent / "data"
DIR.mkdir(exist_ok=True)
ASLI = DIR / "asli.xlsx"          # salinan file impor, tidak pernah diubah
DEFAULT = {"nama": "", "format": "id", "duplikat": False, "desimal": 4, "kriteria": []}

def _load(file, default):
    p = DIR / file
    return json.loads(p.read_text("utf-8")) if p.exists() else default

def _save(file, obj):
    tmp = DIR / (file + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=str), "utf-8")
    tmp.replace(DIR / file)

def data():
    return _load("dataset.json", {"kolom": [], "baris": []})

def config():
    return {**DEFAULT, **_load("config.json", {})}

def save_data(d): _save("dataset.json", d)
def save_config(c): _save("config.json", c)

def kosong(v):
    return v is None or str(v).strip() == ""
def kolom_teks(rows, c):
    vals = [str(r.get(c)) for r in rows if not kosong(r.get(c))]
    return bool(vals) and sum(any(h.isalpha() for h in v) for v in vals) > len(vals) / 2

def tebak_nama(cols, rows):
    teks = [c for c in cols if kolom_teks(rows, c)]
    for kunci in ("nama", "model", "laptop", "produk", "name"):
        for c in teks:
            if kunci in c.lower():
                return c
    return teks[0] if teks else cols[0]

def impor(file):
    raw = file.read()
    try:
        from io import BytesIO
        df = pd.read_excel(BytesIO(raw), dtype=object, engine="openpyxl")
    except Exception as e:
        raise ValueError(f"File Excel tidak dapat dibaca: {e}")
    if df.empty:
        raise ValueError("Sheet pertama tidak berisi data.")
    df = df.astype(object).where(df.notna(), None)
    cols = [str(c).strip() for c in df.columns]
    if len(set(cols)) != len(cols):
        raise ValueError("Ada nama kolom yang sama. Perbaiki baris judul.")
    ASLI.write_bytes(raw)
    rows = [dict(zip(cols, r)) for r in df.itertuples(index=False, name=None)]
    save_data({"kolom": cols, "baris": rows})
    cfg = config()
    cfg["kriteria"] = [k for k in cfg["kriteria"] if k["kolom"] in cols]
    if cfg["nama"] not in cols or not kolom_teks(rows, cfg["nama"]):
        cfg["nama"] = tebak_nama(cols, rows)
    save_config(cfg)

def duplikat(d, cfg):
    """Indeks baris duplikat -> indeks kemunculan pertama (nama + kolom kriteria)."""
    keys = [cfg["nama"]] + [k["kolom"] for k in cfg["kriteria"]]
    if not cfg["kriteria"]:
        keys = d["kolom"]
    seen, out = {}, {}
    for i, r in enumerate(d["baris"]):
        sig = tuple(str(r.get(k) if r.get(k) is not None else "").strip().lower() for k in keys)
        if sig in seen:
            out[i] = seen[sig]
        else:
            seen[sig] = i
    return out
