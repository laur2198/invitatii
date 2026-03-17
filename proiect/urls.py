from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Auth (Login/Register) - vom face asta la pasul bonus daca vrei
    path('auth/', include('apps.accounts.urls')),
    
    # Dashboard Modules
    # Folosim namespace-uri pentru a organiza URL-urile
    path('', include('apps.events.urls')),   # Dashboard-ul e in Events
    path('finante/', include('apps.finance.urls')),
    path('invitati/', include('apps.guests.urls')),
    path('galerie/', include('apps.gallery.urls')),
    
    # Public Pages (Home, Contact)
    path('', include('apps.website.urls')), 
] 

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)