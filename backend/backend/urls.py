from django.contrib import admin
from django.urls import path
from .views import upload_view, health_check, register_view, login_view, predict_plant, get_my_predictions, me_view, admin_models_view, activate_model_view, rollback_model_view, model_performance_view


urlpatterns = [

    path('admin/models/', admin_models_view),
    path('admin/models/activate/', activate_model_view),
    path('admin/models/rollback/', rollback_model_view),
    path('admin/models/performance/', model_performance_view),
    path('me/', me_view),
    path('predict/', predict_plant),
    path('my-predictions/', get_my_predictions),
    path('', health_check),
]
