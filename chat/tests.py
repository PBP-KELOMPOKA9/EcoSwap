from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase


class ChatTokenAuthenticationTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='chat-user',
            password='test-password',
        )
        self.token = Token.objects.create(user=self.user)

    def test_token_can_access_notifications_api(self):
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.token.key}',
        )

        response = self.client.get('/chat/api/notifikasi/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {'notifikasi': []})
