from rest_framework import serializers

from .models import Conversation, Message, Notification

class MessageSerializer(serializers.ModelSerializer):
    pengirim = serializers.CharField(source='pengirim.username', read_only=True)
    milik_saya = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = [
            'id', 'pengirim', 'isi',
            'dibuat_pada', 'dibaca_pada', 'milik_saya',
        ]
        read_only_fields = [
            'id', 'pengirim', 'dibuat_pada',
            'dibaca_pada', 'milik_saya',
        ]

    def get_milik_saya(self, obj):
        request = self.context.get('request')
        if request is None:
            return False
        return obj.pengirim_id == request.user.id


class ConversationSerializer(serializers.ModelSerializer):
    pembeli = serializers.CharField(source='pembeli.username', read_only=True)
    penjual = serializers.CharField(source='penjual.username', read_only=True)
    barang_judul = serializers.CharField(source='barang.judul', read_only=True)

    class Meta:
        model = Conversation
        fields = [
            'id', 'barang', 'barang_judul', 'penjual',
            'pembeli', 'dibuat_pada', 'diperbarui_pada',
        ]
        read_only_fields = fields


class NotificationSerializer(serializers.ModelSerializer):
    pengirim = serializers.CharField(source='pesan.pengirim.username', read_only=True)
    isi_pesan = serializers.CharField(source='pesan.isi', read_only=True)

    class Meta:
        model = Notification
        fields = [
            'id',
            'pengirim',
            'isi_pesan',
            'dibuat_pada',
            'sudah_dibaca',
        ]
        read_only_fields = fields