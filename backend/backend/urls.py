from django.contrib import admin
from django.urls import path
from .views import upload_view, health_check, register_view, login_view, predict_plant, get_my_predictions, me_view, admin_models_view


urlpatterns = [

    path('admin/models/', admin_models_view),
    path('admin/', admin.site.urls),
    path('upload/', upload_view),
    path('register/', register_view),
    path('login/', login_view),
    path('me/', me_view),
    path('predict/', predict_plant),
    path('my-predictions/', get_my_predictions),
    path('', health_check),
]
