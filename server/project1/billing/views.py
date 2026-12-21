import io
import hmac
import hashlib
import razorpay

from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4

from .models import Invoice
from .serializers import InvoiceSerializer
from .permissions import InvoicePermission
from cases.models import CaseActivityLog
from notifications.models import Notification


def _get_razorpay_credentials():
    key_id = getattr(settings, "RAZORPAY_KEY_ID", "")
    key_secret = getattr(settings, "RAZORPAY_KEY_SECRET", "")
    return key_id, key_secret


class InvoiceViewSet(viewsets.ModelViewSet):
    serializer_class = InvoiceSerializer
    permission_classes = [InvoicePermission]

    def get_queryset(self):
        user = self.request.user
        # Bulk update overdue pending invoices in a single query instead of an N+1 loop
        Invoice.objects.filter(
            status="PENDING",
            due_date__lt=timezone.now().date(),
        ).update(status="OVERDUE")

        base_qs = Invoice.objects.select_related(
            "case", "case__lawyer", "client"
        ).order_by("-created_at")

        if user.role == "ADMIN":
            return base_qs
        if user.role == "LAWYER":
            return base_qs.filter(case__lawyer=user)
        return base_qs.filter(client=user)

    def perform_create(self, serializer):
        case = serializer.validated_data.get("case")
        invoice = serializer.save(client=case.client)

        CaseActivityLog.objects.create(
            case=invoice.case,
            user=self.request.user,
            action_type="Invoice Generated",
            description=f"Invoice of ₹{invoice.amount} generated.",
        )

        Notification.objects.create(
            user=invoice.client,
            title="Invoice Generated",
            message=f"Invoice #{invoice.id} has been generated for your case.",
            notification_type="INVOICE",
        )

        try:
            channel_layer = get_channel_layer()
            async_to_sync(channel_layer.group_send)(
                f"notifications_user_{invoice.client.id}",
                {
                    "type": "send_notification",
                    "title": "Invoice Generated",
                    "message": f"Invoice #{invoice.id} has been generated for your case.",
                    "notification_type": "INVOICE",
                },
            )
        except Exception:
            pass

    @action(detail=True, methods=["post"])
    def create_payment_order(self, request, pk=None):
        invoice = self.get_object()

        if request.user != invoice.client:
            return Response(
                {"error": "Only the client can pay this invoice."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if invoice.status == "PAID":
            return Response(
                {"error": "Invoice is already paid."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if invoice.status == "CANCELLED":
            return Response(
                {"error": "Cancelled invoice cannot be paid."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        key_id, key_secret = _get_razorpay_credentials()
        if not key_id or not key_secret:
            return Response(
                {"error": "Payment gateway credentials are not configured on the server."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        try:
            client = razorpay.Client(auth=(key_id, key_secret))
            amount_paise = int(float(invoice.amount) * 100)

            order_data = {
                "amount": amount_paise,
                "currency": "INR",
                "receipt": f"invoice_{invoice.id}",
                "notes": {
                    "invoice_id": str(invoice.id),
                    "client": invoice.client.username,
                    "case": invoice.case.title,
                },
            }

            razorpay_order = client.order.create(data=order_data)
            invoice.razorpay_order_id = razorpay_order["id"]
            invoice.save()

            return Response({
                "order_id": razorpay_order["id"],
                "amount": amount_paise,
                "currency": "INR",
                "key_id": key_id,
                "invoice_id": invoice.id,
                "description": invoice.description or f"Invoice #{invoice.id} Payment",
                "client_name": invoice.client.username,
                "client_email": invoice.client.email or "",
                "client_phone": invoice.client.phone or "",
            })

        except Exception as e:
            return Response(
                {"error": f"Failed to create payment order: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(detail=True, methods=["post"])
    def verify_payment(self, request, pk=None):
        invoice = self.get_object()

        razorpay_order_id = request.data.get("razorpay_order_id")
        razorpay_payment_id = request.data.get("razorpay_payment_id")
        razorpay_signature = request.data.get("razorpay_signature")

        if not all([razorpay_order_id, razorpay_payment_id, razorpay_signature]):
            return Response(
                {"error": "Missing payment details."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        _, key_secret = _get_razorpay_credentials()
        if not key_secret:
            return Response(
                {"error": "Payment gateway credentials are not configured on the server."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        try:
            message = f"{razorpay_order_id}|{razorpay_payment_id}"
            generated_signature = hmac.new(
                key_secret.encode(),
                message.encode(),
                hashlib.sha256,
            ).hexdigest()

            if not hmac.compare_digest(generated_signature, razorpay_signature):
                return Response(
                    {"error": "Payment verification failed. Invalid signature."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            invoice.status = "PAID"
            invoice.razorpay_payment_id = razorpay_payment_id
            invoice.razorpay_signature = razorpay_signature
            invoice.paid_at = timezone.now()
            invoice.save()

            CaseActivityLog.objects.create(
                case=invoice.case,
                user=request.user,
                action_type="Status Updated",
                description=f"Invoice #{invoice.id} paid via Razorpay. Payment ID: {razorpay_payment_id}",
            )

            Notification.objects.create(
                user=invoice.client,
                title="Payment Successful",
                message=f"Your payment of ₹{invoice.amount} for Invoice #{invoice.id} was successful.",
                notification_type="INVOICE",
            )

            if invoice.case.lawyer:
                Notification.objects.create(
                    user=invoice.case.lawyer,
                    title="Payment Received",
                    message=f"Client {invoice.client.username} paid Invoice #{invoice.id} — ₹{invoice.amount}.",
                    notification_type="INVOICE",
                )

            try:
                channel_layer = get_channel_layer()
                async_to_sync(channel_layer.group_send)(
                    f"notifications_user_{invoice.client.id}",
                    {
                        "type": "send_notification",
                        "title": "Payment Successful",
                        "message": f"Payment of ₹{invoice.amount} received successfully.",
                        "notification_type": "INVOICE",
                    },
                )
            except Exception:
                pass

            return Response({
                "message": "Payment verified successfully.",
                "payment_id": razorpay_payment_id,
                "invoice_id": invoice.id,
            })

        except Exception as e:
            return Response(
                {"error": f"Payment verification error: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(detail=True, methods=["post"])
    def mark_as_paid(self, request, pk=None):
        invoice = self.get_object()
        user = request.user

        if user.role not in ["ADMIN", "LAWYER"]:
            return Response({"error": "Not allowed."}, status=status.HTTP_403_FORBIDDEN)

        if user.role == "LAWYER" and invoice.case.lawyer != user:
            return Response(
                {"error": "You can only mark invoices for your own cases."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if invoice.status == "PAID":
            return Response({"error": "Invoice is already paid."}, status=status.HTTP_400_BAD_REQUEST)

        if invoice.status == "CANCELLED":
            return Response(
                {"error": "Cancelled invoice cannot be marked as paid."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        invoice.status = "PAID"
        invoice.paid_at = timezone.now()
        invoice.save()

        CaseActivityLog.objects.create(
            case=invoice.case,
            user=user,
            action_type="Status Updated",
            description=f"Invoice #{invoice.id} manually marked as PAID.",
        )

        Notification.objects.create(
            user=invoice.client,
            title="Invoice Paid",
            message=f"Invoice #{invoice.id} has been marked as PAID.",
            notification_type="INVOICE",
        )

        return Response({"message": "Invoice marked as PAID successfully."})

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        invoice = self.get_object()

        if request.user.role not in ["ADMIN", "LAWYER"]:
            return Response({"error": "Not allowed."}, status=status.HTTP_403_FORBIDDEN)

        if invoice.status in ["PAID", "CANCELLED"]:
            return Response(
                {"error": f"Cannot cancel — status is {invoice.status}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        invoice.status = "CANCELLED"
        invoice.save()

        Notification.objects.create(
            user=invoice.client,
            title="Invoice Cancelled",
            message=f"Invoice #{invoice.id} has been cancelled.",
            notification_type="INVOICE",
        )

        return Response({"message": "Invoice cancelled successfully."})

    @action(detail=True, methods=["get"])
    def download_invoice(self, request, pk=None):
        invoice = self.get_object()

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        elements = []
        styles = getSampleStyleSheet()

        elements.append(Paragraph("<b>LAWCORE LEGAL PLATFORM</b>", styles["Title"]))
        elements.append(Spacer(1, 20))

        invoice_data = [
            ["Invoice ID", str(invoice.id)],
            ["Case", invoice.case.title],
            ["Client", invoice.client.username],
            ["Amount", f"₹ {invoice.amount}"],
            ["Description", invoice.description or "—"],
            ["Status", invoice.status],
            ["Due Date", str(invoice.due_date) if invoice.due_date else "—"],
            ["Created At", invoice.created_at.strftime("%Y-%m-%d")],
        ]

        if invoice.paid_at:
            invoice_data.append(["Paid At", invoice.paid_at.strftime("%Y-%m-%d %H:%M")])
        if invoice.razorpay_payment_id:
            invoice_data.append(["Payment ID", invoice.razorpay_payment_id])

        table = Table(invoice_data, colWidths=[140, 300])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.lightgrey),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))

        elements.append(table)
        elements.append(Spacer(1, 30))
        elements.append(Paragraph("Thank you for choosing our legal services.", styles["Normal"]))

        doc.build(elements)
        pdf = buffer.getvalue()
        buffer.close()

        response = HttpResponse(content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="invoice_{invoice.id}.pdf"'
        response.write(pdf)
        return response
