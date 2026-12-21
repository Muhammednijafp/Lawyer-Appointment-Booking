from pathlib import Path
from django.core.exceptions import ValidationError

ALLOWED_DOCUMENT_EXTENSIONS = {'.pdf', '.doc', '.docx', '.jpg', '.jpeg', '.png'}
ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}

MAX_DOCUMENT_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024      # 5 MB


def validate_uploaded_file(file_obj, allowed_extensions, max_size_bytes):
    """Validate uploaded file extension and byte size."""
    if not file_obj:
        return file_obj

    ext = Path(file_obj.name).suffix.lower()
    if ext not in allowed_extensions:
        allowed_list = ", ".join(sorted(allowed_extensions))
        raise ValidationError(f"Unsupported file type '{ext}'. Allowed: {allowed_list}.")

    if file_obj.size > max_size_bytes:
        max_mb = max_size_bytes // (1024 * 1024)
        raise ValidationError(f"File size exceeds maximum allowed limit of {max_mb} MB.")

    return file_obj


def validate_document_file(file_obj):
    return validate_uploaded_file(file_obj, ALLOWED_DOCUMENT_EXTENSIONS, MAX_DOCUMENT_SIZE_BYTES)


def validate_image_file(file_obj):
    return validate_uploaded_file(file_obj, ALLOWED_IMAGE_EXTENSIONS, MAX_IMAGE_SIZE_BYTES)

