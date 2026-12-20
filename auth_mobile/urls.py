from django.urls import path

from . import views

app_name = 'auth_mobile'

urlpatterns = [
    path('csrf/', views.csrf_token_mobile, name='csrf'),
    path('login/', views.login_mobile, name='login'),
    path('logout/', views.logout_mobile, name='logout'),
    path('register/', views.register_mobile, name='register'),
]