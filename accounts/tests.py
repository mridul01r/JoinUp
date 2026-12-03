from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

class UserRegistrationTests(TestCase):

    def test_user_can_register_successfully(self):
        User = get_user_model()
        before_count = User.objects.count()

        url = reverse('register')

        valid_user_data = {
            'username': 'newuser',
            'email': 'newuser@gmail.com',
            'password1': 'newuserpass123',
            'password2': 'newuserpass123'
        }

        response = self.client.post(url, valid_user_data)

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(
            User.objects.count(),
            before_count + 1
        )

        self.assertTrue(
            User.objects.filter(username='newuser').exists()
        )

        self.assertTemplateUsed(
            response,
            'accounts/registration_success.html'
        )

    def test_user_cannot_registre_with_an_already_registered_email(self):

        User = get_user_model()
        before_count = User.objects.count()

        user = User.objects.create_user(
            username='rem',
            email='rem@gmail.com',
            password='mridul@R123'
        )

        valid_user_data = {
            'username': 'newusertest',
            'email': 'rem@gmail.com',
            'password1': 'newuserpass123',
            'password2': 'newuserpass123'
        }

        url = reverse('register')
        response = self.client.post(url, valid_user_data)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            User.objects.count(),
            before_count + 1
        )

        self.assertTrue(response.context['form'].errors)

    def test_user_cannot_register_with_mismatched_passwords(self):

        User = get_user_model()
        before_count = User.objects.count()
        
        valid_user_data = {
            'username': 'newuser',
            'email': 'newuser@gmail.com',
            'password1': 'newuserpass123',
            'password2': 'newuserpass12345'
        }

        url = reverse('register')

        response = self.client.post(url, valid_user_data)

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(
            User.objects.count(),
            before_count
        )

        self.assertTrue(response.context['form'].errors)

    def test_user_cannot_login_with_incorrect_password(self):
        User = get_user_model()

        user = User.objects.create_user(
            username='loginuser',
            email='loginuser@gmail.com',
            password='correctpass123'
        )

        invalid_user_data = {
            'username': 'loginuser',
            'password': 'Incorrectpass123'
        }

        url = reverse('user_login')
        response = self.client.post(url, invalid_user_data)

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertTrue(response.context['form'].errors)

        self.assertFalse(
            self.client.session.get('_auth_user_id')
        )