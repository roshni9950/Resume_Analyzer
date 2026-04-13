"""Helpers for validating and saving uploaded resume files."""

import errno
import os
import uuid
from typing import Any


# Keep uploads inside the local storage folder used by the project.
UPLOAD_DIR = "storage"

# Restrict the POC to the formats described in the design document.
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class UnsupportedFileTypeError(ValueError):
    """Raised when the uploaded file extension is not supported by the analyzer."""


class StoragePermissionError(PermissionError):
    """Raised when the application cannot create or write inside the storage folder."""


class LocalFileStorage:
    """Filesystem-backed upload storage implementation."""

    def save(self, file: Any) -> str:
        """Persist the uploaded file using the legacy file handler."""

        return save_file(file)


def save_file(file):
    """Validate the uploaded file and persist it to local storage."""

    # Reject files that do not have a usable filename.
    if not file or not file.filename:
        raise UnsupportedFileTypeError("A resume file is required.")

    # Validate the extension before writing anything to disk.
    file_ext = get_file_extension(file.filename)
    if file_ext not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise UnsupportedFileTypeError(
            f"Unsupported file format '{file_ext}'. Supported formats: {supported}."
        )

    # Resolve the storage location once so the error message can point to the full path.
    storage_path = os.path.abspath(UPLOAD_DIR)

    try:
        # Ensure the storage directory exists before saving the file.
        os.makedirs(storage_path, exist_ok=True)
    except OSError as exc:
        # Convert folder-permission problems into a clearer domain-specific error.
        if exc.errno in {errno.EACCES, errno.EPERM}:
            raise StoragePermissionError(
                f"No permission to access the storage folder: '{storage_path}'."
            ) from exc
        raise

    # Create a unique storage filename so uploads do not overwrite each other.
    unique_name = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(storage_path, unique_name)

    try:
        # Save the raw uploaded bytes to disk.
        with open(file_path, "wb") as buffer:
            buffer.write(file.file.read())
    except OSError as exc:
        # Surface a storage-permission error when the folder exists but is not writable.
        if exc.errno in {errno.EACCES, errno.EPERM}:
            raise StoragePermissionError(
                f"No permission to access the storage folder: '{storage_path}'."
            ) from exc
        raise

    return file_path


def get_file_extension(filename: str):
    """Return the file extension in lowercase, including the leading dot."""

    # Split the filename once and normalize to lowercase for case-insensitive matching.
    _, extension = os.path.splitext(filename or "")
    return extension.lower()
