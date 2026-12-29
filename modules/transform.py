"""Transformasi atribut teks menjadi angka berdasarkan aturan buatan pengguna."""
import math
import re
from .dataset import kosong, duplikat

METODE = {"angka": "Ambil angka", "peta": "Peta teks ke nilai", "rentang": "Rentang angka ke skor"}
NUM = r"\d(?:[\d.,]*\d)?"

def angka(s, fmt):
    if fmt == "id":
        if re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+(,\d+)?", s):
            s = s.replace(".", "")
        s = s.replace(",", ".")
    else:
        s = s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        raise ValueError(f"format angka '{s}' tidak dikenali")

def aturan(teks):
    out = []
    for line in teks.splitlines():
        if line.strip():
            if "=" not in line:
                raise ValueError(f"aturan '{line}' harus berbentuk kunci=nilai")
            k, v = line.rsplit("=", 1)
            try:
                n = float(v.strip().replace(",", "."))
            except ValueError:
                raise ValueError(f"nilai pada aturan '{line}' bukan angka")
            if not math.isfinite(n) or n < 0:
                raise ValueError(f"nilai pada aturan '{line}' tidak boleh negatif")
            out.append((k.strip(), n))
    return out

def ekstrak(v, rules, fmt):
    """Angka dari sel. rules (opsional) = faktor satuan, mis. GB=1, TB=1024."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    s = str(v)
    if rules:
        hits = [angka(m, fmt) * f for unit, f in rules
                for m in re.findall(rf"({NUM})\s*{re.escape(unit)}(?![a-z])", s, re.I)]
    else:
        hits = [angka(m, fmt) for m in re.findall(NUM, s)]
    if len(hits) != 1:
        raise ValueError(f"'{s}' memuat {len(hits)} angka yang cocok (harus tepat 1)")
    if s.strip().startswith("-"):
        raise ValueError("nilai negatif tidak diizinkan")
    return hits[0]


def normalisasi_teks(s):
    s = str(s).casefold().strip()
    s = re.sub(r"\s+", " ", s)
    return s


def ubah(v, k, fmt):
    rules = aturan(k["aturan"])

    if k["metode"] == "peta":
        table = {
            normalisasi_teks(a): b
            for a, b in rules
        }

        key = normalisasi_teks(v)

        if key not in table:
            raise ValueError(f"'{v}' belum ada di peta nilai")

        x = table[key]

    elif k["metode"] == "rentang":
        n = ekstrak(v, [], fmt)

        for rng, score in rules:
            try:
                lo, hi = (
                    float(p.replace(",", "."))
                    for p in rng.split("-")
                )
            except ValueError:
                raise ValueError(
                    f"rentang '{rng}' harus berbentuk min-maks"
                )

            if lo <= n <= hi:
                return score

        raise ValueError(f"{n:g} tidak masuk rentang mana pun")

    else:
        x = ekstrak(v, rules, fmt)

    if not math.isfinite(x) or x < 0:
        raise ValueError("nilai harus angka nol atau positif")

    return x


def proses(d, cfg):
    """Data mentah tidak diubah. Hasil: baris valid (matriks) dan daftar masalah."""
    valid, masalah, dup = [], [], duplikat(d, cfg)
    for i, r in enumerate(d["baris"]):
        errs, vals = [], []
        if kosong(r.get(cfg["nama"])):
            errs.append("nama laptop kosong")
        for k in cfg["kriteria"]:
            v = r.get(k["kolom"])
            try:
                if kosong(v):
                    raise ValueError("data kosong")
                vals.append(ubah(v, k, cfg["format"]))
            except ValueError as e:
                errs.append(f"{k['nama']}: {e}")
        if i in dup and not cfg["duplikat"]:
            errs.append(f"duplikat dengan baris {dup[i] + 1}")
        if errs:
            masalah.append({"no": i + 1, "pesan": "; ".join(errs)})
        elif cfg["kriteria"]:
            valid.append({"i": i, "no": i + 1, "nama": str(r[cfg["nama"]]), "nilai": vals, "mentah": r})
    return valid, masalah

def normalisasi_teks(s):
    s = str(s).casefold().strip()
    s = re.sub(r"\s+", " ", s)
    return s
