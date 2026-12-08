from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST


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