from django.db import transaction
from rest_framework import serializers

from lokasi.models import Lokasi

from .models import Barang, FotoBarang, Wishlist

MAKS_FOTO = 5
MAKS_UKURAN_FOTO = 5 * 1024 * 1024  # 5 MB


class FotoBarangSerializer(serializers.ModelSerializer):
    # url relatif (contoh: /media/barang/2026/12/rak.jpg), nanti di Flutter digabung sama base url
    url = serializers.SerializerMethodField()

    class Meta:
        model = FotoBarang
        fields = ['id', 'url', 'urutan']

    def get_url(self, obj):
        return obj.gambar.url if obj.gambar else None


class BarangSerializer(serializers.ModelSerializer):
    # data tambahan biar Flutter tinggal tampilkan, tanpa mapping ulang
    kategori_label = serializers.CharField(source='get_kategori_display', read_only=True)
    kondisi_label = serializers.CharField(source='get_kondisi_display', read_only=True)
    tipe_label = serializers.CharField(source='get_tipe_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    metode_pengambilan_label = serializers.CharField(
        source='get_metode_pengambilan_display', read_only=True
    )
    pemilik_id = serializers.IntegerField(source='pemilik.id', read_only=True)
    pemilik_username = serializers.CharField(source='pemilik.username', read_only=True)
    foto = FotoBarangSerializer(many=True, read_only=True)
    lokasi = serializers.SerializerMethodField()
    nama_tempat = serializers.CharField(max_length=150, required=False, allow_blank=True, write_only=True)
    lokasi_nama = serializers.CharField(max_length=150, required=False, allow_blank=True, write_only=True)
    alamat_lengkap = serializers.CharField(required=False, allow_blank=True, write_only=True)
    latitude = serializers.FloatField(required=False, allow_null=True, write_only=True)
    longitude = serializers.FloatField(required=False, allow_null=True, write_only=True)
    is_pemilik = serializers.SerializerMethodField()
    di_wishlist = serializers.SerializerMethodField()

    class Meta:
        model = Barang
        fields = [
            'id', 'judul', 'deskripsi',
            'kategori', 'kategori_label',
            'kondisi', 'kondisi_label',
            'tipe', 'tipe_label',
            'harga',
            'status', 'status_label',
            'metode_pengambilan', 'metode_pengambilan_label',
            'lokasi',
            'nama_tempat', 'lokasi_nama', 'alamat_lengkap', 'latitude', 'longitude',
            'pemilik_id', 'pemilik_username',
            'foto', 'is_pemilik', 'di_wishlist',
            'jumlah_dilihat', 'created_at', 'updated_at',
        ]
        read_only_fields = ['status', 'jumlah_dilihat', 'created_at', 'updated_at']

    def _user(self):
        request = self.context.get('request')
        return request.user if request else None

    def get_lokasi(self, obj):
        if not obj.lokasi:
            return None
        return {
            'nama_tempat': obj.lokasi.nama_tempat,
            'alamat_lengkap': obj.lokasi.alamat_lengkap,
            'latitude': obj.lokasi.latitude,
            'longitude': obj.lokasi.longitude,
        }

    def get_is_pemilik(self, obj):
        user = self._user()
        return bool(user and user.is_authenticated and obj.pemilik_id == user.id)

    def get_di_wishlist(self, obj):
        user = self._user()
        if not (user and user.is_authenticated):
            return False
        return Wishlist.objects.filter(user=user, barang=obj).exists()

    def validate_judul(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Judul wajib diisi.')
        return value

    def validate(self, attrs):
        # samakan aturan dengan form web: barang jual wajib punya harga, donasi harganya 0
        tipe = attrs.get('tipe', getattr(self.instance, 'tipe', None))
        harga = attrs.get('harga', getattr(self.instance, 'harga', 0)) or 0
        if tipe == Barang.Tipe.JUAL and harga <= 0:
            raise serializers.ValidationError({'harga': 'Harga wajib diisi untuk barang yang dijual.'})
        if tipe == Barang.Tipe.DONASI:
            attrs['harga'] = 0

        field_lokasi = ('nama_tempat', 'lokasi_nama', 'alamat_lengkap', 'latitude', 'longitude')
        ada_input_lokasi = any(field in attrs for field in field_lokasi)
        nama_tempat = (attrs.get('nama_tempat') or attrs.get('lokasi_nama') or '').strip()
        ada_latitude = attrs.get('latitude') is not None
        ada_longitude = attrs.get('longitude') is not None
        if ada_latitude != ada_longitude:
            raise serializers.ValidationError(
                {'latitude': 'Latitude dan longitude harus dikirim bersama.'}
            )
        if ada_input_lokasi and (not nama_tempat or not ada_latitude):
            raise serializers.ValidationError(
                {'nama_tempat': 'Nama tempat dan koordinat wajib diisi bersama.'}
            )

        # cek foto yang dikirim dari HP (field multipart bernama "foto", boleh lebih dari satu)
        request = self.context.get('request')
        files = request.FILES.getlist('foto') if request else []
        for f in files:
            if f.size > MAKS_UKURAN_FOTO:
                raise serializers.ValidationError({'foto': f'"{f.name}" lebih dari 5 MB.'})

        hapus_ids = self._hapus_foto_ids()
        foto_lama = list(self.instance.foto.all()) if self.instance else []
        sisa = [f for f in foto_lama if f.pk not in hapus_ids]
        total = len(sisa) + len(files)
        if total == 0:
            raise serializers.ValidationError({'foto': 'Unggah minimal 1 foto barang.'})
        if total > MAKS_FOTO:
            raise serializers.ValidationError({'foto': f'Maksimal {MAKS_FOTO} foto per barang.'})
        return attrs

    def _ambil_data_lokasi(self, validated_data):
        nama_tempat = validated_data.pop('nama_tempat', '').strip()
        lokasi_nama = validated_data.pop('lokasi_nama', '').strip()
        alamat_lengkap = validated_data.pop('alamat_lengkap', '')
        latitude = validated_data.pop('latitude', None)
        longitude = validated_data.pop('longitude', None)

        if not nama_tempat:
            nama_tempat = lokasi_nama
        if not nama_tempat:
            return None
        return {
            'nama_tempat': nama_tempat,
            'alamat_lengkap': alamat_lengkap,
            'latitude': latitude,
            'longitude': longitude,
        }

    def _get_or_create_lokasi(self, data):
        lokasi, _ = Lokasi.objects.get_or_create(
            nama_tempat=data['nama_tempat'],
            latitude=data['latitude'],
            longitude=data['longitude'],
            defaults={'alamat_lengkap': data['alamat_lengkap']},
        )
        return lokasi

    def _hapus_foto_ids(self):
        # id foto lama yang mau dihapus saat edit, dikirim sebagai field "hapus_foto" (boleh berulang)
        request = self.context.get('request')
        if not request:
            return set()
        nilai = request.data.getlist('hapus_foto') if hasattr(request.data, 'getlist') else []
        ids = set()
        for v in nilai:
            # bisa dikirim berulang (hapus_foto=1&hapus_foto=2) atau dipisah koma (hapus_foto=1,2)
            for bagian in str(v).split(','):
                if bagian.strip().isdigit():
                    ids.add(int(bagian.strip()))
        return ids

    def _simpan_foto(self, barang):
        request = self.context.get('request')
        if not request:
            return
        hapus_ids = self._hapus_foto_ids()
        if hapus_ids:
            for foto in barang.foto.filter(pk__in=hapus_ids):
                foto.delete()  # signal post_delete ikut hapus file gambarnya
        urutan_awal = barang.foto.count()
        for i, f in enumerate(request.FILES.getlist('foto')):
            FotoBarang.objects.create(barang=barang, gambar=f, urutan=urutan_awal + i)

    def create(self, validated_data):
        data_lokasi = self._ambil_data_lokasi(validated_data)
        with transaction.atomic():
            barang = super().create(validated_data)
            if data_lokasi:
                barang.lokasi = self._get_or_create_lokasi(data_lokasi)
                barang.save(update_fields=['lokasi', 'updated_at'])
        self._simpan_foto(barang)
        return barang

    def update(self, instance, validated_data):
        data_lokasi = self._ambil_data_lokasi(validated_data)
        metode = validated_data.get(
            'metode_pengambilan', instance.metode_pengambilan
        )
        with transaction.atomic():
            if metode == Barang.MetodePengambilan.KURIR:
                instance.lokasi = None
            elif data_lokasi:
                instance.lokasi = self._get_or_create_lokasi(data_lokasi)
            barang = super().update(instance, validated_data)
        self._simpan_foto(barang)
        return barang


class WishlistSerializer(serializers.ModelSerializer):
    barang = BarangSerializer(read_only=True)

    class Meta:
        model = Wishlist
        fields = ['id', 'barang', 'created_at']