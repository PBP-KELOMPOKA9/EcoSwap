from rest_framework import serializers
from .models import Ulasan, FotoUlasan


class FotoUlasanSerializer(serializers.ModelSerializer):
    class Meta:
        model = FotoUlasan
        fields = ['id', 'gambar']


class UlasanSerializer(serializers.ModelSerializer):
    username = serializers.ReadOnlyField(source='user.username')
    user_id = serializers.ReadOnlyField(source='user.id')
    barang_id = serializers.ReadOnlyField(source='barang.id')
    barang_judul = serializers.ReadOnlyField(source='barang.judul')
    foto_terlampir = FotoUlasanSerializer(many=True, read_only=True)
    total_likes = serializers.IntegerField(read_only=True)
    is_liked = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()

    class Meta:
        model = Ulasan
        fields = [
            'id',
            'barang_id',
            'barang_judul',
            'user_id',
            'username',
            'rating',
            'komentar',
            'tanggal_dibuat',
            'total_likes',
            'is_liked',
            'is_owner',
            'foto_terlampir',
        ]
        read_only_fields = ['id', 'tanggal_dibuat']

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError('Rating harus antara 1 sampai 5.')
        return value

    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.likes.filter(id=request.user.id).exists()
        return False

    def get_is_owner(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.user_id == request.user.id
        return False