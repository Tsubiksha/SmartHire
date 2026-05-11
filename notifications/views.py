"""
SmartHire - Notifications Views and URLs
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from core.models import Notification


@login_required
def notifications_list(request):
    """View all notifications"""
    notifications = request.user.notifications.all()
    unread_count = notifications.filter(is_read=False).count()

    if request.GET.get('mark_all_read'):
        notifications.filter(is_read=False).update(is_read=True, read_at=timezone.now())
        return redirect('notifications')

    return render(request, 'notifications/list.html', {
        'notifications': notifications[:50],
        'unread_count': unread_count,
        'page_title': 'Notifications',
    })


@login_required
def mark_notification_read(request, notif_id):
    notification = get_object_or_404(Notification, id=notif_id, recipient=request.user)
    notification.is_read = True
    notification.read_at = timezone.now()
    notification.save()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'ok'})
    return redirect('notifications')


@login_required
def notifications_api(request):
    unread = request.user.notifications.filter(is_read=False).count()
    latest = list(request.user.notifications.filter(is_read=False).values(
        'id', 'title', 'message', 'type', 'created_at'
    )[:5])
    for n in latest:
        n['created_at'] = n['created_at'].isoformat()
        n['id'] = str(n['id'])
    return JsonResponse({'unread_count': unread, 'notifications': latest})
