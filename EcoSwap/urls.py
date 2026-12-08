"""
URL configuration for EcoSwap project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from profil.views import (
    login_view, register_view, logout_view, profile_view, 
    change_password_view, reset_password_view,
    manajemen_transaksi_view, ajukan_transaksi_view, ubah_status_transaksi_view
)

urlpatterns = [
    path('admin/', admin.site.urls),
    # halaman beranda dan katalog buatan najwa
    path('', include('barang.urls')),

    
    # API untuk aplikasi mobile (modul 1: barang & wishlist)
    path('api/', include('barang.api_urls')),


    # login & logout khusus aplikasi mobile (balasan JSON)
    path('auth/', include('auth_mobile.urls')),

    # fitur chat dan notifikasi
    path('chat/', include('chat.urls')),

    # halaman login, register, logout, dan profil
    path('login/', login_view, name='login'),
    path('register/', register_view, name='register'),
    path('logout/', logout_view, name='logout'),
    path('profil/', profile_view, name='profile'),
    path('profil/ganti-password/', change_password_view, name='change_password'),
    path('profil/reset-password/', reset_password_view, name='reset_password'),

    # alur manajemen transaksi dan barter buatan nayput
    path('transaksi/', manajemen_transaksi_view, name='manajemen_transaksi'),
    path('transaksi/ajukan/<int:barang_id>/', ajukan_transaksi_view, name='ajukan_transaksi'),
    path('transaksi/status/<int:transaksi_id>/<str:aksi>/', ubah_status_transaksi_view, name='ubah_status_transaksi'),

    path('ulasan/', include('ulasan.urls')),
    path('lokasi/', include('lokasi.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)