"""
URL configuration for proiect project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from core.views import invitatie_viewer, InvitatieCreateView, home_viewer, altceva_viewer, terms_viewer, privacy_viewer, contact_viewer
from core.views import InvitatieListView, InvitatieDeleteView, InvitatieUpdateView, CreateViewInfo
from core.views import catalog_viewer, afisare_card, afisare_model, login_viewer, register_viewer, logout_viewer
from core.views import (
    dashboard_viewer,
    sablon_viewer,
    afisare_invitatie,
    organizare_mese_viewer,
    organizare_mese_api,
    galerie_foto_viewer,
    galerie_publica_viewer,
    galerie_publica_message_api,
    galerie_publica_access_api,
    galerie_publica_media_api,
    galerie_publica_upload_api,
)
from django.conf import settings
from django.conf.urls.static import static
from core.views import invitatiile_mele, raspunsurile_mele, invitatie_publica_by_slug

urlpatterns = [
    path('admin/', admin.site.urls),
    path('invitatie/<model>/<id>/', invitatie_viewer),
    path("creare_invitatie/", InvitatieCreateView.as_view(), name="creare_invitatie"),
    path('',home_viewer, name="home"), 
    path('vizionare_invitatie/', InvitatieListView.as_view(), name='vizionare_invitatie'),
    path('editeaza_invitatie/', InvitatieUpdateView.as_view(), name='editeaza_invitatie'),
    path('sterge_invitatie/', InvitatieDeleteView.as_view(), name="sterge_invitatie"),
    path('catalog/', afisare_card, name="catalog"),
    path('termeni/', terms_viewer, name="terms"),
    path('politica-de-confidentialitate/', privacy_viewer, name="privacy"),
    path('contact/', contact_viewer, name="contact"),
    path('invitatiemodel/<model>', afisare_model, name="afisare_model"),
    path('login/', login_viewer, name="login"),
    path('register/', register_viewer, name="register"),
    path('logout/', logout_viewer, name='logout'),
    path('dashboard/', dashboard_viewer, name='dashboard' ),
    path('organizare_mese/api/', organizare_mese_api, name='organizare_mese_api'),
    path('organizare_mese/', organizare_mese_viewer, name='organizare_mese'),
    path('galerie_foto/', galerie_foto_viewer, name='galerie_foto'),
    path('edit/', CreateViewInfo.as_view(), name='edit'),
    path('alege_sablon/<sablon>/', sablon_viewer, name="sablon"),
    path('esti_invitat/<user_id>/<nume_mireasa>/<nume_mire>/<data_nunti>', afisare_invitatie, name='afisare_invitatie' ),
    path('invitatiile_mele/', invitatiile_mele, name='invitatiile_mele'),
    path('raspunsurile_mele/', raspunsurile_mele, name='raspunsurile_mele'),
    path("i/<slug:slug_or_id>/", invitatie_publica_by_slug, name="inv_publica"),
    path("galerie/<slug_or_id>/", galerie_publica_viewer, name="galerie_publica"),
    path("galerie/<slug_or_id>/mesaj/", galerie_publica_message_api, name="galerie_publica_message_api"),
    path("galerie/<slug_or_id>/acces/", galerie_publica_access_api, name="galerie_publica_access_api"),
    path("galerie/<slug_or_id>/media/", galerie_publica_media_api, name="galerie_publica_media_api"),
    path("galerie/<slug_or_id>/upload/", galerie_publica_upload_api, name="galerie_publica_upload_api"),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
