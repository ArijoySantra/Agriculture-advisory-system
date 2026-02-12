from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Homepage (AgroSmart main site - index.html)
    path('', views.index, name='index'),
    path('home/', views.index, name='home'),  # Alias for backward compatibility
    
    # AI Crop Recommendation (ML feature - home.html)
    path('recommendation/', views.crop_recommendation, name='crop_recommendation'),
    
    # Static Pages
    path('about/', views.about, name='about'),
    path('services/', views.services, name='services'),
    path('contact/', views.contact, name='contact'),
    
    # Prediction
    path('predict/', views.predict_crop, name='predict'),
    path('result/', views.result, name='result'),
    path('api/predict/', views.quick_predict, name='api_predict'),
    path('crops/', views.crop_info, name='crop_info'),
    
    # User Authentication
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    
    # User Dashboard & Profile
    path('dashboard/', views.dashboard, name='dashboard'),
    path('profile/', views.profile, name='profile'),
    path('profile/edit/', views.profile_edit, name='profile_edit'), 
    
    path('weather/coords/', views.get_weather_by_coords, name='weather_by_coords'),
    path('weather/ip/', views.get_weather_by_ip, name='weather_by_ip'),
    
    path('soil-test/', views.soil_test_page, name='soil_test'),
    path('api/soil-test/', views.soil_test_api, name='soil_test_api'),
    path('soil-test/results/', views.soil_test_results, name='soil_test_results'),
    # Admin Panel URLs

    path('admin-panel/', views.admin_panel, name='admin_panel'),
    path('admin/delete-user/<int:user_id>/', views.admin_delete_user, name='admin_delete_user'),
    path('admin/delete-message/<int:message_id>/', views.admin_delete_message, name='admin_delete_message'),
    path('admin/toggle-message/<int:message_id>/', views.admin_toggle_message_read, name='admin_toggle_message'),
    path('admin/export-messages/', views.admin_export_messages_csv, name='admin_export_messages'),
    path('admin/export-predictions/', views.admin_export_predictions_csv, name='admin_export_predictions'),
    
    path('pest-control/', views.pest_control, name='pest_control'),
    path('crop-info/', views.crop_info_page, name='crop_info_page'),
    path('fertilizer-advice/', views.fertilizer_advice, name='fertilizer_advice'),

]
