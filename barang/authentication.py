from rest_framework.authentication import SessionAuthentication


class CsrfExemptSessionAuthentication(SessionAuthentication):
    """
    Session auth biasa, tapi tanpa cek CSRF.
    Dipakai karena aplikasi Flutter (pbp_django_auth) kirim cookie sesi
    tanpa token CSRF, jadi request POST/PUT/DELETE dari HP tidak ditolak.
    """

    def enforce_csrf(self, request):
        return