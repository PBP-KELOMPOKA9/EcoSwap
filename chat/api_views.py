from django.shortcuts import get_object_or_404
from django.utils.html import strip_tags
from django.utils import timezone
from django.db.models import Q

from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from barang.authentication import CsrfExemptSessionAuthentication
from .models import Conversation, Message, Notification
from barang.models import Barang
from .serializers import (ConversationSerializer, MessageSerializer, NotificationSerializer)

CHAT_AUTHENTICATION_CLASSES = [
    CsrfExemptSessionAuthentication,
    TokenAuthentication,
]


# === AUTHENTICATION ===

@api_view(["POST"])
@authentication_classes(CHAT_AUTHENTICATION_CLASSES)
@permission_classes([IsAuthenticated])
def api_logout(request):
    if request.auth is not None:
        request.auth.delete()

    return Response(status=status.HTTP_204_NO_CONTENT)


# === CONVERSATION API ===

@api_view(['GET'])
@authentication_classes(CHAT_AUTHENTICATION_CLASSES)
@permission_classes([IsAuthenticated])
def api_daftar_percakapan(request):
    percakapan = Conversation.objects.filter(
        Q(pembeli=request.user) | Q(penjual=request.user)
    ).select_related('barang', 'pembeli', 'penjual')

    serializer = ConversationSerializer(percakapan, many=True)

    return Response({'percakapan': serializer.data})


@api_view(['POST'])
@authentication_classes(CHAT_AUTHENTICATION_CLASSES)
@permission_classes([IsAuthenticated])
def api_mulai_percakapan(request, barang_id):
    barang = get_object_or_404(Barang, pk=barang_id)

    # Pengguna tidak boleh memulai chat dengan dirinya sendiri.
    if barang.pemilik == request.user:
        return Response(
            {'error': 'Kamu tidak bisa memulai chat dengan barang milik sendiri.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Ambil percakapan yang sudah ada atau buat percakapan baru.
    percakapan, dibuat = Conversation.objects.get_or_create(
        barang=barang,
        pembeli=request.user,
        defaults={'penjual': barang.pemilik}
    )

    serializer = ConversationSerializer(percakapan)

    return Response(
        serializer.data,
        status=status.HTTP_201_CREATED if dibuat else status.HTTP_200_OK
    )


# === MESSAGE API ===

@api_view(['GET', 'POST'])
@authentication_classes(CHAT_AUTHENTICATION_CLASSES)
@permission_classes([IsAuthenticated])
def api_pesan(request, percakapan_id):
    percakapan = get_object_or_404(
        Conversation.objects.filter(
            Q(pembeli=request.user) | Q(penjual=request.user)
        ), id=percakapan_id
    )

    # Ambil seluruh pesan
    if request.method == 'GET':
        Message.objects.filter(
            percakapan=percakapan
        ).exclude(
            pengirim=request.user
        ).filter(
            dibaca_pada__isnull=True
        ).update(dibaca_pada=timezone.now())

        Notification.objects.filter(
            penerima=request.user,
            pesan__percakapan=percakapan,
            sudah_dibaca=False
        ).update(sudah_dibaca=True)

        pesan = Message.objects.filter(percakapan=percakapan).select_related('pengirim').order_by('dibuat_pada')
        serializer = MessageSerializer(pesan, many=True, context={'request': request})

        return Response({'pesan': serializer.data})

    # Mengirim pesan baru
    isi = request.data.get('isi', '')

    if not isinstance(isi, str):
        return Response({'error': 'Format pesan harus berubah teks.'}, status=status.HTTP_400_BAD_REQUEST)
    isi = strip_tags(isi).strip()

    if not isi:
        return Response({'error': 'Pesan tidak boleh kosong.'}, status.HTTP_400_BAD_REQUEST)
    if len(isi) > 2000:
        return Response({'error': 'Pesan maksimal 2000 karakter.'}, status.HTTP_400_BAD_REQUEST)

    pesan_baru = Message.objects.create(
        percakapan=percakapan,
        pengirim=request.user,
        isi=isi
    )

    # Tentukan penerima baru
    if request.user == percakapan.pembeli:
        penerima = percakapan.penjual
    else:
        penerima = percakapan.pembeli

    # Buat notifikasi untuk penerima
    Notification.objects.create(penerima=penerima, pesan=pesan_baru)

    # Perbarui waktu aktivitas percakapan
    percakapan.save(update_fields=['diperbarui_pada'])

    serializer = MessageSerializer(pesan_baru, context={'request': request})

    return Response(serializer.data, status.HTTP_201_CREATED)


# === NOTIFICATION API ===

@api_view(['GET'])
@authentication_classes(CHAT_AUTHENTICATION_CLASSES)
@permission_classes([IsAuthenticated])
def api_daftar_notifikasi(request):
    notifikasi = Notification.objects.filter(penerima=request.user).select_related('pesan', 'pesan__pengirim')
    serializer = NotificationSerializer(notifikasi, many=True)

    return Response({'notifikasi': serializer.data})

@api_view(['PATCH'])
@authentication_classes(CHAT_AUTHENTICATION_CLASSES)
@permission_classes([IsAuthenticated])
def api_tandai_notifikasi_dibaca(request, notifikasi_id):
    notifikasi = get_object_or_404(Notification, id=notifikasi_id, penerima=request.user)
    notifikasi.sudah_dibaca = True
    notifikasi.save(update_fields=['sudah_dibaca'])

    serializer = NotificationSerializer(notifikasi)

    return Response({'message': 'Notifikasi berhasil ditandai sebagai dibaca.', 'notifikasi': serializer.data})