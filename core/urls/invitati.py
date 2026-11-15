"""Rute: Invitați: RSVP, răspunsuri, grupuri, WhatsApp."""
from django.urls import path

from core import views

urlpatterns = [
    # ── RSVP / Răspunsuri ────────────────────────────────────────────────────
    path('raspunsuri/', views.raspunsurile_mele, name='raspunsurile_mele'),

    # ── Răspunsuri RSVP — acțiuni ────────────────────────────────────────────
    path('raspunsuri/<int:pk>/sterge/', views.delete_raspuns, name='delete_raspuns'),
    path('raspunsuri/<int:pk>/editeaza/', views.edit_raspuns, name='edit_raspuns'),
    path('raspunsuri/<int:pk>/prezent/', views.toggle_present, name='toggle_present'),
    path('raspunsuri/<int:raspuns_pk>/grup/<int:grup_pk>/', views.raspuns_toggle_grup, name='raspuns_toggle_grup'),

    # ── Grupuri & Etichete ────────────────────────────────────────────────────
    path('grupuri/', views.grupuri_dashboard, name='grupuri_dashboard'),
    path('grupuri/<int:pk>/', views.grup_detail, name='grup_detail'),

    # ── WhatsApp Generator ────────────────────────────────────────────────────
    path('whatsapp/', views.whatsapp_generator, name='whatsapp_generator'),
]
