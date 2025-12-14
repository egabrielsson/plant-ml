from django.contrib import admin
from django.urls import path
from .views import upload_view, health_check, register_view, login_view, predict_plant


urlpatterns = [
    path('admin/', admin.site.urls),
    path('upload/', upload_view),
    path('register/', register_view),
    path('login/', login_view),
    path('predict/', predict_plant),
    path('', health_check),
]
