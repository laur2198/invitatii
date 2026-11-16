"""Rute: Invitați: RSVP, răspunsuri, grupuri, WhatsApp."""
from django.urls import path

from core.views.invitati.grupuri import grup_detail, grupuri_dashboard, raspuns_toggle_grup
from core.views.invitati.whatsapp import whatsapp_generator
from core.views.rsvp.actiuni import delete_raspuns, edit_raspuns, toggle_present
from core.views.rsvp.raspunsuri import raspunsurile_mele

urlpatterns = [
    # ── RSVP / Răspunsuri ────────────────────────────────────────────────────
    path('raspunsuri/', raspunsurile_mele, name='raspunsurile_mele'),

    # ── Răspunsuri RSVP — acțiuni ────────────────────────────────────────────
    path('raspunsuri/<int:pk>/sterge/', delete_raspuns, name='delete_raspuns'),
    path('raspunsuri/<int:pk>/editeaza/', edit_raspuns, name='edit_raspuns'),
    path('raspunsuri/<int:pk>/prezent/', toggle_present, name='toggle_present'),
    path('raspunsuri/<int:raspuns_pk>/grup/<int:grup_pk>/', raspuns_toggle_grup, name='raspuns_toggle_grup'),

    # ── Grupuri & Etichete ────────────────────────────────────────────────────
    path('grupuri/', grupuri_dashboard, name='grupuri_dashboard'),
    path('grupuri/<int:pk>/', grup_detail, name='grup_detail'),

    # ── WhatsApp Generator ────────────────────────────────────────────────────
    path('whatsapp/', whatsapp_generator, name='whatsapp_generator'),
]
