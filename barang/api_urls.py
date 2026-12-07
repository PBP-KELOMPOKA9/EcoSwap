from django.urls import path

from . import api_views

app_name = 'barang_api'

urlpatterns = [
    path('barang/', api_views.BarangListCreateAPI.as_view(), name='barang_list'),
    path('barang/saya/', api_views.BarangSayaAPI.as_view(), name='barang_saya'),
    path('barang/<int:pk>/', api_views.BarangDetailAPI.as_view(), name='barang_detail'),
    path('wishlist/', api_views.WishlistListAPI.as_view(), name='wishlist_list'),
    path('wishlist/<int:barang_id>/toggle/', api_views.WishlistToggleAPI.as_view(), name='wishlist_toggle'),
]