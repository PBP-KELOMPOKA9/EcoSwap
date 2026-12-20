from django.urls import path

from . import api_views

app_name = 'profil_api'

urlpatterns = [
    path('profil/', api_views.api_profil, name='profil'),
    path('transaksi/', api_views.api_daftar_transaksi, name='transaksi_list'),
    path('transaksi/ajukan/<int:barang_id>/', api_views.api_ajukan_transaksi, name='transaksi_ajukan'),
    path('transaksi/<int:transaksi_id>/', api_views.api_detail_transaksi, name='transaksi_detail'),
    path('transaksi/<int:transaksi_id>/<str:aksi>/', api_views.api_ubah_status_transaksi, name='transaksi_aksi'),
]