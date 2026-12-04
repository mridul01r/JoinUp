
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Q
from django.core.paginator import Paginator

from .models import Participation
from notifications.models import Notification
from events.models import Event


def redirect_to_event(event):
    return redirect('event_detail', event_id=event.id)


@login_required
@require_POST
def accept_request(request, participation_id):
    with transaction.atomic():
        participation = get_object_or_404(
            Participation.objects.select_for_update().select_related('event'),
            id=participation_id
        )

        event = Event.objects.select_for_update().get(
            id=participation.event_id
        )

        if request.user != event.created_by:
            messages.error(
                request,
                "Only the event creator can manage participation requests."
            )
            return redirect_to_event(event)

        if event.status != 'OPEN':
            messages.error(
                request,
                "This event is not open for participation."
            )
            return redirect_to_event(event)

        if participation.status != 'PENDING':
            messages.error(
                request,
                "There is no pending request to accept."
            )
            return redirect_to_event(event)

        accepted_count = event.participation_requests.filter(
            status='ACCEPTED'
        ).count()

        if accepted_count >= event.max_participants:
            messages.error(request, "Event is full.")
            return redirect_to_event(event)

        participation.status = 'ACCEPTED'
        participation.save(update_fields=['status', 'updated_at'])

        if accepted_count + 1 >= event.max_participants:
            event.status = 'FULL'
            event.save(update_fields=['status', 'updated_at'])

        Notification.objects.create(
            recipient=participation.user,
            event=event,
            message=f'Your request to join {event.title} has been accepted.'
        )

    messages.success(
        request,
        "Participation request accepted successfully."
    )
    return redirect_to_event(event)


@login_required
@require_POST
def reject_request(request, participation_id):
    participation = get_object_or_404(
        Participation.objects.select_related('event', 'user'),
        id=participation_id
    )

    event = participation.event

    if request.user != event.created_by:
        messages.error(
            request,
            "Only the event creator can manage participation requests."
        )
        return redirect_to_event(event)

    if participation.status != 'PENDING':
        messages.error(
            request,
            "There is no pending request to reject."
        )
        return redirect_to_event(event)

    participation.status = 'REJECTED'
    participation.save(update_fields=['status', 'updated_at'])

    Notification.objects.create(
        recipient=participation.user,
        event=event,
        message=f'Your request to join {event.title} has been rejected.'
    )

    messages.success(
        request,
        "Participation request rejected successfully."
    )
    return redirect_to_event(event)


@login_required
@require_POST
def request_to_join(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if request.user == event.created_by:
        messages.error(request, "You cannot join your own event.")
        return redirect_to_event(event)

    if event.status != 'OPEN':
        messages.error(
            request,
            "Event is already full or closed by the owner."
        )
        return redirect_to_event(event)

    accepted_count = event.participation_requests.filter(
        status='ACCEPTED'
    ).count()

    if accepted_count >= event.max_participants:
        messages.error(
            request,
            "You cannot join because the event is already full."
        )
        return redirect_to_event(event)

    participation, created = Participation.objects.get_or_create(
        user=request.user,
        event=event,
        defaults={'status': 'PENDING'}
    )

    if created:
        messages.success(
            request,
            "Your request has been sent successfully."
        )
        return redirect_to_event(event)

    if participation.status == 'REJECTED':
        participation.status = 'PENDING'
        participation.save(update_fields=['status', 'updated_at'])

        messages.success(
            request,
            "Your request has been sent again successfully."
        )
        return redirect_to_event(event)

    messages.error(
        request,
        "Your request already exists. Wait for the owner to change its status."
    )
    return redirect_to_event(event)


@login_required
def owner_requests(request):
    pending_requests = Participation.objects.filter(
        event__created_by=request.user,
        status='PENDING'
    ).select_related(
        'user',
        'event'
    )

    return render(
        request,
        'participation/owner_requests.html',
        {'pending_requests': pending_requests}
    )


@login_required
def my_requests(request):
    my_participations = Participation.objects.filter(
        user=request.user
    ).select_related(
        'event',
        'event__category'
    )

    statistics = my_participations.aggregate(
        pending_count=Count('id', filter=Q(status='PENDING')),
        accepted_count=Count('id', filter=Q(status='ACCEPTED')),
        rejected_count=Count('id', filter=Q(status='REJECTED'))
    )

    total_request = my_participations.count()

    accepted_rate = 0
    rejected_rate = 0
    pending_rate = 0

    if total_request:
        accepted_rate = round(
            statistics['accepted_count'] / total_request * 100, 2
        )
        rejected_rate = round(
            statistics['rejected_count'] / total_request * 100, 2
        )
        pending_rate = round(
            statistics['pending_count'] / total_request * 100, 2
        )

    search_query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '')

    filtered_participations = my_participations

    if search_query:
        filtered_participations = filtered_participations.filter(
            event__title__icontains=search_query
        )

    if status_filter in ['PENDING', 'ACCEPTED', 'REJECTED']:
        filtered_participations = filtered_participations.filter(
            status=status_filter
        )

    paginator = Paginator(filtered_participations, 2)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(
        request,
        'participation/my_requests.html',
        {
            'status_filter': status_filter,
            'pending_count': statistics['pending_count'],
            'accepted_count': statistics['accepted_count'],
            'rejected_count': statistics['rejected_count'],
            'total_request': total_request,
            'accepted_rate': accepted_rate,
            'rejected_rate': rejected_rate,
            'pending_rate': pending_rate,
            'search_query': search_query,
            'page_obj': page_obj,
            'my_participations': page_obj,
        }
    )


@login_required
@require_POST
def cancel_request(request, participation_id):
    participation = get_object_or_404(
        Participation.objects.select_related('event'),
        id=participation_id
    )

    event = participation.event

    if request.user != participation.user:
        messages.error(
            request,
            "You are not allowed to perform this action."
        )
        return redirect_to_event(event)

    if participation.status != 'PENDING':
        messages.error(
            request,
            "Only pending requests can be cancelled."
        )
        return redirect_to_event(event)

    participation.delete()

    messages.success(
        request,
        "Your participation request has been cancelled."
    )
    return redirect_to_event(event)
