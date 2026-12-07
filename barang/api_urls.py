from django.urls import path

from . import api_views

app_name = 'barang_api'

urlpatterns = [
    path('barang/', api_views.BarangListAPI.as_view(), name='barang_list'),
    path('barang/<int:pk>/', api_views.BarangDetailAPI.as_view(), name='barang_detail'),
]