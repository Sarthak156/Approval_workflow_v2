import os
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings

ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx"}


def validate_upload(file: UploadFile) -> None:
    extension = Path(file.filename or "").suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF, DOC, and DOCX files are allowed.",
        )

    max_bytes = settings.max_upload_mb * 1024 * 1024
    file.file.seek(0, os.SEEK_END)
    size = file.file.tell()
    file.file.seek(0)
    if size > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size must not exceed {settings.max_upload_mb} MB.",
        )


def save_upload(file: UploadFile, request_id: str) -> str:
    validate_upload(file)
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    extension = Path(file.filename or "").suffix.lower()
    safe_name = f"{request_id}-{uuid4().hex}{extension}"
    destination = upload_dir / safe_name
    with destination.open("wb") as output:
        output.write(file.file.read())

    return str(destination).replace("\\", "/")
