"""Bounded C/C++ upload extraction shared by HTTP and streaming scans."""
import io
import os
import re
import zipfile
from fastapi import HTTPException, UploadFile, status

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_TOTAL_BYTES = 10 * 1024 * 1024
MAX_FILES = 50

C_CPP_EXTENSIONS = {".c", ".h", ".cpp", ".cc", ".cxx", ".hpp", ".hxx"}
NO_SOURCE_FILES_MESSAGE = (
    "This ZIP does not contain any C or C++ source files. "
    "Please upload a ZIP with .c, .cpp, .h, .hpp, .cc, .cxx, or .hxx files."
)


def _normalize_source_newlines(source_code: str) -> str:
    return re.sub(r"\r+\n", "\n", source_code).replace("\r", "\n")


def _suspicious_filename_message(filename: str, *, in_zip: bool = False) -> str:
    location = " inside the ZIP" if in_zip else ""
    upload_target = " and upload the ZIP again" if in_zip else " and upload it again"
    return f"Suspicious file name found{location}: {filename}. Rename the file{upload_target}."


def _normalize_safe_upload_path(filename: str) -> str:
    normalized = (filename or "").replace("\\", "/").strip().lstrip("/")
    parts = normalized.split("/")
    if (
        not normalized
        or normalized.startswith("../")
        or "/../" in normalized
        or normalized.endswith("/..")
        or normalized.startswith("./")
        or "/./" in normalized
        or normalized.endswith("/.")
        or any(part == "" for part in parts)
        or (len(normalized) > 1 and normalized[1] == ":")
        or any(ord(char) < 32 for char in normalized)
    ):
        raise ValueError(filename)
    return normalized


async def _extract_upload_files(files: list[UploadFile]) -> dict[str, str]:
    extracted: dict[str, str] = {}
    rejected: list[str] = []
    total_bytes = 0
    if len(files) > MAX_FILES:
        raise HTTPException(413, "Too many uploaded files (maximum 50).")

    for upload in files:
        raw_filename = (upload.filename or "").strip()
        try:
            filename = _normalize_safe_upload_path(raw_filename)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=_suspicious_filename_message(raw_filename or "unnamed file"),
            )
        content = await upload.read(MAX_UPLOAD_BYTES + 1)
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(413, "Upload exceeds the 5 MiB limit.")
        ext = os.path.splitext(filename)[1].lower()

        if ext == ".zip":
            try:
                with zipfile.ZipFile(io.BytesIO(content)) as archive:
                    if len(archive.infolist()) > MAX_FILES:
                        raise HTTPException(413, "ZIP contains too many entries (maximum 50).")
                    for entry in archive.infolist():
                        if entry.is_dir():
                            continue
                        try:
                            inner_name = _normalize_safe_upload_path(entry.filename)
                        except ValueError:
                            raise HTTPException(
                                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                                detail=_suspicious_filename_message(entry.filename, in_zip=True),
                            )
                        inner_ext = os.path.splitext(inner_name)[1].lower()
                        if inner_ext not in C_CPP_EXTENSIONS:
                            rejected.append(inner_name)
                            continue
                        if entry.flag_bits & 1:
                            raise HTTPException(422, "Encrypted ZIP files are not supported.")
                        total_bytes += entry.file_size
                        if entry.file_size > MAX_UPLOAD_BYTES or total_bytes > MAX_TOTAL_BYTES or len(extracted) >= MAX_FILES:
                            raise HTTPException(413, "Expanded source exceeds scan limits (50 files, 10 MiB total).")
                        key = inner_name
                        duplicate_index = 2
                        while key in extracted:
                            stem, suffix = os.path.splitext(inner_name)
                            key = f"{stem}-{duplicate_index}{suffix}"
                            duplicate_index += 1
                        extracted[key] = _normalize_source_newlines(
                            archive.read(entry).decode("utf-8", errors="replace")
                        )
            except zipfile.BadZipFile:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Invalid ZIP archive: {filename}",
                )
            continue

        if ext not in C_CPP_EXTENSIONS:
            rejected.append(filename)
            continue
        total_bytes += len(content)
        if total_bytes > MAX_TOTAL_BYTES or len(extracted) >= MAX_FILES:
            raise HTTPException(413, "Scan exceeds 50 files or 10 MiB total.")
        if filename in extracted:
            raise HTTPException(422, "Duplicate uploaded filename.")
        extracted[filename] = _normalize_source_newlines(content.decode("utf-8", errors="replace"))

    if not extracted:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=NO_SOURCE_FILES_MESSAGE,
        )

    if not any(code.strip() for code in extracted.values()):
        raise HTTPException(422, "Upload contains no source code.")
    return extracted

