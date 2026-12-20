from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from .models import Lokasi


class LokasiAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='tester', password='password123')
        self.lokasi = Lokasi.objects.create(
            nama_tempat='Perpustakaan UI',
            alamat_lengkap='Depok',
            latitude=-6.3646,
            longitude=106.8287,
        )
        self.list_url = reverse('lokasi_api:lokasi_list')
        self.detail_url = reverse('lokasi_api:lokasi_detail', kwargs={'pk': self.lokasi.pk})

    def test_unauthenticated_access_rejected(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_list_and_search_lokasi(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['nama_tempat'], 'Perpustakaan UI')

        empty_search = self.client.get(self.list_url, {'q': 'Bandung'})
        self.assertEqual(empty_search.status_code, status.HTTP_200_OK)
        self.assertEqual(len(empty_search.data), 0)

    def test_create_update_delete_lokasi(self):
        self.client.force_authenticate(user=self.user)
        create_res = self.client.post(
            self.list_url,
            {
                'nama_tempat': 'Fasilkom UI',
                'alamat_lengkap': 'Kampus UI Depok',
                'latitude': -6.3649,
                'longitude': 106.8286,
            },
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        created_id = create_res.data['id']

        patch_res = self.client.patch(
            reverse('lokasi_api:lokasi_detail', kwargs={'pk': created_id}),
            {'alamat_lengkap': 'Gedung Baru Fasilkom'},
            format='json',
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data['alamat_lengkap'], 'Gedung Baru Fasilkom')

        delete_res = self.client.delete(
            reverse('lokasi_api:lokasi_detail', kwargs={'pk': created_id})
        )
        self.assertEqual(delete_res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Lokasi.objects.filter(pk=created_id).exists())
