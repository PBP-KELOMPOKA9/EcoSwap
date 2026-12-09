from django.db.models import Avg, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from barang.models import Barang
from .models import Transaksi, UserProfile


# ---------- helper kecil ----------

def _url_media(request, field):
    # balikin url relatif (/media/...) biar mobile tinggal nambahin base url
    if not field:
        return ''
    try:
        return field.url
    except ValueError:
        return ''


def _ringkas_barang(barang):
    foto = barang.foto.first()
    return {
        'id': barang.id,
        'judul': barang.judul,
        'tipe': barang.tipe,
        'tipe_label': barang.get_tipe_display(),
        'harga': barang.harga,
        'status': barang.status,
        'status_label': barang.get_status_display(),
        'foto_url': foto.gambar.url if foto else '',
        'metode_pengambilan_label': barang.get_metode_pengambilan_display(),
        'lokasi': (
            {'nama_tempat': barang.lokasi.nama_tempat, 'alamat_lengkap': barang.lokasi.alamat_lengkap}
            if barang.lokasi_id else None
        ),
    }


def _ringkas_user(user):
    profil = getattr(user, 'profile', None)
    return {
        'id': user.id,
        'username': user.username,
        'nama': user.get_full_name() or user.username,
        'nomor_telepon': (profil.nomor_telepon or '') if profil else '',
        'domisili': (profil.domisili or '') if profil else '',
    }


def _aksi_tersedia(transaksi, user):
    # tombol apa aja yang boleh muncul buat user ini di transaksi ini
    aksi = []
    if transaksi.pemilik_id == user.id and transaksi.status == 'diajukan':
        aksi += ['terima', 'tolak']
    if transaksi.pemohon_id == user.id and transaksi.status in ('diajukan', 'diterima'):
        aksi.append('batalkan')
    if transaksi.status == 'diterima':
        if _perlu_bayar(transaksi) and not transaksi.pembayaran_lunas:
            if transaksi.pemohon_id == user.id and not transaksi.dibayar_pada:
                aksi.append('bayar')
            if transaksi.pemilik_id == user.id and transaksi.dibayar_pada:
                aksi.append('konfirmasi_bayar')
        elif user.id in (transaksi.pemilik_id, transaksi.pemohon_id):
            aksi.append('selesai')
    return aksi


def _perlu_bayar(transaksi):
    return transaksi.barang.tipe == 'jual' and transaksi.barang.harga > 0


def _info_pembayaran(transaksi):
    if not _perlu_bayar(transaksi):
        tahap = 'tidak_perlu'
    elif transaksi.pembayaran_lunas:
        tahap = 'lunas'
    elif transaksi.dibayar_pada:
        tahap = 'menunggu_konfirmasi'
    else:
        tahap = 'belum_bayar'
    return {
        'perlu': _perlu_bayar(transaksi),
        'tahap': tahap,
        'lunas': transaksi.pembayaran_lunas,
        'metode': transaksi.metode_pembayaran,
        'metode_label': transaksi.get_metode_pembayaran_display() if transaksi.metode_pembayaran else '',
        'total': transaksi.barang.harga if _perlu_bayar(transaksi) else 0,
        'bukti_url': _url_media(None, transaksi.bukti_pembayaran),
        'catatan': transaksi.catatan_pembayaran or '',
        'dibayar_pada': transaksi.dibayar_pada.isoformat() if transaksi.dibayar_pada else None,
    }


def _serialisasi_transaksi(transaksi, user):
    return {
        'id': transaksi.id,
        'status': transaksi.status,
        'status_label': transaksi.get_status_display(),
        'pesan': transaksi.pesan or '',
        'peran': 'pemilik' if transaksi.pemilik_id == user.id else 'pemohon',
        'barang': _ringkas_barang(transaksi.barang),
        'pemohon': _ringkas_user(transaksi.pemohon),
        'pemilik': _ringkas_user(transaksi.pemilik),
        'aksi': _aksi_tersedia(transaksi, user),
        'pembayaran': _info_pembayaran(transaksi),
        'created_at': transaksi.created_at.isoformat(),
        'updated_at': transaksi.updated_at.isoformat(),
    }


def _statistik(user):
    selesai = Transaksi.objects.filter(status='selesai')
    from ulasan.models import Ulasan
    rating = Ulasan.objects.filter(barang__pemilik=user).aggregate(rata=Avg('rating'))['rata']
    return {
        'didonasikan': selesai.filter(pemilik=user, barang__tipe='donasi').count(),
        'terjual': selesai.filter(pemilik=user, barang__tipe='jual').count(),
        'didapat': selesai.filter(pemohon=user).count(),
        'barang_aktif': Barang.objects.filter(pemilik=user, status='tersedia').count(),
        'rating': round(rating, 1) if rating else 0,
        'jumlah_ulasan': Ulasan.objects.filter(barang__pemilik=user).count(),
    }


def _data_profil(request, user):
    profil, _ = UserProfile.objects.get_or_create(user=user)
    return {
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'nama_lengkap': user.get_full_name(),
        'nomor_telepon': profil.nomor_telepon or '',
        'fakultas': profil.fakultas or '',
        'domisili': profil.domisili or '',
        'bio': profil.bio or '',
        'foto_profil': _url_media(request, profil.foto_profil),
        'statistik': _statistik(user),
    }


# ---------- profil ----------

@api_view(['GET', 'PATCH'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def api_profil(request):
    user = request.user
    if request.method == 'GET':
        return Response(_data_profil(request, user))

    data = request.data
    profil, _ = UserProfile.objects.get_or_create(user=user)

    nomor = data.get('nomor_telepon')
    if nomor is not None:
        nomor = nomor.strip()
        if nomor and not (nomor.isdigit() and (nomor.startswith('08') or nomor.startswith('62')) and 10 <= len(nomor) <= 15):
            return Response(
                {'detail': 'Nomor WhatsApp tidak valid, harus angka diawali 08 atau 62 (contoh 081234567890).'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        profil.nomor_telepon = nomor

    if 'nama_lengkap' in data:
        bagian = data.get('nama_lengkap', '').strip().split(' ', 1)
        user.first_name = bagian[0][:150]
        user.last_name = bagian[1][:150] if len(bagian) > 1 else ''
    if 'email' in data:
        user.email = data.get('email', '').strip()
    for field in ('fakultas', 'domisili', 'bio'):
        if field in data:
            setattr(profil, field, data.get(field, '').strip())
    if 'foto_profil' in request.FILES:
        profil.foto_profil = request.FILES['foto_profil']

    user.save()
    profil.save()
    return Response(_data_profil(request, user))


# ---------- transaksi ----------

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_daftar_transaksi(request):
    user = request.user
    qs = Transaksi.objects.select_related('barang', 'pemohon', 'pemilik').order_by('-updated_at')
    masuk = qs.filter(pemilik=user)
    pengajuan = qs.filter(pemohon=user)
    semua = qs.filter(Q(pemilik=user) | Q(pemohon=user))

    return Response({
        'masuk': [_serialisasi_transaksi(t, user) for t in masuk],
        'pengajuan': [_serialisasi_transaksi(t, user) for t in pengajuan],
        'ringkasan': {
            'total': semua.count(),
            'menunggu': semua.filter(status='diajukan').count(),
            'diterima': semua.filter(status='diterima').count(),
            'selesai': semua.filter(status='selesai').count(),
        },
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_ajukan_transaksi(request, barang_id):
    barang = get_object_or_404(Barang, pk=barang_id)
    user = request.user

    if barang.pemilik_id == user.id:
        return Response({'detail': 'Kamu tidak bisa mengajukan minat ke barang milikmu sendiri.'},
                        status=status.HTTP_400_BAD_REQUEST)
    if barang.status != 'tersedia':
        return Response({'detail': 'Barang ini sudah tidak tersedia.'},
                        status=status.HTTP_400_BAD_REQUEST)
    if Transaksi.objects.filter(barang=barang, pemohon=user, status__in=['diajukan', 'diterima']).exists():
        return Response({'detail': 'Kamu sudah punya pengajuan aktif untuk barang ini.'},
                        status=status.HTTP_400_BAD_REQUEST)

    pesan = (request.data.get('pesan') or '').strip()
    if not pesan:
        pesan = f'Halo! Saya berminat dengan barang "{barang.judul}".'

    transaksi = Transaksi.objects.create(
        barang=barang, pemohon=user, pemilik=barang.pemilik, pesan=pesan[:500], status='diajukan'
    )
    return Response(_serialisasi_transaksi(transaksi, user), status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def api_ubah_status_transaksi(request, transaksi_id, aksi):
    transaksi = get_object_or_404(Transaksi, pk=transaksi_id)
    user = request.user

    if aksi == 'selesai' and transaksi.status == 'diterima' and _perlu_bayar(transaksi) and not transaksi.pembayaran_lunas:
        return Response({'detail': 'Pembayaran belum lunas.'},
                        status=status.HTTP_400_BAD_REQUEST)
    if aksi not in _aksi_tersedia(transaksi, user):
        return Response({'detail': 'Aksi ini tidak bisa dilakukan untuk transaksi ini.'},
                        status=status.HTTP_400_BAD_REQUEST)

    barang = transaksi.barang
    if aksi == 'bayar':
        metode = (request.data.get('metode') or '').strip()
        if metode not in dict(Transaksi.METODE_PEMBAYARAN_CHOICES):
            return Response({'detail': 'Pilih metode pembayaran terlebih dahulu.'},
                            status=status.HTTP_400_BAD_REQUEST)
        bukti = request.FILES.get('bukti')
        if metode != 'cod' and not bukti:
            return Response({'detail': 'Unggah foto bukti pembayaran dulu ya.'},
                            status=status.HTTP_400_BAD_REQUEST)
        if bukti and bukti.size > 5 * 1024 * 1024:
            return Response({'detail': 'Ukuran bukti maksimal 5 MB.'},
                            status=status.HTTP_400_BAD_REQUEST)
        transaksi.metode_pembayaran = metode
        transaksi.catatan_pembayaran = (request.data.get('catatan') or '').strip()[:300]
        if bukti:
            transaksi.bukti_pembayaran = bukti
        transaksi.dibayar_pada = timezone.now()
        transaksi.pembayaran_lunas = metode == 'cod'  # cod dibayar tunai saat ketemu
        transaksi.save()
        data = _serialisasi_transaksi(transaksi, user)
        data['message'] = (
            'Siap! Siapkan uang pas saat bertemu pemilik.' if metode == 'cod'
            else 'Bukti terkirim, menunggu pemilik mengecek pembayaran.'
        )
        return Response(data)

    if aksi == 'konfirmasi_bayar':
        transaksi.pembayaran_lunas = True
        transaksi.save()
        data = _serialisasi_transaksi(transaksi, user)
        data['message'] = 'Pembayaran dikonfirmasi lunas. Atur serah terima dengan pembeli.'
        return Response(data)

    if aksi == 'terima':
        if barang.status != 'tersedia':
            return Response({'detail': 'Barang ini sudah dipesan orang lain.'},
                            status=status.HTTP_400_BAD_REQUEST)
        transaksi.status = 'diterima'
        barang.status = 'dipesan'
        pesan = 'Pengajuan diterima. Hubungi pemohon untuk serah terima barang.'
    elif aksi == 'tolak':
        transaksi.status = 'ditolak'
        pesan = 'Pengajuan ditolak.'
    elif aksi == 'batalkan':
        if transaksi.status == 'diterima':
            barang.status = 'tersedia'  # barang dibuka lagi buat yang lain
        transaksi.status = 'dibatalkan'
        pesan = 'Pengajuan dibatalkan.'
    else:  # selesai
        transaksi.status = 'selesai'
        barang.status = 'selesai'
        pesan = 'Transaksi selesai. Terima kasih sudah ikut berbagi!'

    transaksi.save()
    barang.save()

    # kalau barang sudah diterima/selesai, pengajuan lain yang masih menunggu otomatis ditolak
    if transaksi.status in ('diterima', 'selesai'):
        Transaksi.objects.filter(barang=barang, status='diajukan').exclude(pk=transaksi.pk).update(status='ditolak')

    data = _serialisasi_transaksi(transaksi, user)
    data['message'] = pesan
    return Response(data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_detail_transaksi(request, transaksi_id):
    transaksi = get_object_or_404(
        Transaksi.objects.select_related('barang', 'pemohon', 'pemilik'), pk=transaksi_id
    )
    if request.user.id not in (transaksi.pemilik_id, transaksi.pemohon_id):
        return Response({'detail': 'Kamu tidak punya akses ke transaksi ini.'},
                        status=status.HTTP_403_FORBIDDEN)
    data = _serialisasi_transaksi(transaksi, request.user)
    data['created_at'] = transaksi.created_at.isoformat()
    return Response(data)