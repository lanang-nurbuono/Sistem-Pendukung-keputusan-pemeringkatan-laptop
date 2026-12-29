"""Rute web SPK pemeringkatan laptop (TOPSIS)."""
import math
import secrets
from flask import Flask, render_template, request, redirect, url_for, flash, send_file, abort, session
from modules import dataset as ds, transform as tr, topsis, export as ex

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

@app.before_request
def csrf():
    session.setdefault("t", secrets.token_hex(16))
    if request.method == "POST" and request.form.get("t") != session["t"]:
        abort(400, "Sesi kedaluwarsa. Muat ulang halaman lalu coba lagi.")

@app.template_filter("spek")
def spek(v, k):
    harga = "harga" in f"{k['nama']} {k['kolom']}".lower()
    if harga and isinstance(v, (int, float)) and float(v).is_integer():
        return f"{v:,.0f}".replace(",", ".")
    return v

def state():
    d, cfg = ds.data(), ds.config()
    try:
        valid, masalah = tr.proses(d, cfg)
    except ValueError as e:
        valid, masalah = [], [{"no": "-", "pesan": str(e)}]
    h, err = None, None
    try:
        K = cfg["kriteria"]
        if not K:
            raise ValueError("Belum ada kriteria. Impor dataset lalu tambahkan kriteria.")
        h = topsis.hitung([v["nilai"] for v in valid], [k["bobot"] for k in K], [k["jenis"] for k in K])
    except ValueError as e:
        err = str(e)
    return dict(d=d, cfg=cfg, K=cfg["kriteria"], valid=valid, masalah=masalah, h=h, err=err)

def page(name, **kw):
    s = state()
    fmt = lambda x: f"{x:.{s['cfg']['desimal']}f}"
    return render_template(name, fmt=fmt, **s, **kw)

@app.route("/")
def dashboard():
    return page("dashboard.html")

@app.route("/dataset")
def dataset():
    return page("dataset.html", dup=ds.duplikat(ds.data(), ds.config()), kosong=ds.kosong)

@app.post("/dataset/impor")
def impor():
    f = request.files.get("file")
    try:
        if not f or not f.filename.lower().endswith(".xlsx"):
            raise ValueError("Pilih file berformat .xlsx.")
        if ds.data()["baris"] and not request.form.get("setuju"):
            raise ValueError("Centang persetujuan untuk mengganti data kerja yang sudah ada.")
        ds.impor(f)
        flash("Dataset berhasil diimpor.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("dataset"))

@app.route("/dataset/baris/<int:i>", methods=["GET", "POST"])
def baris(i):
    """i = 0 untuk data baru, selain itu nomor baris."""
    d = ds.data()
    if not d["kolom"] or i > len(d["baris"]):
        abort(404)
    old = d["baris"][i - 1] if i else {}
    if request.method == "POST":
        new = {}
        for n, c in enumerate(d["kolom"]):
            v = request.form.get(f"c{n}", "").strip()
            o = old.get(c)
            if not v:
                new[c] = None
            elif o is not None and v == str(o):
                new[c] = o
            else:
                new[c] = v
        if all(v is None for v in new.values()):
            flash("Data tidak boleh kosong seluruhnya.", "danger")
        else:
            if i: d["baris"][i - 1] = new
            else: d["baris"].append(new)
            ds.save_data(d)
            flash("Data disimpan. Kolom kosong atau duplikat ditandai pada tabel.", "success")
            return redirect(url_for("dataset"))
    return page("form.html", i=i, row=old)

@app.post("/dataset/hapus/<int:i>")
def hapus(i):
    d = ds.data()
    if 0 < i <= len(d["baris"]):
        del d["baris"][i - 1]
        ds.save_data(d)
        flash("Baris dihapus dari data kerja.", "success")
    return redirect(url_for("dataset"))

@app.route("/transformasi")
def transformasi():
    return page("transformasi.html", metode=tr.METODE)

@app.post("/transformasi")
def simpan_aturan():
    cfg = ds.config()
    try:
        for n, k in enumerate(cfg["kriteria"]):
            m, a = request.form[f"m{n}"], request.form[f"a{n}"].strip()
            if m not in tr.METODE:
                raise ValueError("Metode tidak dikenal.")
            tr.aturan(a)
            k.update(metode=m, aturan=a)
        ds.save_config(cfg)
        flash("Aturan transformasi disimpan.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("transformasi"))

@app.route("/kriteria", methods=["GET", "POST"])
def kriteria():
    if request.method == "POST":
        cfg, f = ds.config(), request.form
        try:
            new = []
            for n in f.getlist("idx"):
                if f.get(f"hapus{n}"):
                    continue
                nama, kol = f[f"nama{n}"].strip(), f[f"kolom{n}"]
                if not nama and not kol:
                    continue          # baris tambah yang tidak diisi
                if not nama or kol not in ds.data()["kolom"]:
                    raise ValueError("Nama kriteria dan kolom sumber wajib diisi.")
                try:
                    b = float(f[f"bobot{n}"].replace(",", "."))
                except ValueError:
                    raise ValueError(f"Bobot {nama} bukan angka.")
                if not math.isfinite(b) or b < 0:
                    raise ValueError(f"Bobot {nama} tidak boleh negatif.")
                old = cfg["kriteria"][int(n)] if int(n) < len(cfg["kriteria"]) else {}
                same = old.get("kolom") == kol
                new.append(dict(nama=nama, kolom=kol, bobot=b,
                                jenis="cost" if f[f"jenis{n}"] == "cost" or "harga" in f"{nama} {kol}".lower() else "benefit",
                                metode=old["metode"] if same else "angka",
                                aturan=old["aturan"] if same else ""))
            total = sum(k["bobot"] for k in new)
            if new and total <= 0:
                raise ValueError("Total bobot harus lebih dari 0.")
            for k in new:
                k["bobot"] /= total
            cfg["kriteria"] = new
            ds.save_config(cfg)
            flash("Kriteria disimpan dan bobot dinormalisasi menjadi total 1.", "success")
        except ValueError as e:
            flash(str(e), "danger")
        return redirect(url_for("kriteria"))
    return page("kriteria.html")

@app.route("/perhitungan")
def perhitungan():
    return page("perhitungan.html")

@app.route("/hasil")
def hasil():
    return page("hasil.html")

@app.route("/hasil/<int:i>")
def detail(i):
    s = state()
    if not s["h"] or i >= len(s["valid"]):
        abort(404)
    return page("detail.html", i=i)

@app.route("/pengaturan", methods=["GET", "POST"])
def pengaturan():
    if request.method == "POST":
        cfg, f = ds.config(), request.form
        if f.get("reset"):
            cfg["kriteria"] = []
        else:
            if f.get("nama") in ds.data()["kolom"]:
                cfg["nama"] = f["nama"]
            cfg["format"] = "en" if f.get("format") == "en" else "id"
            cfg["duplikat"] = bool(f.get("duplikat"))
            cfg["desimal"] = min(10, max(2, f.get("desimal", 4, type=int)))
        ds.save_config(cfg)
        flash("Pengaturan disimpan.", "success")
        return redirect(url_for("pengaturan"))
    return page("pengaturan.html")

@app.route("/unduh/<kind>")
def unduh(kind):
    s = state()
    if kind == "dataset":
        return send_file(ex.excel_dataset(s["d"], s["cfg"], s["valid"], s["masalah"]),
                         as_attachment=True, download_name="dataset_diproses.xlsx")
    if kind == "asli" and ds.ASLI.exists():
        return send_file(ds.ASLI, as_attachment=True, download_name="dataset_asli.xlsx")
    if not s["h"]:
        flash(s["err"], "danger")
        return redirect(url_for("hasil"))
    make = {"xlsx": lambda: ex.excel_hasil(s["cfg"], s["valid"], s["h"]),
            "csv": lambda: ex.file_csv(s["valid"], s["h"]),
            "pdf": lambda: ex.pdf(s["cfg"], s["valid"], s["h"])}.get(kind)
    if not make:
        abort(404)
    return send_file(make(), as_attachment=True, download_name=f"hasil_topsis.{kind}")

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
