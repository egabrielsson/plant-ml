from django.contrib import admin
from django.urls import path
from .views import upload_view, health_check, process_image

urlpatterns = [
    path('admin/', admin.site.urls),
    path('upload/', upload_view),
    path('process-image/', process_image),
    path('', health_check),
]
