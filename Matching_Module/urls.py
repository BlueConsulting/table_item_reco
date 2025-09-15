from django.urls import path
from . import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', views.home, name='home'),  # Login page
    
]

if settings.DEBUG:  # Only for development update_frequencies
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)