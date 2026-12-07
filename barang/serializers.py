from rest_framework import serializers

from .models import Barang, FotoBarang, Wishlist


class FotoBarangSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = FotoBarang
        fields = ['id', 'url', 'urutan']

    def get_url(self, obj):
        return obj.gambar.url if obj.gambar else None


class BarangSerializer(serializers.ModelSerializer):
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


class WishlistSerializer(serializers.ModelSerializer):
    barang = BarangSerializer(read_only=True)

    class Meta:
        model = Wishlist
        fields = ['id', 'barang', 'created_at']