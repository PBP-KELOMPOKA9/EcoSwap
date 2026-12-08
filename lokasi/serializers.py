from rest_framework import serializers

from .models import Lokasi


class LokasiSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lokasi
        fields = ['id', 'nama_tempat', 'alamat_lengkap', 'latitude', 'longitude']

    def validate_nama_tempat(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Nama tempat wajib diisi.')
        return value
