from django.urls import path

from . import api_views

app_name = 'lokasi_api'

urlpatterns = [
    path('lokasi/', api_views.LokasiListCreateAPI.as_view(), name='lokasi_list'),
    path('lokasi/<int:pk>/', api_views.LokasiDetailAPI.as_view(), name='lokasi_detail'),
]
