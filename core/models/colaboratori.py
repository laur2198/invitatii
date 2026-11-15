"""Modele: Colaboratori și jurnalul lor de activitate."""
from django.contrib.auth.models import User
from django.db import models

from .invitatie import Invitatie


class EventCollaborator(models.Model):
    """
    Permite mai multor utilizatori să gestioneze același eveniment cu roluri diferite.
    Owner-ul este adăugat automat la crearea evenimentului.
    Ceilalți sunt invitați prin email și primesc un token de acceptare.
    """

    ROLE_OWNER        = 'owner'
    ROLE_ADMIN        = 'admin'          # alias Co-organizator
    ROLE_ORGANIZER    = 'organizer'
    ROLE_NAS          = 'nas'            # Naș/Nașă
    ROLE_EVENT_PLANNER = 'event_planner' # Event Planner
    ROLE_FOTOGRAF     = 'fotograf'       # Fotograf
    ROLE_VIEWER       = 'viewer'
    ROLE_CUSTOM       = 'custom'         # Permisiuni complet manuale

    ROLE_CHOICES = [
        (ROLE_OWNER,         'Proprietar'),
        (ROLE_ADMIN,         'Co-organizator'),
        (ROLE_ORGANIZER,     'Organizator'),
        (ROLE_NAS,           'Naș / Nașă'),
        (ROLE_EVENT_PLANNER, 'Event Planner'),
        (ROLE_FOTOGRAF,      'Fotograf'),
        (ROLE_VIEWER,        'Vizualizator'),
        (ROLE_CUSTOM,        'Personalizat'),
    ]

    # Ce poate face fiecare rol (perm granulare override când nu e None)
    ROLE_PERMISSIONS = {
        ROLE_OWNER: {
            'edit_event', 'delete_event', 'billing',
            'manage_collaborators',
            'view_budget', 'edit_budget',
            'manage_guests', 'gallery',
        },
        ROLE_ADMIN: {
            # Acces complet fără ștergere eveniment și plăți
            'edit_event',
            'manage_collaborators',
            'view_budget', 'edit_budget',
            'manage_guests', 'gallery',
        },
        ROLE_ORGANIZER: {
            'edit_event',
            'view_budget', 'edit_budget',
            'manage_guests', 'gallery',
        },
        ROLE_NAS: {
            # Invitați + plan mese + galerie; NU buget
            'manage_guests', 'gallery',
        },
        ROLE_EVENT_PLANNER: {
            # Totul editabil; NU plăți/pachete
            'edit_event',
            'view_budget', 'edit_budget',
            'manage_collaborators',
            'manage_guests', 'gallery',
        },
        ROLE_FOTOGRAF: {
            # Doar upload galerie + download
            'gallery',
        },
        ROLE_VIEWER: {
            'view_budget', 'gallery',
        },
        ROLE_CUSTOM: set(),  # Definit exclusiv prin perm_* granulare
    }

    # Descriere rol pentru UI
    ROLE_DESCRIPTIONS = {
        ROLE_OWNER:         'Acces complet + ștergere eveniment + plăți',
        ROLE_ADMIN:         'Acces complet, fără ștergere eveniment și plăți',
        ROLE_ORGANIZER:     'Editare eveniment + invitați + buget + galerie',
        ROLE_NAS:           'Invitați + plan mese + galerie — fără buget',
        ROLE_EVENT_PLANNER: 'Totul editabil — fără schimbare pachete/plăți',
        ROLE_FOTOGRAF:      'Upload galerie + download — nimic altceva',
        ROLE_VIEWER:        'Read-only complet: buget și galerie',
        ROLE_CUSTOM:        'Permisiuni setate manual prin toggle-uri',
    }

    invitation  = models.ForeignKey(
        Invitatie, on_delete=models.CASCADE, related_name='collaborators'
    )
    user        = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='collaborations',
        blank=True, null=True,
    )
    email       = models.EmailField(help_text="Email-ul persoanei invitate")
    role        = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_ORGANIZER)
    invited_by  = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='sent_collab_invitations',
    )
    token       = models.CharField(max_length=64, unique=True, blank=True)
    accepted    = models.BooleanField(default=False, db_index=True)
    accepted_at = models.DateTimeField(blank=True, null=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    # 6.2 Permisiuni granulare — override per colaborator (None = urmează rolul)
    perm_invitati        = models.BooleanField(null=True, blank=True, help_text="Vede/editează invitați (None=rol)")
    perm_buget           = models.BooleanField(null=True, blank=True, help_text="Vede/editează buget")
    perm_galerie         = models.BooleanField(null=True, blank=True, help_text="Moderează galeria")
    perm_plan_mese       = models.BooleanField(null=True, blank=True, help_text="Editează plan mese")
    perm_statistici      = models.BooleanField(null=True, blank=True, help_text="Vede statistici")
    perm_checklist       = models.BooleanField(null=True, blank=True, help_text="Editează checklist")
    perm_minisite        = models.BooleanField(null=True, blank=True, help_text="Editează mini-site")

    class Meta:
        unique_together = ('invitation', 'email')
        ordering = ['-created_at']

    def __str__(self):
        status = "acceptat" if self.accepted else "în așteptare"
        return f"{self.email} — {self.get_role_display()} ({status}) pe {self.invitation}"

    def has_permission(self, perm: str) -> bool:
        return perm in self.ROLE_PERMISSIONS.get(self.role, set())

    def save(self, *args, **kwargs):
        if not self.token:
            import secrets
            self.token = secrets.token_urlsafe(32)
        super().save(*args, **kwargs)


# ─── Faza 6.4 — Log activitate colaboratori ──────────────────────────────────

class ActivityLog(models.Model):
    """Înregistrare acțiune efectuată de un utilizator pe un eveniment."""

    ACTION_RSVP_ADDED      = 'rsvp_added'
    ACTION_RSVP_DELETED    = 'rsvp_deleted'
    ACTION_RSVP_PRESENT    = 'rsvp_present'
    ACTION_PHOTO_APPROVED  = 'photo_approved'
    ACTION_PHOTO_REJECTED  = 'photo_rejected'
    ACTION_PHOTO_DELETED   = 'photo_deleted'
    ACTION_CHECKLIST_DONE  = 'checklist_done'
    ACTION_COLLAB_ADDED    = 'collab_added'
    ACTION_COLLAB_REMOVED  = 'collab_removed'
    ACTION_BUDGET_ITEM     = 'budget_item'
    ACTION_GENERAL         = 'general'

    ACTION_LABELS = {
        ACTION_RSVP_ADDED:     'A adăugat invitat',
        ACTION_RSVP_DELETED:   'A șters invitat',
        ACTION_RSVP_PRESENT:   'A marcat prezent',
        ACTION_PHOTO_APPROVED: 'A aprobat poze',
        ACTION_PHOTO_REJECTED: 'A respins poze',
        ACTION_PHOTO_DELETED:  'A șters poze',
        ACTION_CHECKLIST_DONE: 'Task finalizat',
        ACTION_COLLAB_ADDED:   'A adăugat colaborator',
        ACTION_COLLAB_REMOVED: 'A eliminat colaborator',
        ACTION_BUDGET_ITEM:    'Modificare buget',
        ACTION_GENERAL:        'Acțiune generală',
    }

    invitation = models.ForeignKey(
        Invitatie, on_delete=models.CASCADE, related_name="activity_logs"
    )
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="activity_logs",
    )
    user_name  = models.CharField(max_length=200, blank=True, help_text="Snapshot nume la momentul acțiunii")
    action     = models.CharField(max_length=50, default=ACTION_GENERAL)
    detail     = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.created_at:%d.%m.%Y %H:%M} · {self.user_name} · {self.action}"

    @property
    def action_label(self):
        return self.ACTION_LABELS.get(self.action, self.action)
