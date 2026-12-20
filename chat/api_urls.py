from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token

from . import api_views

app_name = "chat_api"

urlpatterns = [
    path('auth/token/', obtain_auth_token, name='token'),
    path('auth/logout/', api_views.api_logout, name='logout'),
    path('', api_views.api_daftar_percakapan, name='daftar_percakapan'),
    path('barang/<int:barang_id>/', api_views.api_mulai_percakapan, name='mulai_percakapan'),
    path('<int:percakapan_id>/pesan/', api_views.api_pesan, name='pesan'),
    path('notifikasi/', api_views.api_daftar_notifikasi, name='daftar_notifikasi'),
    path('notifikasi/<int:notifikasi_id>/dibaca/', api_views.api_tandai_notifikasi_dibaca, name='tanda_notifikasi_dibaca'),
]