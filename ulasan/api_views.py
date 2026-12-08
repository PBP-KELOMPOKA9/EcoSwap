from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from barang.models import Barang
from .models import Ulasan, FotoUlasan
from .serializers import UlasanSerializer


def _build_ulasan_summary(queryset, request):
    ulasan_list = queryset.annotate(
        like_count=Count('likes')
    ).order_by('-like_count', '-tanggal_dibuat')

    total_ulasan = ulasan_list.count()
    rata_rata = (
        round(sum(u.rating for u in ulasan_list) / total_ulasan, 1)
        if total_ulasan > 0
        else 0.0
    )
    bintang_stats = {
        str(star): ulasan_list.filter(rating=star).count()
        for star in range(5, 0, -1)
    }

    serializer = UlasanSerializer(
        ulasan_list, many=True, context={'request': request}
    )
    return {
        'total_ulasan': total_ulasan,
        'rata_rata': rata_rata,
        'bintang_stats': bintang_stats,
        'ulasan_list': serializer.data,
    }


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticatedOrReadOnly])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def api_daftar_ulasan(request, barang_id):
    barang = get_object_or_404(Barang, id=barang_id)

    if request.method == 'GET':
        qs = Ulasan.objects.filter(barang=barang)
        data = _build_ulasan_summary(qs, request)
        data['barang_id'] = barang.id
        data['barang_judul'] = barang.judul
        return Response(data, status=status.HTTP_200_OK)

    # POST: Buat ulasan baru
    serializer = UlasanSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        ulasan_baru = serializer.save(barang=barang, user=request.user)
        for f in request.FILES.getlist('gambar'):
            FotoUlasan.objects.create(ulasan=ulasan_baru, gambar=f)

        out = UlasanSerializer(ulasan_baru, context={'request': request})
        return Response(out.data, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticatedOrReadOnly])
def api_ulasan_by_user(request, user_id):
    """Mengambil semua ulasan pada barang milik user tertentu (untuk halaman Profil)."""
    qs = Ulasan.objects.filter(barang__pemilik_id=user_id)
    data = _build_ulasan_summary(qs, request)
    data['pemilik_id'] = user_id
    return Response(data, status=status.HTTP_200_OK)


@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def api_detail_ulasan(request, ulasan_id):
    ulasan = get_object_or_404(Ulasan, id=ulasan_id)

    if request.method == 'GET':
        serializer = UlasanSerializer(ulasan, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    if request.user != ulasan.user:
        return Response(
            {'detail': 'Kamu tidak punya izin mengubah atau menghapus ulasan ini.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    if request.method == 'DELETE':
        ulasan.delete()
        return Response(
            {'detail': 'Ulasan berhasil dihapus.'},
            status=status.HTTP_200_OK,
        )

    # PUT / PATCH: Edit ulasan
    partial = request.method == 'PATCH'
    serializer = UlasanSerializer(
        ulasan, data=request.data, partial=partial, context={'request': request}
    )
    if serializer.is_valid():
        serializer.save()

        deleted_ids = request.data.get('deleted_images', '')
        if deleted_ids:
            if isinstance(deleted_ids, list):
                id_list = [int(i) for i in deleted_ids if str(i).isdigit()]
            else:
                id_list = [
                    int(i.strip())
                    for i in str(deleted_ids).split(',')
                    if i.strip().isdigit()
                ]
            FotoUlasan.objects.filter(id__in=id_list, ulasan=ulasan).delete()

        for f in request.FILES.getlist('gambar'):
            FotoUlasan.objects.create(ulasan=ulasan, gambar=f)

        out = UlasanSerializer(ulasan, context={'request': request})
        return Response(out.data, status=status.HTTP_200_OK)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_toggle_like(request, ulasan_id):
    ulasan = get_object_or_404(Ulasan, id=ulasan_id)

    if request.user in ulasan.likes.all():
        ulasan.likes.remove(request.user)
        liked = False
    else:
        ulasan.likes.add(request.user)
        liked = True

    return Response(
        {'liked': liked, 'total_likes': ulasan.total_likes},
        status=status.HTTP_200_OK,
    )

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_ulasan_saya(request):
    """Ulasan yang diterima pada barang milik user & ulasan yang pernah ditulis user."""
    qs_diterima = Ulasan.objects.filter(barang__pemilik=request.user)
    qs_diberikan = Ulasan.objects.filter(user=request.user).order_by('-tanggal_dibuat')
    return Response(
        {
            'diterima': _build_ulasan_summary(qs_diterima, request),
            'diberikan': UlasanSerializer(
                qs_diberikan, many=True, context={'request': request}
            ).data,
        },
        status=status.HTTP_200_OK,
    )