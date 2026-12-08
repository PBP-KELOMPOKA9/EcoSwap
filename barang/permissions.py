from rest_framework import permissions


class IsPemilikOrReadOnly(permissions.BasePermission):
    """Semua orang boleh lihat, tapi cuma pemilik barang yang boleh edit/hapus."""

    message = 'Hanya pemilik barang yang boleh mengubah atau menghapus barang ini.'

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.pemilik_id == request.user.id