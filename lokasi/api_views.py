from django.db.models import Q
from rest_framework import generics, permissions

from .models import Lokasi
from .serializers import LokasiSerializer


class LokasiListCreateAPI(generics.ListCreateAPIView):
    """
    GET  /api/lokasi/  -> daftar semua lokasi (opsional filter ?q=kata)
    POST /api/lokasi/  -> tambah lokasi baru (wajib login)
    """

    serializer_class = LokasiSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Lokasi.objects.all().order_by('nama_tempat', 'id')
        q = self.request.query_params.get('q', '').strip()
        if q:
            qs = qs.filter(Q(nama_tempat__icontains=q) | Q(alamat_lengkap__icontains=q))
        return qs


class LokasiDetailAPI(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/lokasi/<id>/  -> detail lokasi
    PATCH  /api/lokasi/<id>/  -> edit lokasi
    DELETE /api/lokasi/<id>/  -> hapus lokasi
    """

    serializer_class = LokasiSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Lokasi.objects.all()
