from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import EmailMessage
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notification, SupportMessage
from .serializers import NotificationSerializer, SupportMessageSerializer

User = get_user_model()


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(
            user=self.request.user
        ).order_by("-created_at")

    @action(detail=True, methods=["post"])
    def mark_as_read(self, request, pk=None):
        notification = self.get_object()

        if notification.user != request.user:
            return Response(
                {"error": "Not authorized."},
                status=status.HTTP_403_FORBIDDEN,
            )

        notification.is_read = True
        notification.save()
        return Response({"message": "Notification marked as read."})

    @action(detail=False, methods=["post"])
    def mark_all_as_read(self, request):
        updated = self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({"message": f"{updated} notifications marked as read."})

    @action(detail=False, methods=["get"])
    def unread_count(self, request):
        count = self.get_queryset().filter(is_read=False).count()
        return Response({"unread_count": count})


class ContactSupportView(APIView):
    """Public endpoint for site complaints, support inquiries, and feedback."""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SupportMessageSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user = request.user if request.user.is_authenticated else None
        support_msg = serializer.save(user=user)
        ticket_ref = f"LC-{support_msg.id}"

        support_email = getattr(settings, "SUPPORT_EMAIL", "support@lawcore.legal")
        from_email = getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@lawcore.legal")

        email_body = (
            f"Ticket Reference: #{ticket_ref}\n"
            f"Category: {support_msg.get_category_display()}\n"
            f"From: {support_msg.name} <{support_msg.email}>\n"
            f"User Account: {user.username if user else 'Guest Visitor'}\n\n"
            f"Message:\n{support_msg.message}\n"
        )

        try:
            email = EmailMessage(
                subject=f"[LawCore #{ticket_ref}] {support_msg.get_category_display()}: {support_msg.subject}",
                body=email_body,
                from_email=from_email,
                to=[support_email],
                reply_to=[support_msg.email],
            )
            email.send(fail_silently=True)
        except Exception:
            pass

        try:
            admins = User.objects.filter(role="ADMIN")
            Notification.objects.bulk_create([
                Notification(
                    user=admin_user,
                    title=f"Support #{ticket_ref} ({support_msg.get_category_display()})",
                    message=f"{support_msg.name} ({support_msg.email}): {support_msg.subject}",
                    notification_type="SYSTEM",
                )
                for admin_user in admins
            ])
        except Exception:
            pass

        return Response(
            {
                "message": f"Your message has been received (Ticket #{ticket_ref}). Our team will respond via email shortly.",
                "ticket_id": ticket_ref,
                "data": SupportMessageSerializer(support_msg).data,
            },
            status=status.HTTP_201_CREATED,
        )
