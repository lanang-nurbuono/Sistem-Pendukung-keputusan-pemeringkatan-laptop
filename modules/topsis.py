"""Perhitungan TOPSIS murni (tanpa ketergantungan pada Flask atau dataset)."""
import numpy as np

def hitung(matriks, bobot, jenis):
    X = np.array(matriks, dtype=float)
    if X.ndim != 2 or X.shape[0] < 2 or X.shape[1] < 1:
        raise ValueError("TOPSIS memerlukan minimal 2 alternatif valid dan 1 kriteria.")
    w = np.array(bobot, dtype=float)
    if (w < 0).any() or w.sum() <= 0:
        raise ValueError("Bobot tidak boleh negatif dan totalnya harus lebih dari 0.")
    w = w / w.sum()
    pembagi = np.sqrt((X ** 2).sum(axis=0))
    if (pembagi == 0).any():
        raise ValueError("Ada kriteria yang seluruh nilainya 0 sehingga tidak bisa dinormalisasi.")
    R = X / pembagi
    Y = R * w
    benefit = np.array([j == "benefit" for j in jenis])
    ap = np.where(benefit, Y.max(axis=0), Y.min(axis=0))
    an = np.where(benefit, Y.min(axis=0), Y.max(axis=0))
    dp = np.sqrt(((Y - ap) ** 2).sum(axis=1))
    dn = np.sqrt(((Y - an) ** 2).sum(axis=1))
    if np.any(dp + dn == 0):
        raise ValueError("Semua alternatif bernilai identik sehingga tidak dapat diperingkat.")
    V = dn / (dp + dn)
    urut = np.argsort(-V, kind="stable")
    rank = np.empty(len(V), dtype=int)
    for pos, i in enumerate(urut):
        # nilai yang sama mendapat peringkat yang sama
        prev = urut[pos - 1]
        rank[i] = rank[prev] if pos and np.isclose(V[i], V[prev], rtol=0, atol=1e-12) else pos + 1
    return {k: v.tolist() for k, v in dict(
        X=X, w=w, pembagi=pembagi, R=R, Y=Y, ap=ap, an=an, dp=dp, dn=dn, V=V, rank=rank, urut=urut).items()}
