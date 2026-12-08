from django.urls import path
from . import views, api_views

app_name = 'ulasan'

urlpatterns = [
    path('<int:barang_id>/', views.daftar_ulasan, name='daftar_ulasan'),
    path('edit/<int:ulasan_id>/', views.edit_ulasan, name='edit_ulasan'),
    path('hapus/<int:ulasan_id>/', views.hapus_ulasan, name='hapus_ulasan'),
    path('like/<int:ulasan_id>/', views.toggle_like, name='toggle_like'),

    path('api/barang/<int:barang_id>/', api_views.api_daftar_ulasan, name='api_daftar_ulasan'),
    path('api/user/<int:user_id>/', api_views.api_ulasan_by_user, name='api_ulasan_by_user'),
    path('api/saya/', api_views.api_ulasan_saya, name='api_ulasan_saya'),
    path('api/<int:ulasan_id>/', api_views.api_detail_ulasan, name='api_detail_ulasan'),
    path('api/<int:ulasan_id>/like/', api_views.api_toggle_like, name='api_toggle_like'),
]