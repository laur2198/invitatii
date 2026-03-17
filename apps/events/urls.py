from django.urls import path
from . import views

app_name = 'events'  # Namespace crucial!

urlpatterns = [
    # Dashboard
    path('dashboard/', views.dashboard_viewer, name='dashboard'),
    
    # CRUD
    path('creare/', views.InvitatieCreateView.as_view(), name='create'),
    path('edit/', views.InvitatieUpdateView.as_view(), name='edit'),
    path('sterge/<uuid:pk>/', views.InvitatieDeleteView.as_view(), name='delete'),
    
    # Sabloane
    path('catalog/', views.catalog_viewer, name='catalog'),
    path('aplica-sablon/<sablon>/', views.sablon_viewer, name='apply_template'),
]