from rest_framework import generics, permissions

from .models import Barang
from .serializers import BarangSerializer


class BarangListAPI(generics.ListAPIView):
    """GET /api/barang/  -> daftar barang yang masih tersedia."""

    serializer_class = BarangSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return (
            Barang.objects.filter(status=Barang.Status.TERSEDIA)
            .select_related('pemilik', 'lokasi')
            .prefetch_related('foto')
            .order_by('-created_at')
        )


class BarangDetailAPI(generics.RetrieveAPIView):
    """GET /api/barang/<id>/  -> detail satu barang."""

    serializer_class = BarangSerializer
    permission_classes = [permissions.AllowAny]
    queryset = Barang.objects.select_related('pemilik', 'lokasi').prefetch_related('foto')