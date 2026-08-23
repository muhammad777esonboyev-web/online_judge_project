import os
import shutil
import tempfile
import zipfile

from django.core.exceptions import ValidationError

from .models import TestCase

MAX_ZIP_UPLOAD_SIZE = 20 * 1024 * 1024  # 20 MB
MAX_ARCHIVE_FILES = 200
ALLOWED_TEST_EXTENSIONS = {'.in', '.out', '.ans'}
BLOCKED_EXTENSIONS = {
    '.py', '.php', '.exe', '.bat', '.cmd', '.com', '.jar', '.js', '.sh',
    '.dll', '.so', '.dylib', '.ps1', '.vbs', '.msi'
}


def _normalize_archive_member_name(filename):
    """Return a safe basename and reject traversal-style archive entries."""
    if not filename or not isinstance(filename, str):
        raise ValidationError('ZIP archive contains an invalid file name.')

    normalized = filename.replace('\\', '/')
    basename = os.path.basename(normalized)

    if not basename or basename in {'.', '..'}:
        raise ValidationError(f'Unsafe ZIP entry name detected: {filename}')

    if normalized.startswith('/') or normalized.startswith('\\') or '..' in normalized.split('/'):
        raise ValidationError(f'Zip Slip attempt detected: {filename}')

    return basename


def handle_uploaded_test_zip(problem, uploaded_file):
    """
    Safely validate, extract, and import test case pairs from a ZIP archive into the database.

    The archive is unpacked into a temporary directory, every member name is sanitized with
    os.path.basename(), and the temporary directory is deleted in a finally block so no
    temporary files are left behind on disk.
    """
    if uploaded_file is None:
        raise ValidationError('ZIP fayl tanlanmadi.')

    uploaded_file.seek(0, os.SEEK_END)
    file_size = uploaded_file.tell()
    uploaded_file.seek(0)

    if file_size > MAX_ZIP_UPLOAD_SIZE:
        raise ValidationError(
            f'ZIP fayl hajmi {MAX_ZIP_UPLOAD_SIZE / (1024 * 1024):.0f} MB dan oshib ketdi.'
        )

    temp_dir = None
    try:
        temp_dir = tempfile.mkdtemp(prefix='cyberlab_zip_')

        try:
            with zipfile.ZipFile(uploaded_file, 'r') as archive:
                members = archive.infolist()
                if len(members) > MAX_ARCHIVE_FILES:
                    raise ValidationError(
                        f'ZIP archive ichidagi fayllar soni {MAX_ARCHIVE_FILES} tadan oshmasligi kerak.'
                    )

                for member in members:
                    if member.is_dir():
                        continue

                    base_name = _normalize_archive_member_name(member.filename)
                    extension = os.path.splitext(base_name)[1].lower()

                    # Only accept text-style judge files and silently skip executables/scripts.
                    if extension in BLOCKED_EXTENSIONS:
                        continue

                    destination_path = os.path.join(temp_dir, base_name)
                    destination_dir = os.path.dirname(destination_path)
                    if destination_dir and not os.path.exists(destination_dir):
                        os.makedirs(destination_dir, exist_ok=True)

                    with archive.open(member, 'r') as source, open(destination_path, 'wb') as target:
                        shutil.copyfileobj(source, target)
        except zipfile.BadZipFile as exc:
            raise ValueError('Yuklangan fayl haqiqiy ZIP arxiv emas.') from exc

        case_map = {}
        for root, _, filenames in os.walk(temp_dir):
            for filename in filenames:
                file_path = os.path.join(root, filename)
                safe_name = os.path.basename(file_path)
                extension = os.path.splitext(safe_name)[1].lower()

                if extension not in ALLOWED_TEST_EXTENSIONS:
                    continue

                key = os.path.splitext(safe_name)[0].lower()
                with open(file_path, 'r', encoding='utf-8', errors='replace') as handle:
                    content = handle.read()

                if extension == '.in':
                    case_map.setdefault(key, {})['input_data'] = content
                elif extension in {'.out', '.ans'}:
                    case_map.setdefault(key, {})['expected_output'] = content

        created_cases = []
        for payload in case_map.values():
            if 'input_data' not in payload or 'expected_output' not in payload:
                continue

            created_cases.append(
                TestCase(
                    problem=problem,
                    input_data=payload['input_data'],
                    expected_output=payload['expected_output'],
                )
            )

        if created_cases:
            TestCase.objects.bulk_create(created_cases)

        return len(created_cases)

    except (ValidationError, ValueError):
        raise
    except Exception as exc:  # pragma: no cover - final safety net for unexpected runtime issues
        raise ValueError(f'ZIP arxivini qayta ishlashda xatolik yuz berdi: {exc}') from exc
    finally:
        if temp_dir and os.path.exists(temp_dir):
            shutil.rmtree(temp_dir, ignore_errors=True)
