from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST
import json


@ensure_csrf_cookie
@require_GET
def csrf_token_mobile(request):
    return JsonResponse({'csrfToken': get_token(request)})


# endpoint login/logout khusus aplikasi mobile (pbp_django_auth butuh balasan JSON)
@csrf_exempt
@require_POST
def login_mobile(request):
    identifier = request.POST.get('username', '').strip()
    password = request.POST.get('password', '')

    # sama kayak web: boleh login pakai username atau email
    username = identifier
    if '@' in identifier:
        user_by_email = User.objects.filter(email=identifier).first()
        if user_by_email:
            username = user_by_email.username

    user = authenticate(request, username=username, password=password)
    if user is None:
        return JsonResponse(
            {'status': False, 'message': 'Username/email atau password salah!'},
            status=401,
        )
    if not user.is_active:
        return JsonResponse({'status': False, 'message': 'Akun tidak aktif.'}, status=401)

    login(request, user)
    return JsonResponse({
        'status': True,
        'message': 'Login berhasil!',
        'username': user.username,
        'user_id': user.id,
    })


@csrf_exempt
def logout_mobile(request):
    username = request.user.username if request.user.is_authenticated else ''
    logout(request)
    return JsonResponse({'status': True, 'message': 'Berhasil keluar.', 'username': username})

@csrf_exempt
@require_POST
def register_mobile(request):
    # pbp_django_auth postJson ngirim body JSON, form biasa juga tetap diterima
    try:
        data = json.loads(request.body or '{}')
    except ValueError:
        data = request.POST
    username = (data.get('username') or '').strip()
    email = (data.get('email') or '').strip()
    password = data.get('password') or ''
    konfirmasi = data.get('password_confirm') or data.get('confirm_password') or ''

    from profil.views import validasi_kata_sandi

    def gagal(pesan):
        return JsonResponse({'status': False, 'message': pesan}, status=400)

    if not username or not password:
        return gagal('Username dan kata sandi wajib diisi!')
    if password != konfirmasi:
        return gagal('Konfirmasi kata sandi tidak cocok!')
    valid, pesan = validasi_kata_sandi(password, username=username)
    if not valid:
        return gagal(pesan[0].upper() + pesan[1:])
    if User.objects.filter(username__iexact=username).exists():
        return gagal('Username ini sudah terpakai, gunakan yang lain!')
    if email and User.objects.filter(email__iexact=email).exists():
        return gagal('Email ini sudah terdaftar!')

    user = User.objects.create_user(username=username, email=email, password=password)
    return JsonResponse(
        {'status': True, 'message': 'Akun berhasil dibuat! Silakan masuk.', 'username': user.username},
        status=201,
    )