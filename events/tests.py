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
            event_date=timezone.now() + timedelta(days=1),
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

    def test_event_creator_can_delete_their_own_event(self):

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

        self.assertFalse(
            Event.objects.filter(id=self.event.id).exists()
        )

    def test_event_creation_with_invalid_form_data(self):

        self.client.login(
            username=self.owner.username, 
            password='ownerpass123'
        )

        url = reverse('create_event')

        invalid_event_data = {
            'title': 'Sunday Football Match updated timing',
            'description': 'Friendly football match',
            'category': self.category.id,
            'location': 'Pune',
            'event_date': timezone.now() + timedelta(days=3),
            'max_participants': 'abc'
        }

        before_count = Event.objects.count()

        response = self.client.post(url, invalid_event_data)

        self.event.refresh_from_db()

        self.assertTrue(
            Event.objects.count(),
            before_count
        )

        self.assertEqual(
            response.status_code, 
            200
        )

        self.assertTrue(response.context['form'].errors)

    def test_event_creation_with_missing_required_fields(self):

        self.client.login(
            username=self.owner.username, 
            password='ownerpass123'
        )

        url = reverse('create_event')

        invalid_event_data = {
            'title': '',
            'description': 'Friendly football match',
            'category': self.category.id,
            'location': 'Pune',
            'event_date': timezone.now() + timedelta(days=3),
            'max_participants': 10
        }

        before_count = Event.objects.count()

        response = self.client.post(url, invalid_event_data)

        self.event.refresh_from_db()

        self.assertTrue(
            Event.objects.count(),
            before_count
        )

        self.assertEqual(Event.objects.count(), before_count)

        self.assertTrue(response.context['form'].errors)

    def test_event_edit_with_invalid_data_does_not_modify_event(self):

        self.client.login(
            username=self.owner.username,
            password='ownerpass123'
        )

        original_title = self.event.title

        edited_event_data = {
            'title': 'Sunday Football Match updated timing',
            'description': 'Friendly football match',
            'category': self.category.id,
            'location': 'Pune',
            'event_date': timezone.now() + timedelta(days=3),
            'max_participants': 'abc'
        }

        url = reverse(
            'edit_event',
            args=[self.event.id]
        )

        response = self.client.post(url, edited_event_data)

        self.event.refresh_from_db()

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(
            self.event.title,
            original_title
        )

        self.assertTrue(response.context['form'].errors)

    def test_event_detail_returns_404_for_invalid_event_id(self):
        url = reverse(
            'event_detail',
            args=[999]
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            404
        )

    def test_event_list_is_accessible_to_unauthenticated_users(self):
        url = reverse('event_list')

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            200
        )

    def test_event_list_pagination_works(self):
        url = reverse('event_list')

        for i in range(7):
            Event.objects.create(
                title=f'New event {i}',
                description=f'Description of new event {i}',
                category=self.category,
                created_by=self.owner,
                location=f'New event location {i}',
                event_date=timezone.now() + timedelta(days=i + 1),
                max_participants=10
            )


        response = self.client.get(url)
        page_obj = response.context['page_obj']

        self.assertEqual(len(page_obj), 5)
        self.assertEqual(page_obj.number, 1)
        self.assertTrue(page_obj.has_next())

        response_page_2 = self.client.get(url, {'page': 2})
        page_obj_2 = response_page_2.context['page_obj']

        print("Total events:", Event.objects.count())
        print("Events on page 1:", len(page_obj))
        print("Events on page 2:", len(page_obj_2))
        print("Total matching events:", page_obj_2.paginator.count)

        self.assertEqual(len(page_obj_2), 3)
        self.assertEqual(page_obj_2.number, 2)
        self.assertTrue(page_obj_2.has_previous())
        self.assertEqual(response_page_2.status_code, 200)

    def test_event_search_filters_by_title(self):

        Event.objects.create(
            title='Sunday Football Match',
            description='Football event',
            category=self.category,
            created_by=self.owner,
            location='Pune',
            event_date=timezone.now() + timedelta(days=2),
            max_participants=10
        )

        Event.objects.create(
            title='Weekend Cricket Match',
            description='Cricket event',
            category=self.category,
            created_by=self.owner,
            location='Pune',
            event_date=timezone.now() + timedelta(days=3),
            max_participants=10
        )

        url = reverse('event_list')

        response = self.client.get(
            url,
            {'q': 'Football'}
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            len(response.context['page_obj']),
            1
        )

        self.assertEqual(
            response.context['page_obj'][0].title,
            'Sunday Football Match'
        )

    def test_event_filter_by_category(self):

        other_category = Category.objects.create(
            name='Music',
            description='Music activities'
        )

        Event.objects.create(
            title='Music Concert',
            description='Live music event',
            category=other_category,
            created_by=self.owner,
            location='Pune',
            event_date=timezone.now() + timedelta(days=2),
            max_participants=10
        )

        url = reverse('event_list')

        response = self.client.get(
            url,
            {'category': self.category.id}
        )

        self.assertEqual(response.status_code, 200)

        events = response.context['page_obj']

        self.assertTrue(
            all(event.category == self.category for event in events)
        )

    def test_event_filter_by_location(self):

        Event.objects.create(
            title='Mumbai Football Match',
            description='Football event',
            category=self.category,
            created_by=self.owner,
            location='Mumbai',
            event_date=timezone.now() + timedelta(days=2),
            max_participants=10
        )

        Event.objects.create(
            title='Delhi Cricket Match',
            description='Cricket event',
            category=self.category,
            created_by=self.owner,
            location='Delhi',
            event_date=timezone.now() + timedelta(days=3),
            max_participants=10
        )

        url = reverse('event_list')

        response = self.client.get(
            url,
            {'location': 'Mumbai'}
        )

        self.assertEqual(response.status_code, 200)

        events = response.context['page_obj']

        self.assertTrue(
            all('Mumbai' in event.location for event in events)
        )

    def test_event_sorting_by_newest(self):

        first_event = Event.objects.create(
            title='First Created Event',
            description='First event',
            category=self.category,
            created_by=self.owner,
            location='Pune',
            event_date=timezone.now() + timedelta(days=2),
            max_participants=10
        )

        second_event = Event.objects.create(
            title='Second Created Event',
            description='Second event',
            category=self.category,
            created_by=self.owner,
            location='Pune',
            event_date=timezone.now() + timedelta(days=3),
            max_participants=10
        )

        url = reverse('event_list')

        response = self.client.get(
            url,
            {'sort': 'newest'}
        )

        self.assertEqual(response.status_code, 200)

        events = list(response.context['page_obj'])

        self.assertEqual(
            events[0].id,
            second_event.id
        )

        self.assertEqual(
            events[1].id,
            first_event.id
        )