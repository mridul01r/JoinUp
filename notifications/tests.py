from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from .models import Notification

class NotificationCountTests(TestCase):
    
    def test_unread_notification_count_is_correct(self):
        User = get_user_model()

        user = User.objects.create_user(
            username='notificationuser',
            email='notificationuser@gmail.com',
            password='notificationuserpass123'
        )

        Notification.objects.create(
            recipient=user,
            is_read=False
        )

        Notification.objects.create(
            recipient=user,
            is_read=False
        )

        Notification.objects.create(
            recipient=user,
            is_read=True
        )

        self.client.login(
            username='notificationuser',
            password='notificationuserpass123'
        )

        url = reverse('notification_list')
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.context['unread_count'], 2)

        self.assertEqual(Notification.objects.count(), 3)

    def test_read_notifications_are_not_counted_as_unread(self):
        
        User = get_user_model()

        user = User.objects.create_user(
            username='notificationuser',
            email='notificationuser@gmail.com',
            password='notificationuserpass123'
        )

        notification = Notification.objects.create(
            recipient=user,
            is_read=False
        )

        Notification.objects.create(
            recipient=user,
            is_read=False
        )

        Notification.objects.create(
            recipient=user,
            is_read=False
        )

        self.client.login(
            username=user.username,
            password='notificationuserpass123'
        )

        url = reverse(
            'mark_as_read',
            args=[notification.id]
        )

        response = self.client.post(url)

        self.assertRedirects(
            response,
            reverse('notification_list')
        )

        notification_list_url = reverse('notification_list')
        response = self.client.get(notification_list_url)

        self.assertEqual(response.context['unread_count'], 2)

    def test_unauthenticated_user_cannot_access_notifications(self):

        url = reverse('notification_list')

        response = self.client.get(url)

        self.assertRedirects(
            response,
            f"{reverse('user_login')}?next={url}"
        )

    