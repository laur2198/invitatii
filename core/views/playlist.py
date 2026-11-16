"""
Faza 7.1 — Playlist colaborativ pentru DJ.
"""
import io
import json

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_http_methods, require_POST

from core.models import Invitatie, MelodieSugerate, VotMelodie
from core.services import csv_sigur
from core.services.acces import _get_accessible_events, _get_selected_event


def _get_invitation_public(slug_or_id):
    inv = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if not inv:
        inv = get_object_or_404(Invitatie, id=slug_or_id)
    return inv


# ── Public ───────────────────────────────────────────────────────────────────

def playlist_public_api(request, slug_or_id):
    inv = _get_invitation_public(slug_or_id)
    if not request.session.session_key:
        request.session.create()
    session = request.session.session_key

    melodii = MelodieSugerate.objects.filter(invitation=inv)
    voted_ids = set(VotMelodie.objects.filter(
        melodie__invitation=inv, session_key=session
    ).values_list("melodie_id", flat=True))

    return JsonResponse({"melodii": [_serialize_public(m, m.id in voted_ids) for m in melodii]})


@require_POST
def playlist_sugestie_api(request, slug_or_id):
    inv = _get_invitation_public(slug_or_id)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Date invalide"}, status=400)

    titlu = (data.get("titlu") or "").strip()
    artist = (data.get("artist") or "").strip()
    sugerat_de = (data.get("sugerat_de") or "").strip()
    mesaj_dj = (data.get("mesaj_dj") or "").strip()[:500]

    if not titlu or not artist or not sugerat_de:
        return JsonResponse({"error": "Titlul, artistul și numele sunt obligatorii"}, status=400)

    melodie = MelodieSugerate.objects.create(
        invitation=inv, titlu=titlu, artist=artist,
        sugerat_de=sugerat_de, mesaj_dj=mesaj_dj,
    )
    return JsonResponse(_serialize_public(melodie, False), status=201)


@require_POST
def playlist_vot_api(request, slug_or_id, melodie_id):
    inv = _get_invitation_public(slug_or_id)
    melodie = get_object_or_404(MelodieSugerate, id=melodie_id, invitation=inv)

    if not request.session.session_key:
        request.session.create()
    session = request.session.session_key

    with transaction.atomic():
        vot, created = VotMelodie.objects.get_or_create(melodie=melodie, session_key=session)
        if created:
            MelodieSugerate.objects.filter(id=melodie_id).update(votes=melodie.votes + 1)
            voted = True
        else:
            vot.delete()
            MelodieSugerate.objects.filter(id=melodie_id).update(votes=max(0, melodie.votes - 1))
            voted = False

    melodie.refresh_from_db()
    return JsonResponse({"votes": melodie.votes, "voted": voted})


# ── Dashboard organizator ────────────────────────────────────────────────────

@login_required
def playlist_dashboard(request):
    inv, accessible, found = _get_selected_event(request)
    if not found or not inv:
        raise Http404

    melodii = MelodieSugerate.objects.filter(invitation=inv)
    return render(request, "utilizator/playlist.html", {
        "invitation": inv,
        "available_invitations": accessible,
        "melodii": melodii,
        "total": melodii.count(),
        "current": "playlist",
    })


@login_required
@require_http_methods(["DELETE"])
def playlist_sterge_api(request, melodie_id):
    melodie = get_object_or_404(MelodieSugerate, id=melodie_id)
    accessible = _get_accessible_events(request.user)
    if not accessible.filter(id=melodie.invitation_id).exists():
        return JsonResponse({"error": "Acces interzis"}, status=403)
    melodie.delete()
    return JsonResponse({"ok": True})


@login_required
def playlist_export_csv(request):
    inv, accessible, found = _get_selected_event(request)
    if not found or not inv:
        raise Http404

    melodii = MelodieSugerate.objects.filter(invitation=inv)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    titlu_safe = (inv.titlu_eveniment or "playlist").replace(" ", "_")
    response["Content-Disposition"] = f'attachment; filename="playlist_{titlu_safe}.csv"'
    response.write("\ufeff")  # BOM for Excel
    writer = csv_sigur.writer(response)
    writer.writerow(["Nr.", "Titlu", "Artist", "Sugerat de", "Mesaj DJ", "Voturi"])
    for i, m in enumerate(melodii, 1):
        writer.writerow([i, m.titlu, m.artist, m.sugerat_de, m.mesaj_dj, m.votes])
    return response


@login_required
def playlist_export_pdf(request):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    inv, accessible, found = _get_selected_event(request)
    if not found or not inv:
        raise Http404

    melodii = MelodieSugerate.objects.filter(invitation=inv)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=20*mm, rightMargin=20*mm,
                            topMargin=20*mm, bottomMargin=20*mm)
    styles = getSampleStyleSheet()
    green = colors.HexColor("#172a1e")
    story = []

    title_style = ParagraphStyle("title", parent=styles["Heading1"],
                                 fontSize=18, textColor=green, spaceAfter=4)
    sub_style = ParagraphStyle("sub", parent=styles["Normal"],
                               fontSize=10, textColor=colors.HexColor("#566342"), spaceAfter=12)
    small = ParagraphStyle("small", parent=styles["Normal"], fontSize=8, textColor=colors.grey)

    story.append(Paragraph("Playlist DJ", title_style))
    story.append(Paragraph(inv.titlu_eveniment or str(inv), sub_style))
    story.append(Spacer(1, 4*mm))

    data = [["#", "Titlu", "Artist", "Sugerat de", "Mesaj DJ", "Voturi"]]
    for i, m in enumerate(melodii, 1):
        data.append([
            str(i), m.titlu, m.artist, m.sugerat_de,
            Paragraph(m.mesaj_dj or "—", small), str(m.votes)
        ])

    col_w = [10*mm, 45*mm, 40*mm, 35*mm, 45*mm, 15*mm]
    t = Table(data, colWidths=col_w, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), green),
        ("TEXTCOLOR",  (0, 0), (-1, 0), colors.white),
        ("FONTSIZE",   (0, 0), (-1, 0), 8),
        ("FONTSIZE",   (0, 1), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#e5e7eb")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (5, 0), (5, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t)
    doc.build(story)

    buf.seek(0)
    titlu_safe = (inv.titlu_eveniment or "playlist").replace(" ", "_")
    response = HttpResponse(buf.read(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="playlist_{titlu_safe}.pdf"'
    return response


def _serialize_public(m, voted):
    return {
        "id": m.id, "titlu": m.titlu, "artist": m.artist,
        "sugerat_de": m.sugerat_de, "mesaj_dj": m.mesaj_dj,
        "votes": m.votes, "voted": voted,
    }
