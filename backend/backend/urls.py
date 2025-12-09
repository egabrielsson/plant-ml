from django.contrib import admin
from django.urls import path
from .views import upload_view, health_check, process_image, register_view, login_view, check_quality



urlpatterns = [
    path('admin/', admin.site.urls),
    path('upload/', upload_view),
    path('process-image/', process_image),
    path('check-quality/', check_quality),

    path('register/', register_view),
    path('login/', login_view),
    path('', health_check),
]
