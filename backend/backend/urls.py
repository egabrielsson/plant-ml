from django.contrib import admin
from django.urls import path
from .views import upload_view, health_check, process_image, register_view, login_view, predict_plant


urlpatterns = [
    path('admin/', admin.site.urls),
    path('upload/', upload_view),
    path('process-image/', process_image),
    path('register/', register_view),
    path('login/', login_view),
    path('predict/', predict_plant),
    path('', health_check),
]
