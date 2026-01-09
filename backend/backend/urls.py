from django.contrib import admin
from django.urls import path
from .views import (
    upload_view, health_check, register_view, login_view, predict_plant,
    get_my_predictions, me_view, admin_models_view, activate_model_view,
    rollback_model_view, model_performance_view, upload_training_images_view,
    get_training_status_view, trigger_retrain_view, accept_model_view,
    reload_model_view, public_stats_view, evaluate_model_view, evaluate_all_models_view
)


urlpatterns = [
    path('admin/models/', admin_models_view),
    path('admin/models/activate/', activate_model_view),
    path('admin/models/rollback/', rollback_model_view),
    path('admin/models/performance/', model_performance_view),
    path('admin/models/evaluate-all/', evaluate_all_models_view),  # Must come before parameterized route
    path('admin/models/<str:version_id>/evaluate/', evaluate_model_view),
    path('admin/model/reload/', reload_model_view),
    path('admin/training/upload/', upload_training_images_view),
    path('admin/training/status/', get_training_status_view),
    path('admin/training/retrain/', trigger_retrain_view),
    path('admin/training/accept/', accept_model_view),
    path('register/', register_view),
    path('login/', login_view),
    path('me/', me_view),
    path('predict/', predict_plant),
    path('my-predictions/', get_my_predictions),
    path('stats/', public_stats_view),
    path('', health_check),
]
