from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Barang, Wishlist
from .permissions import IsPemilikOrReadOnly
from .serializers import BarangSerializer, WishlistSerializer

URUTAN = {
    'terbaru': ['-created_at'],
    'termurah': ['harga', '-created_at'],
    'termahal': ['-harga', '-created_at'],
}


def _qs_barang():
    return Barang.objects.select_related('pemilik', 'lokasi').prefetch_related('foto')


class BarangListCreateAPI(generics.ListCreateAPIView):
    """
    GET  /api/barang/   -> daftar barang tersedia
         filter: ?q=kata  ?kategori=buku,furnitur  ?tipe=donasi|jual  ?urut=terbaru|termurah|termahal
    POST /api/barang/   -> tambah barang (wajib login, multipart, field foto boleh lebih dari satu)
    """

    serializer_class = BarangSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        qs = _qs_barang().filter(status=Barang.Status.TERSEDIA)
        params = self.request.query_params

        q = params.get('q', '').strip()
        if q:
            qs = qs.filter(Q(judul__icontains=q) | Q(deskripsi__icontains=q))

        kategori = [
            k for k in params.get('kategori', '').split(',') if k in Barang.Kategori.values
        ]
        if kategori:
            qs = qs.filter(kategori__in=kategori)

        tipe = params.get('tipe', '')
        if tipe in Barang.Tipe.values:
            qs = qs.filter(tipe=tipe)

        urut = params.get('urut', 'terbaru')
        return qs.order_by(*URUTAN.get(urut, URUTAN['terbaru']))

    def perform_create(self, serializer):
        serializer.save(pemilik=self.request.user)


class BarangDetailAPI(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/barang/<id>/  -> detail barang
    PATCH  /api/barang/<id>/  -> edit (hanya pemilik), bisa tambah foto & kirim hapus_foto=<id foto>
    DELETE /api/barang/<id>/  -> hapus (hanya pemilik)
    """

    serializer_class = BarangSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsPemilikOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    queryset = _qs_barang()

    def perform_destroy(self, instance):
        # hapus foto satu-satu supaya file gambarnya ikut terhapus
        for foto in instance.foto.all():
            foto.delete()
        instance.delete()


class BarangSayaAPI(generics.ListAPIView):
    """GET /api/barang/saya/  -> semua barang milik user yang login (semua status)."""

    serializer_class = BarangSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = _qs_barang().filter(pemilik=self.request.user).order_by('-created_at')
        status_dipilih = self.request.query_params.get('status', '')
        if status_dipilih in Barang.Status.values:
            qs = qs.filter(status=status_dipilih)
        return qs


class WishlistListAPI(generics.ListAPIView):
    """GET /api/wishlist/  -> daftar wishlist user yang login."""

    serializer_class = WishlistSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            Wishlist.objects.filter(user=self.request.user)
            .select_related('barang__pemilik', 'barang__lokasi')
            .prefetch_related('barang__foto')
        )


class WishlistToggleAPI(APIView):
    """POST /api/wishlist/<barang_id>/toggle/  -> simpan kalau belum ada, hapus kalau sudah ada."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, barang_id):
        barang = get_object_or_404(Barang, pk=barang_id)
        item, dibuat = Wishlist.objects.get_or_create(user=request.user, barang=barang)
        if not dibuat:
            item.delete()
        jumlah = Wishlist.objects.filter(user=request.user).count()
        return Response({'tersimpan': dibuat, 'jumlah': jumlah}, status=status.HTTP_200_OK)