"""
Rutele aplicației, pe funcționalități (core/urls/<funcționalitate>.py).
Ordinea e cea din vechiul core/urls.py; niciun tipar nu se suprapune cu altul.
"""
from . import public, autentificare, invitatie, dashboard, notificari, invitati, galerie, mese, buget, colaboratori, cont, plati, suport, admin_intern, checklist, desfasurator, playlist, sondaje, ecard, dar_digital, wishlist, transport, etichete, statistici_extinse, raport

urlpatterns = [
    *public.urlpatterns,
    *autentificare.urlpatterns,
    *invitatie.urlpatterns,
    *dashboard.urlpatterns,
    *notificari.urlpatterns,
    *invitati.urlpatterns,
    *galerie.urlpatterns,
    *mese.urlpatterns,
    *buget.urlpatterns,
    *colaboratori.urlpatterns,
    *cont.urlpatterns,
    *plati.urlpatterns,
    *suport.urlpatterns,
    *admin_intern.urlpatterns,
    *checklist.urlpatterns,
    *desfasurator.urlpatterns,
    *playlist.urlpatterns,
    *sondaje.urlpatterns,
    *ecard.urlpatterns,
    *dar_digital.urlpatterns,
    *wishlist.urlpatterns,
    *transport.urlpatterns,
    *etichete.urlpatterns,
    *statistici_extinse.urlpatterns,
    *raport.urlpatterns,
]
