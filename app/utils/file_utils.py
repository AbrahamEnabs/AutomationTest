import hashlib
import mimetypes
import os
import re
import shutil

from pathlib import Path
from typing import Optional, Union
from uuid import uuid4


# ==========================================================
# SUPPORTED FILE TYPES
# ==========================================================

SUPPORTED_EXTENSIONS = {
    ".csv",
    ".xlsx",
    ".xlsm",
}

SUPPORTED_MIME_TYPES = {
    ".csv": {
        "text/csv",
        "application/csv",
        "application/vnd.ms-excel",
        "text/plain",
    },
    ".xlsx": {
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/octet-stream",
    },
    ".xlsm": {
        "application/vnd.ms-excel.sheet.macroenabled.12",
        "application/octet-stream",
    },
}

DEFAULT_MAX_FILE_SIZE = 100 * 1024 * 1024


# ==========================================================
# FILE EXTENSION OPERATIONS
# ==========================================================

def get_file_extension(
    file_path: Union[str, Path],
) -> str:

    return Path(file_path).suffix.lower()


def is_supported_file(
    file_path: Union[str, Path],
) -> bool:

    return (
        get_file_extension(file_path)
        in SUPPORTED_EXTENSIONS
    )


def validate_file_extension(
    file_path: Union[str, Path],
) -> None:

    extension = get_file_extension(
        file_path
    )

    if extension not in SUPPORTED_EXTENSIONS:

        raise ValueError(
            f"Unsupported file extension: {extension}"
        )


# ==========================================================
# FILE SIZE OPERATIONS
# ==========================================================

def get_file_size(
    file_path: Union[str, Path],
) -> int:

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"File does not exist: {path}"
        )

    return path.stat().st_size


def validate_file_size(
    file_path: Union[str, Path],
    max_size: int = DEFAULT_MAX_FILE_SIZE,
) -> None:

    if max_size <= 0:
        raise ValueError(
            "Maximum file size must be positive."
        )

    actual_size = get_file_size(
        file_path
    )

    if actual_size > max_size:

        raise ValueError(
            f"File exceeds maximum allowed size. "
            f"Maximum: {max_size} bytes. "
            f"Actual: {actual_size} bytes."
        )


# ==========================================================
# FILE EXISTENCE
# ==========================================================

def file_exists(
    file_path: Union[str, Path],
) -> bool:

    return Path(file_path).is_file()


def validate_file_exists(
    file_path: Union[str, Path],
) -> Path:

    path = Path(file_path)

    if not path.is_file():

        raise FileNotFoundError(
            f"File not found: {path}"
        )

    return path


# ==========================================================
# DIRECTORY MANAGEMENT
# ==========================================================

def create_directory(
    directory_path: Union[str, Path],
) -> Path:

    path = Path(directory_path)

    path.mkdir(
        parents=True,
        exist_ok=True,
    )

    return path


def delete_directory(
    directory_path: Union[str, Path],
    force: bool = False,
) -> None:

    path = Path(directory_path)

    if not path.exists():
        return

    if not path.is_dir():
        raise NotADirectoryError(
            f"Not a directory: {path}"
        )

    if force:
        shutil.rmtree(path)
    else:
        path.rmdir()


# ==========================================================
# FILENAME OPERATIONS
# ==========================================================

def sanitize_filename(
    filename: str,
) -> str:

    if not filename or not filename.strip():
        raise ValueError(
            "Filename cannot be empty."
        )

    filename = Path(filename).name

    filename = re.sub(
        r"[^A-Za-z0-9._-]",
        "_",
        filename,
    )

    filename = filename.strip("._")

    if not filename:
        raise ValueError(
            "Invalid filename."
        )

    return filename


def generate_unique_filename(
    filename: str,
) -> str:

    safe_name = sanitize_filename(
        filename
    )

    path = Path(safe_name)

    unique_id = uuid4().hex[:12]

    return (
        f"{path.stem}_{unique_id}"
        f"{path.suffix}"
    )


# ==========================================================
# FILE HASHING
# ==========================================================

def calculate_file_hash(
    file_path: Union[str, Path],
    algorithm: str = "sha256",
    chunk_size: int = 1024 * 1024,
) -> str:

    path = validate_file_exists(
        file_path
    )

    digest = hashlib.new(
        algorithm
    )

    with path.open("rb") as file:

        while True:

            chunk = file.read(
                chunk_size
            )

            if not chunk:
                break

            digest.update(chunk)

    return digest.hexdigest()


# ==========================================================
# MIME TYPE OPERATIONS
# ==========================================================

def get_mime_type(
    file_path: Union[str, Path],
) -> Optional[str]:

    mime_type, _ = mimetypes.guess_type(
        str(file_path)
    )

    return mime_type


def validate_mime_type(
    file_path: Union[str, Path],
    detected_mime_type: Optional[str] = None,
) -> None:

    extension = get_file_extension(
        file_path
    )

    if extension not in SUPPORTED_MIME_TYPES:

        raise ValueError(
            f"Unsupported file extension: {extension}"
        )

    allowed_types = SUPPORTED_MIME_TYPES[
        extension
    ]

    if detected_mime_type is None:
        return

    if detected_mime_type not in allowed_types:

        raise ValueError(
            f"Invalid MIME type for {extension}: "
            f"{detected_mime_type}"
        )


# ==========================================================
# FILE METADATA
# ==========================================================

def get_file_metadata(
    file_path: Union[str, Path],
) -> dict:

    path = validate_file_exists(
        file_path
    )

    stat = path.stat()

    return {
        "filename": path.name,
        "extension": path.suffix.lower(),
        "size_bytes": stat.st_size,
        "size_mb": round(
            stat.st_size / (1024 * 1024),
            2,
        ),
        "mime_type": get_mime_type(path),
        "absolute_path": str(path.resolve()),
        "modified_time": stat.st_mtime,
    }


# ==========================================================
# FILE COPY OPERATIONS
# ==========================================================

def copy_file(
    source: Union[str, Path],
    destination: Union[str, Path],
) -> Path:

    source_path = validate_file_exists(
        source
    )

    destination_path = Path(
        destination
    )

    create_directory(
        destination_path.parent
    )

    shutil.copy2(
        source_path,
        destination_path,
    )

    return destination_path


# ==========================================================
# FILE CLEANUP
# ==========================================================

def delete_file(
    file_path: Union[str, Path],
) -> None:

    path = Path(file_path)

    if path.exists():

        if not path.is_file():
            raise IsADirectoryError(
                f"Not a file: {path}"
            )

        path.unlink()