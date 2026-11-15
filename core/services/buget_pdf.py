"""Servicii: raportul de buget ca PDF A4 (reportlab).

Notă (B44): fonturile Helvetica nu au diacritice românești — de înlocuit cu un TTF
(schimbare de comportament, separat).
"""
import io

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas as rl_canvas

from core.models import Invitatie

from .buget import categorii_cu_sume, totaluri

PRIMAR = (0.09, 0.165, 0.118)
SECUNDAR = (0.337, 0.388, 0.259)
ESTOMPAT = (0.357, 0.361, 0.361)
VERDE = (0.1, 0.42, 0.24)
ROSU = (0.73, 0.1, 0.1)
MARGINE = 50


def _antet(c, w, y, invitatie, moneda, total):
    c.setFillColorRGB(*PRIMAR)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(MARGINE, y, str(invitatie))
    y -= 20
    c.setFillColorRGB(*ESTOMPAT)
    c.setFont("Helvetica", 10)
    c.drawString(MARGINE, y, f"Raport buget · {moneda}")
    y -= 20
    c.setStrokeColorRGB(*SECUNDAR)
    c.setLineWidth(1)
    c.line(MARGINE, y, w - MARGINE, y)
    y -= 20
    c.setFillColorRGB(*PRIMAR)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(MARGINE, y, f"Total estimat: {total['estimated']:,.2f} {moneda}")
    y -= 16
    c.drawString(MARGINE, y, f"Total cheltuit: {total['actual']:,.2f} {moneda}")
    y -= 16
    diferenta = total["estimated"] - total["actual"]
    c.setFillColorRGB(*(VERDE if diferenta >= 0 else ROSU))
    c.drawString(MARGINE, y, f"Diferenta: {diferenta:+,.2f} {moneda}")
    return y - 30


def _cap_tabel(c, w, y):
    c.setFillColorRGB(*PRIMAR)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(MARGINE, y, "Categorii")
    y -= 16
    c.setStrokeColorRGB(0.85, 0.85, 0.85)
    c.setLineWidth(0.5)
    c.line(MARGINE, y, w - MARGINE, y)
    y -= 14
    c.setFillColorRGB(*SECUNDAR)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(MARGINE, y, "Categorie")
    c.drawRightString(w - MARGINE - 220, y, "Estimat")
    c.drawRightString(w - MARGINE - 110, y, "Cheltuit")
    c.drawRightString(w - MARGINE - 10, y, "Diferenta")
    return y - 14


def _rand_categorie(c, w, y, categorie):
    diferenta = categorie.estimated_sum - categorie.actual_sum
    c.setFillColorRGB(*PRIMAR)
    c.setFont("Helvetica", 10)
    c.drawString(MARGINE, y, categorie.name[:42])
    c.setFillColorRGB(*ESTOMPAT)
    c.drawRightString(w - MARGINE - 220, y, f"{categorie.estimated_sum:,.2f}")
    c.drawRightString(w - MARGINE - 110, y, f"{categorie.actual_sum:,.2f}")
    c.setFillColorRGB(*(VERDE if diferenta >= 0 else ROSU))
    c.drawRightString(w - MARGINE - 10, y, f"{diferenta:+,.2f}")
    c.setStrokeColorRGB(0.92, 0.92, 0.92)
    c.setLineWidth(0.3)
    c.line(MARGINE, y - 4, w - MARGINE, y - 4)


def pdf_buget(invitatie: Invitatie, moneda: str) -> bytes:
    """Raportul de buget: antet cu totaluri + tabel pe categorii (pagini noi la nevoie)."""
    buf = io.BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    y = _antet(c, w, h - 60, invitatie, moneda, totaluri(invitatie))
    y = _cap_tabel(c, w, y)
    for categorie in categorii_cu_sume(invitatie, cu_diferenta=False):
        if y < 80:
            c.showPage()
            y = h - 60
        _rand_categorie(c, w, y, categorie)
        y -= 18
    c.setFillColorRGB(*ESTOMPAT)
    c.setFont("Helvetica", 8)
    c.drawCentredString(w / 2, 30, "fioriuniti.ro")
    c.save()
    return buf.getvalue()
