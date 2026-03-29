from django.contrib import admin
from django.urls import path, include
from django.conf import settings
# FIX: The 'static' helper is inside django.conf.urls.static
from django.conf.urls.static import static

urlpatterns = [
    # 1. Admin Interface
    path('admin/', admin.site.urls),

    # 2. Main Listings App (UUID-safe URLs)
    path('', include('listings.urls')),

    # 3. Hot Reload (Development tool)
    path("__reload__/", include("django_browser_reload.urls")),
]

# --- THE FIX FOR MEDIA & STATIC FILES ---
if settings.DEBUG:
    # Serves user-uploaded media (photos/2026/...)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    
    # Serves static assets (Tailwind CSS/JS)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)