from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from cases.models import CaseActivityLog
from notifications.models import Notification
from .models import Hearing
from .serializers import HearingSerializer


class HearingViewSet(viewsets.ModelViewSet):
    serializer_class = HearingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        base_qs = Hearing.objects.select_related(
            'case', 'case__client', 'case__lawyer', 'created_by'
        )
        if user.role == 'ADMIN':
            return base_qs.all()
        if user.role == 'LAWYER':
            return base_qs.filter(case__lawyer=user)
        if user.role == 'CLIENT':
            return base_qs.filter(case__client=user)
        return Hearing.objects.none()

    def _ensure_can_modify(self, user, case):
        if user.role == 'ADMIN':
            return
        if user.role == 'LAWYER' and case.lawyer_id == user.id:
            return
        raise PermissionDenied("Only the assigned lawyer or an admin can manage court hearings.")

    def perform_create(self, serializer):
        case = serializer.validated_data['case']
        self._ensure_can_modify(self.request.user, case)

        hearing = serializer.save(created_by=self.request.user)

        CaseActivityLog.objects.create(
            case=case,
            user=self.request.user,
            action_type='Hearing Scheduled',
            description=f"Hearing '{hearing.title}' scheduled at {hearing.court_name} on {hearing.hearing_date.strftime('%Y-%m-%d %H:%M')}.",
        )

        Notification.objects.create(
            user=case.client,
            title='Court Hearing Scheduled',
            message=f"Hearing '{hearing.title}' for '{case.title}' is scheduled at {hearing.court_name}.",
            notification_type='CASE',
        )

        try:
            channel_layer = get_channel_layer()
            async_to_sync(channel_layer.group_send)(
                f"notifications_user_{case.client.id}",
                {
                    "type": "send_notification",
                    "title": "Court Hearing Scheduled",
                    "message": f"Hearing '{hearing.title}' scheduled at {hearing.court_name}.",
                    "notification_type": "CASE",
                },
            )
        except Exception:
            pass

    def perform_update(self, serializer):
        hearing = self.get_object()
        self._ensure_can_modify(self.request.user, hearing.case)
        serializer.save()

    def destroy(self, request, *args, **kwargs):
        hearing = self.get_object()
        self._ensure_can_modify(request.user, hearing.case)
        return super().destroy(request, *args, **kwargs)
