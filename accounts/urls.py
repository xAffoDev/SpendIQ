from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('api/profile/', views.profile_api, name='api-profile'),
    path('api/change-password/', views.change_password_api, name='api-change-password'),
]
