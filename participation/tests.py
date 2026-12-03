from django.test import TestCase
from django.utils import timezone
from django.urls import reverse
from django.db import IntegrityError, transaction
from django.contrib.auth import get_user_model
from events.models import Category, Event
from .models import Participation
from notifications.models import Notification


class ParticipationSecurityTests(TestCase):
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
               username='outsider',
               email='outsider@test.com',
               password='unauthorizedpass123'
        )
        self.unauthorized = unauthorized

        category = Category.objects.create(
            name='Sports'
        )
        self.category = category

        event = Event.objects.create(
            title='Test Cricket Match',
            description='Testing participation security',
            category=self.category,
            created_by= self.owner,
            location='Pune',
            event_date=timezone.now(),
            max_participants=10
        )

        self.event = event

        participation = Participation.objects.create(
            user=self.participant,
            event=self.event,
            status='PENDING'
        )

        self.participation = participation

        pass

    def test_non_owner_cannot_accept_request(self):
        self.client.login(
            username=self.participant.username, 
            password='testpass123'
        )

        url = reverse(
            'accept_request', 
            args=[self.participation.id]
        )

        response = self.client.post(url)

        self.participation.refresh_from_db()

        self.assertEqual(
            self.participation.status, 
            "PENDING"
        )
            
        pass    

    def test_non_owner_cannot_reject_request(self):
       
       self.client.login(
           username=self.unauthorized.username, 
           password='unauthorizedpass123'
           )
       
       url = reverse(
           'reject_request', 
           args=[self.participation.id]
        )
       
       response = self.client.post(url)

       self.participation.refresh_from_db()

       self.assertEqual(
           self.participation.status, 
           "PENDING"
        )   

    def test_owner_can_accept_request(self):
        self.client.login(
            username=self.owner.username,
            password='ownerpass123'
        )

        url = reverse(
            'accept_request',
            args=[self.participation.id]
        )

        response = self.client.post(url)

        self.participation.refresh_from_db()

        self.assertEqual(self.participation.status, 'ACCEPTED')

        accepted_count = self.event.participation_requests.filter(
            status='ACCEPTED'
        ).count()

    
        self.assertLessEqual(
            accepted_count,
            self.event.max_participants
        )

    def test_owner_can_reject_request(self):
        self.client.login(
            username=self.owner.username,
            password='ownerpass123'
        )

        url = reverse(
            'reject_request', 
            args=[self.participation.id]
        )

        response = self.client.post(url)

        self.participation.refresh_from_db()

        self.assertEqual(
            self.participation.status,
            'REJECTED'
        )

    def test_request_after_the_event_status_is_full(self):
        User = get_user_model()

        second_participant = User.objects.create_user(
            username='participant2',
            email='participant2@test.com',
            password='testpass123'
        )

        participation = Participation.objects.create(
            user=second_participant,
            event=self.event,
            status='PENDING'
        )

        self.event.max_participants = 1
        self.event.save()

        self.participation.status = 'ACCEPTED'
        self.participation.save()

        self.event.status = 'FULL'
        self.event.save()

        self.client.login(
            username=self.owner.username, 
            password='ownerpass123'
        )

        url = reverse(
            'accept_request', 
            args=[participation.id]
        )

        response = self.client.post(url)

        participation.refresh_from_db()

        self.assertEqual(participation.status, 'PENDING')
        self.assertEqual(self.event.status, 'FULL')
        self.assertEqual(response.status_code, 302)

    def test_dublicate_request(self):
        participation = Participation(
            user=self.participant,
            event=self.event,
            status='PENDING'
        )

        self.participant.save()

        second_participation = Participation(
            user=self.participant,
            event=self.event,
            status='PENDING'
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                second_participation.save()


    def test_user_cannot_cancel_another_users_request(self):
        self.client.login(
            username=self.unauthorized.username, 
            password='unauthorizedpass123'
        )
               
        url = reverse(
            'cancel_request', 
            args=[self.participation.id]
        )
               
        response = self.client.post(url)
        
        self.participation.refresh_from_db()
        
        self.assertEqual(
            self.participation.status, 
            "PENDING"
        )   
        self.assertTrue(
            Participation.objects.filter(id=self.participation.id).exists()
        )

    def test_user_can_cancel_own_pending_request(self):
        self.client.login(
            username=self.participant.username,
            password='testpass123'
        )

        url = reverse(
            'cancel_request',
            args=[self.participation.id] 
        )

        response = self.client.post(url)

        self.assertFalse(
            Participation.objects.filter(id=self.participation.id).exists()        
        )

    def test_user_cannot_cancel_accepted_request(self):
        self.participation.status = 'ACCEPTED'
        self.participation.save()

        self.client.login(
            username=self.participant.username, 
            password='testpass123'
        )

        url = reverse(
            'cancel_request',
            args=[self.participation.id]
        )

        response = self.client.post(url)

        self.participation.refresh_from_db()

        self.assertTrue(
            Participation.objects.filter(id=self.participation.id).exists()
        )

        self.assertEqual(
            self.participation.status, 'ACCEPTED'
        )


    def test_user_cannot_cancel_rejected_request(self):

        self.participation.status = 'REJECTED'

        self.participation.save()

        self.client.login(
            username=self.participant.username,
            password='testpass123'
        )

        url = reverse(
            'reject_request',
            args=[self.participation.id]
        )

        response = self.client.post(url)

        self.participation.refresh_from_db()

        self.assertTrue(
            Participation.objects.filter(id=self.participation.id).exists()
        )

        self.assertEqual(
            self.participation.status, 'REJECTED'
        )

    def test_unauthenticated_user_cannot_request_to_join(self):
        url = reverse(
            'request_to_join',
            args=[self.event.id]
        )

        response = self.client.post(url)

        self.assertRedirects(
            response,
            reverse('user_login') + '?next=' + reverse('request_to_join', args=[self.event.id])
        )

        self.assertEqual(
            Participation.objects.filter(
                user=self.participant,
                event=self.event
            ).count(),
            1
        )

    def test_unauthenticated_user_cannot_accept_request(self):

        url = reverse(
            'accept_request', 
            args=[self.participation.id]
        )

        response = self.client.post(url)

        self.participation.refresh_from_db()

        self.assertRedirects(
            response,
            reverse('user_login') + '?next=' + reverse('accept_request', args=[self.participation.id])
        )

        self.assertEqual(
            self.participation.status,
            'PENDING'
        )

    def test_unauthenticated_user_cannot_reject_request(self):
    
        url = reverse(
            'reject_request', 
            args=[self.participation.id]
        )
    
        response = self.client.post(url)

        self.participation.refresh_from_db()
            
        self.assertRedirects(
            response,
            reverse('user_login') + '?next=' + reverse('reject_request', args=[self.participation.id])
        )
    
        self.assertEqual(
            self.participation.status,
            'PENDING'
        )

    def test_unauthenticated_user_cannot_cancel_request(self):
    
        url = reverse(
            'cancel_request', 
            args=[self.participation.id]
        )
    
        response = self.client.post(url)

        self.participation.refresh_from_db()
            
        self.assertRedirects(
            response,
            reverse('user_login') + '?next=' + reverse('cancel_request', args=[self.participation.id])
        )
    
        self.assertEqual(
            self.participation.status,
            'PENDING'
        )

    def test_accept_request_with_invalid_id(self):

        self.client.login(
            username=self.owner.username,
            password='ownerpass123'
        )

        url = reverse(
            'accept_request',
            args=[99999]
        )

        response = self.client.post(url)

        self.assertEqual(
            response.status_code,
            404
        )


    def test_reject_request_with_invalid_id(self):

        self.client.login(
            username=self.owner.username,
            password='ownerpass123'
        )

        url = reverse(
            'reject_request',
            args=[99999]
        )

        response = self.client.post(url)

        self.assertEqual(
            response.status_code,
            404
        )


    def test_cancel_request_with_invalid_id(self):

        self.client.login(
            username=self.owner.username,
            password='ownerpass123'
        )

        url = reverse(
            'cancel_request',
            args=[99999]
        )

        response = self.client.post(url)

        self.assertEqual(
            response.status_code,
            404
        )

    def test_notification_created_when_request_is_accepted(self):

        before_count = Notification.objects.filter(
            recipient=self.participant
        ).count()

        self.client.login(
            username=self.owner.username,
            password='ownerpass123'
        )

        url = reverse(
            'accept_request',
            args=[self.participation.id]
        )

        response = self.client.post(url)

        after_count = Notification.objects.filter(
            recipient=self.participant
        ).count()

        self.assertEqual(
            after_count - before_count,
            1
        )

        notification = Notification.objects.filter(
            recipient=self.participant
        ).latest('created_at')
        
        self.assertEqual(
            notification.recipient,
            self.participant
        )

    def test_notification_created_when_request_is_rejected(self):

        before_count = Notification.objects.filter(
            recipient=self.participant
        ).count()

        self.client.login(
            username=self.owner.username,
            password='ownerpass123'
        )

        url = reverse(
            'reject_request',
            args=[self.participation.id]
        )

        response = self.client.post(url)

        after_count = Notification.objects.filter(
            recipient=self.participant
        ).count()

        self.assertEqual(
            after_count - before_count,
            1
        )

        notification = Notification.objects.filter(
            recipient=self.participant
        ).latest('created_at')
        
        self.assertEqual(
            notification.recipient,
            self.participant
        )

    def test_user_cannot_mark_another_user_notification_as_read(self):
        
        notification = Notification.objects.create(
            recipient=self.participant,
            event=self.event,
            message='this is new notification'
        )

        self.client.login(
            username=self.unauthorized.username,
            password='unauthorizedpass123'
        )

        url = reverse(
            'mark_as_read',
            args=[notification.id]
        )

        response = self.client.post(url)

        self.assertEqual(response.status_code, 404)

        notification.refresh_from_db()
        self.assertEqual(
            notification.is_read,
            False
        )

    def test_a_user_can_mark_their_own_notification_as_read(self):

        notification = Notification.objects.create(
            recipient=self.participant,
            event=self.event,
            message='this is new notification'
        )

        self.client.login(
            username=self.participant.username,
            password='testpass123'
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

        notification.refresh_from_db()

        self.assertEqual(
            notification.is_read,
            True
        )

    def test_event_owner_cannot_join_own_event(self):

        before_count = Participation.objects.count()

        self.client.login(
            username=self.owner.username,
            password='ownerpass123'
        )

        url = reverse(
            'request_to_join',
            args=[self.event.id]
        )

        response = self.client.post(url)

        self.assertRedirects(
            response,
            reverse(
                'event_detail',
                args=[self.event.id]
            )
        )

        self.assertEqual(
            Participation.objects.count(),
            before_count
        )

        self.assertEqual(
            list(response.wsgi_request._messages)[0].message,
            "You cannot join your own event."
        )

    
    def test_user_cannot_join_full_event(self):
        self.event.max_participants = 1
        self.event.save()

        self.participation.status = 'ACCEPTED'
        self.participation.save()

        new_user = get_user_model().objects.create_user(
            username='newuser',
            email='newuser@test.com',
            password='newuserpass123'
        )

        self.client.login(
            username=new_user.username,
            password='newuserpass123'
        )

        login_success = self.client.login(
            username=new_user.username,
            password='newuserpass123'
        )

        print("LOGIN SUCCESS:", login_success)

        before_count = Participation.objects.count()

        url = reverse('request_to_join', args=[self.event.id])
        response = self.client.post(url)

        self.assertRedirects(
            response,
            reverse('event_detail', args=[self.event.id])
        )

        self.assertEqual(
            Participation.objects.count(),
            before_count
        )

        self.assertFalse(
            Participation.objects.filter(
                user=new_user,
                event=self.event
            ).exists()
        )


    
    def test_user_cannot_submit_duplicate_pending_request(self):
        self.client.login(
            username=self.participant.username,
            password='testpass123'
        )

        before_count = Participation.objects.count()

        url = reverse(
            'request_to_join',
            args=[self.event.id]
        )

        response = self.client.post(url)

        self.assertRedirects(
            response,
            reverse('event_detail', args=[self.event.id])
        )

        # No additional participation should be created.
        self.assertEqual(
            Participation.objects.count(),
            before_count
        )

        # Only one participation should exist for this user and event.
        self.assertEqual(
            Participation.objects.filter(
                user=self.participant,
                event=self.event
            ).count(),
            1
        )

        # The existing request should remain pending.
        self.participation.refresh_from_db()
        self.assertEqual(self.participation.status, 'PENDING')


    
    def test_event_becomes_full_when_capacity_is_reached(self):
        self.event.max_participants = 1
        self.event.save()

        self.client.login(
            username=self.owner.username,
            password='ownerpass123'
        )

        # Reuse the existing participation from setUp().
        participation = Participation.objects.get(
            user=self.participant,
            event=self.event
        )

        participation.status = 'PENDING'
        participation.save()

        url = reverse(
            'accept_request',
            args=[participation.id]
        )

        response = self.client.post(url)

        self.event.refresh_from_db()
        participation.refresh_from_db()

        self.assertRedirects(
            response,
            reverse('event_detail', args=[self.event.id])
        )

        self.assertEqual(
            self.event.status,
            'FULL'
        )

        self.assertEqual(
            participation.status,
            'ACCEPTED'
        )
