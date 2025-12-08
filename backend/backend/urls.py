from django.contrib import admin
from django.urls import path
from .views import upload_view, health_check

urlpatterns = [
    path('admin/', admin.site.urls),
    path('upload/', upload_view),
    path('', health_check),
]
