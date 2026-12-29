"""Ekspor Excel, CSV, dan PDF."""
import csv
from io import BytesIO, StringIO
from xml.sax.saxutils import escape
from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

def _wb(sheets):
    wb = Workbook()
    wb.remove(wb.active)
    for name, rows in sheets:
        ws = wb.create_sheet(name)
        for r in rows:
            ws.append(list(r))
            for c in ws[ws.max_row]:
                if c.data_type == "f":      # teks berawalan "=" tetap teks
                    c.data_type = "s"
    out = BytesIO(); wb.save(out); out.seek(0)
    return out

def excel_dataset(d, cfg, valid, masalah):
    names = [k["nama"] for k in cfg["kriteria"]]
    return _wb([
        ("Data Mentah", [d["kolom"]] + [[r.get(c) for c in d["kolom"]] for r in d["baris"]]),
        ("Transformasi", [["Baris", "Nama"] + names] + [[v["no"], v["nama"]] + v["nilai"] for v in valid]),
        ("Masalah", [["Baris", "Pesan"]] + [[m["no"], m["pesan"]] for m in masalah])])

def ranking(valid, h):
    return [["Peringkat", "Nama Laptop", "D+", "D-", "Nilai Preferensi"]] + [
        [h["rank"][i], valid[i]["nama"], h["dp"][i], h["dn"][i], h["V"][i]] for i in h["urut"]]

def excel_hasil(cfg, valid, h):
    head = ["Nama"] + [k["nama"] for k in cfg["kriteria"]]
    mat = lambda M: [head] + [[v["nama"]] + M[i] for i, v in enumerate(valid)]
    return _wb([
        ("Ranking", ranking(valid, h)),
        ("Kriteria", [["Kriteria", "Jenis", "Bobot", "Pembagi"]] + [
            [k["nama"], k["jenis"], h["w"][j], h["pembagi"][j]] for j, k in enumerate(cfg["kriteria"])]),
        ("Keputusan X", mat(h["X"])), ("Normalisasi R", mat(h["R"])), ("Terbobot Y", mat(h["Y"])),
        ("Solusi Ideal", [head, ["A+"] + h["ap"], ["A-"] + h["an"]])])

def file_csv(valid, h):
    s = StringIO(); csv.writer(s).writerows(ranking(valid, h))
    return BytesIO(s.getvalue().encode("utf-8-sig"))

def pdf(cfg, valid, h):
    out, st = BytesIO(), getSampleStyleSheet()
    def table(rows):
        cells = [[Paragraph(escape(f"{c:.{cfg['desimal']}f}" if isinstance(c, float) else str(c)), st["BodyText"])
                  for c in r] for r in rows]
        t = Table(cells, repeatRows=1)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .4, colors.grey),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfe4ee"))]))
        return t
    SimpleDocTemplate(out, pagesize=landscape(A4)).build([
        Paragraph("Laporan Pemeringkatan Laptop (TOPSIS)", st["Title"]),
        table([["Kriteria", "Jenis", "Bobot"]] + [[k["nama"], k["jenis"], h["w"][j]]
              for j, k in enumerate(cfg["kriteria"])]),
        Spacer(1, 18), table(ranking(valid, h))])
    out.seek(0)
    return out
