import os
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Case, CaseCategory, CaseDocument, CaseActivityLog
from .serializers import (
    CaseSerializer,
    CaseCategorySerializer,
    CaseDocumentSerializer,
    CaseActivityLogSerializer,
)


class CaseCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """Anyone authenticated can view categories"""
    queryset = CaseCategory.objects.all()
    serializer_class = CaseCategorySerializer
    permission_classes = [IsAuthenticated]


class CaseViewSet(viewsets.ModelViewSet):
    serializer_class = CaseSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        base_qs = (
            Case.objects.select_related("client", "lawyer", "category")
            .prefetch_related("documents__uploaded_by", "activities__user")
            .order_by("-created_at")
        )

        if user.role == "ADMIN":
            return base_qs

        if user.role == "LAWYER":
            return base_qs.filter(lawyer=user)

        return base_qs.filter(client=user)

    def perform_create(self, serializer):
        case = serializer.save(client=self.request.user)

        CaseActivityLog.objects.create(
            case=case,
            user=self.request.user,
            action_type="Case Created",
            description=f"Case '{case.title}' was created.",
        )

    def perform_update(self, serializer):
        old_status = self.get_object().status
        case = serializer.save()

        if case.status != old_status:
            CaseActivityLog.objects.create(
                case=case,
                user=self.request.user,
                action_type="Status Updated",
                description=f"Status changed from '{old_status}' to '{case.status}'.",
            )

    @action(detail=True, methods=["post"])
    def upload_document(self, request, pk=None):
        case = self.get_object()

        if request.user != case.client and request.user != case.lawyer:
            return Response(
                {"error": "Not authorized to upload to this case."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = CaseDocumentSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(case=case, uploaded_by=request.user)

            CaseActivityLog.objects.create(
                case=case,
                user=request.user,
                action_type="Document Uploaded",
                description=f"Document uploaded by {request.user.username}.",
            )

            return Response(serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=["get"], url_path="documents/(?P<doc_id>[^/.]+)/download")
    def download_document(self, request, pk=None, doc_id=None):
        case = self.get_object()
        if request.user.role != "ADMIN" and request.user not in (case.client, case.lawyer):
            return Response(
                {"error": "Not authorized to download documents for this case."},
                status=status.HTTP_403_FORBIDDEN,
            )

        doc = get_object_or_404(CaseDocument, id=doc_id, case=case)
        if not doc.document or not os.path.exists(doc.document.path):
            return Response({"error": "Document file not found."}, status=status.HTTP_404_NOT_FOUND)

        return FileResponse(
            open(doc.document.path, "rb"),
            as_attachment=True,
            filename=os.path.basename(doc.document.name),
        )

    @action(detail=True, methods=["get"])
    def activity_log(self, request, pk=None):
        case = self.get_object()
        logs = (
            CaseActivityLog.objects.filter(case=case)
            .select_related("user")
            .order_by("-timestamp")
        )
        serializer = CaseActivityLogSerializer(logs, many=True)
        return Response(serializer.data)
