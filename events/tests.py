from django.test import TestCase
from django.utils import timezone
from django.urls import reverse
from datetime import timedelta
from django.contrib.auth import get_user_model
from .models import Event, Category
from participation.models import Participation


class EventManagementTests(TestCase):

    def setUp(self):
        User = get_user_model()
        owner = User.objects.create_user(
            username='owner',
            email='owner@test.com',
            password='ownerpass123'
        )
        self.owner = owner

        participant = User.objects.create_user(
            username='participant',
            email='participant@test.com',
            password='testpass123'
        )
        self.participant = participant

        unauthorized = User.objects.create_user(
            username='unauthorized',
            email='unauthorized@test.com',
            password='unauthorizedpass123'
        )
        self.unauthorized = unauthorized

        category = Category.objects.create(
            name='Sports',
            description='Sports activities'
        )
        self.category = category

        event = Event.objects.create(
            title='Test Cricket Match',
            description='Testing event management',
            category=self.category,
            created_by=self.owner,
            location='Pune',
            event_date=timezone.now(),
            max_participants=10
        )
        self.event = event

    def test_unauthorized_user_cannot_edit_another_users_event(self):
        self.client.login(
            username=self.unauthorized.username,
            password='unauthorizedpass123'
        )

        url = reverse(
            'edit_event',
            args=[self.event.id]
        )

        response = self.client.get(url)

        self.assertRedirects(
            response,
            reverse('event_list')
        )

        self.assertTrue(
            Event.objects.filter(id=self.event.id).exists()
        )

    def test_unauthorized_user_cannot_delete_another_users_event(self):

        self.client.login(
            username=self.unauthorized.username,
            password='unauthorizedpass123'
        )

        url = reverse(
            'delete_event',
            args=[self.event.id]
        )

        response = self.client.post(url)

        self.assertRedirects(
            response,
            reverse('event_list')
        )

        self.assertTrue(
            Event.objects.filter(id=self.event.id).exists()
        )

    def test_event_with_accepted_participants_cannot_be_edited(self):

        participation = Participation.objects.create(
            user=self.participant,
            event=self.event,
            status='ACCEPTED'
        )

        self.client.login(
            username=self.owner.username,
            password='ownerpass123'
        )

        url = reverse(
            'edit_event',
            args=[self.event.id]
        )

        response = self.client.get(url)

        self.assertRedirects(
            response,
            reverse('event_list')
        )

        self.assertTrue(
            Event.objects.filter(id=self.event.id).exists()
        )

        self.event.refresh_from_db()
        self.assertEqual(self.event.title, 'Test Cricket Match')


    def test_event_with_accepted_participants_cannot_be_deleted(self):

        participation = Participation.objects.create(
            user=self.participant,
            event=self.event,
            status='ACCEPTED'
        )

        self.client.login(
            username=self.owner.username,
            password='ownerpass123'
        )

        url = reverse(
            'delete_event', 
            args=[self.event.id]
        )

        response = self.client.post(url)

        self.assertRedirects(
            response,
            reverse('event_list')
        )

        self.assertTrue(
            Event.objects.filter(id=self.event.id).exists()
        )
        
    def test_cancelled_event_cannot_be_edited(self):
       
        self.event.status = 'CANCELLED'
        self.event.save()

        self.client.login(
            username=self.owner.username,
            password='ownerpass123'
        )

        url = reverse(
            'edit_event', 
            args=[self.event.id]
        )

        response = self.client.get(url)

        self.assertRedirects(
            response,
            reverse('event_list')
        )

        self.assertTrue(
            Event.objects.filter(id=self.event.id).exists()
        )

    def test_cancelled_event_cannot_be_deleted(self):
    
        self.event.status = 'CANCELLED'
        self.event.save()

        self.client.login(
            username=self.owner.username,
            password='ownerpass123'
        )

        url = reverse(
            'delete_event', 
            args=[self.event.id]
        )

        response = self.client.post(url)

        self.assertRedirects(
            response,
            reverse('event_list')
        )

        self.assertTrue(
            Event.objects.filter(id=self.event.id).exists()
        )

    def test_event_creation_assigns_logged_in_user_as_creator(self):

        self.client.login(
            username=self.owner.username,
            password='ownerpass123'
        )

        event_data = {
            'title': 'Sunday Football Match',
            'description': 'Friendly football match',
            'category': self.category.id,
            'location': 'Pune',
            'event_date': timezone.now() + timedelta(days=2),
            'max_participants': 10
        }

        url = reverse(
            'create_event'
        )

        response = self.client.post(
            url, 
            event_data
        )

        self.assertEqual(
            response.status_code, 
            302
        )

        new_event = Event.objects.filter(title='Sunday Football Match').first()

        self.assertTrue(
            Event.objects.filter(id=new_event.id).exists()
        )

        self.assertIsNotNone(new_event)

    def test_unauthenticated_users_cannot_create_events(self):

        event_data = {
            'title': 'Sunday Football Match',
            'description': 'Friendly football match',
            'category': self.category.id,
            'location': 'Pune',
            'event_date': timezone.now() + timedelta(days=2),
            'max_participants': 10
        }

        url = reverse(
            'create_event'
        )

        event_count_before = Event.objects.count()

        response = self.client.post(url, event_data)

        event_count_after = Event.objects.count()

        self.assertRedirects(
            response,
            f"{reverse('user_login')}?next={url}"
        )

        self.assertEqual(
            event_count_before,
            event_count_after
        )

    def test_event_creator_can_successfully_edit_their_own_event(self):

        self.client.login(
            username=self.owner.username,
            password='ownerpass123'
        )

        edited_event_data = {
            'title': 'Sunday Football Match updated timing',
            'description': 'Friendly football match',
            'category': self.category.id,
            'location': 'Pune',
            'event_date': timezone.now() + timedelta(days=3),
            'max_participants': 10
        }

        url = reverse(
            'edit_event',
            args=[self.event.id]
        )

        response = self.client.post(
            url,
            edited_event_data
        )

        self.event.refresh_from_db()

        self.assertEqual(
            response.status_code, 
            302
        )

        self.assertEqual(
            self.event.title,
            'Sunday Football Match updated timing'
        )

    def test_unauthenticated_user_cannot_edit_event(self):

        url = reverse(
            'edit_event',
            args=[self.event.id]
        )

        response = self.client.get(url)

        self.assertRedirects(
            response,
            f"{reverse('user_login')}?next={url}"
        )

    def test_unauthenticated_user_cannot_delete_event(self):

        url = reverse(
            'delete_event',
            args=[self.event.id]
        )

        response = self.client.post(url)

        self.assertRedirects(
            response,
            f"{reverse('user_login')}?next={url}"
        )

        self.assertTrue(
            Event.objects.filter(id=self.event.id).exists()
        )

    def test_authenticated_non_owner_cannot_delete_an_event(self):
        
        self.client.login(
            username=self.unauthorized.username,
            password='unauthorizedpass123'
        )

        url = reverse(
            'delete_event',
            args=[self.event.id]
        )

        response = self.client.post(url)

        self.assertRedirects(
            response,
            reverse('event_list')
        )

        self.assertTrue(
            Event.objects.filter(id=self.event.id).exists()
        )

    def test_authenticated_non_owner_cannot_edit_an_event_through_get(self):
        
        self.client.login(
            username=self.unauthorized.username,
            password='unauthorizedpass123'
        )

        url = reverse(
            'edit_event',
            args=[self.event.id]
        )

        response = self.client.get(url)
        self.event.refresh_from_db()

        self.assertEqual(
            self.event.title,
            'Test Cricket Match'
        )

        self.assertRedirects(
            response,
            reverse('event_list')
        )

        self.assertTrue(
            Event.objects.filter(id=self.event.id).exists()
        )


    def test_authenticated_non_owner_cannot_edit_an_event_through_post(self):

        self.client.login(
            username=self.unauthorized.username,
            password='unauthorizedpass123'
        )

        edited_event_data = {
            'title': 'Sunday Football Match updated timing',
            'description': 'Friendly football match',
            'category': self.category.id,
            'location': 'Pune',
            'event_date': timezone.now() + timedelta(days=3),
            'max_participants': 10
        }

        url = reverse(
            'edit_event',
            args=[self.event.id]
        )

        response = self.client.post(
            url,
            edited_event_data
        )

        self.event.refresh_from_db()

        self.assertRedirects(
            response,
            reverse('event_list')
        )

        self.assertEqual(
            self.event.title,
            'Test Cricket Match'
        )
        