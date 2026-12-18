import os
import re

import bleach
from django.core.exceptions import ValidationError
from django.utils.safestring import mark_safe
from PIL import Image

PYTHON_BLOCKLIST = (
    'import os',
    'import subprocess',
    'from os import',
    'from subprocess import',
    'os.system(',
    'os.popen(',
    'subprocess.run(',
    'subprocess.Popen(',
    'subprocess.call(',
    'subprocess.check_output(',
    'pty.spawn(',
    'eval(',
    'exec(',
    '__import__("os")',
    "__import__('os')",
    '__import__("subprocess")',
    "__import__('subprocess')",
    'socket.socket(',
    'webbrowser.open(',
    'pathlib.Path(',
)

CPP_BLOCKLIST = (
    'system(',
    'popen(',
    'exec(',
    'fork(',
    '_wsystem',
    'CreateProcess',
    'ShellExecute',
    'WinExec',
    'socket(',
)

DANGEROUS_UPLOAD_EXTENSIONS = {
    '.exe', '.dll', '.bat', '.cmd', '.com', '.scr', '.jar', '.js', '.vbs',
    '.php', '.asp', '.aspx', '.py', '.sh', '.ps1', '.msi', '.apk', '.iso',
}

ALLOWED_IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp'}
ALLOWED_MEDIA_EXTENSIONS = ALLOWED_IMAGE_EXTENSIONS | {'.pdf', '.txt'}
ALLOWED_RICH_TEXT_TAGS = {'p', 'br', 'strong', 'b', 'em', 'i', 'u', 'ul', 'ol', 'li', 'blockquote', 'code', 'pre', 'h2', 'h3', 'h4', 'a'}
ALLOWED_RICH_TEXT_ATTRIBUTES = {'a': {'href', 'title'}, 'code': {'class'}}


def validate_code_for_sandbox(language, code):
    if not isinstance(code, str) or not code.strip():
        raise ValidationError('Kod bo\'sh bo\'lishi mumkin emas.')

    normalized = (language or '').strip().lower()
    lowered = code.lower()

    if normalized in {'python', 'py'}:
        blocked = [token for token in PYTHON_BLOCKLIST if token in lowered]
        if blocked:
            if 'os' in blocked[0].lower() or 'subprocess' in blocked[0].lower():
                raise ValidationError(
                    'Xavfsizlik qoidalari bo\'yicha Python kodida os yoki subprocess ishlatish taqiqlangan.'
                )
            raise ValidationError(
                'Xavfsizlik qoidalari bo\'yicha Python kodida "' + blocked[0] + '" ishlatish taqiqlangan.'
            )
        return

    if normalized in {'cpp', 'c++', 'c'}:
        matches = [pattern for pattern in CPP_BLOCKLIST if pattern in lowered]
        if matches:
            raise ValidationError(
                'Xavfsizlik qoidalari bo\'yicha C++ kodida "' + matches[0] + '" ishlatish taqiqlangan.'
            )
        for pattern in ('system\\s*\\(', 'popen\\s*\\(', 'exec\\s*\\('):
            if re.search(pattern, lowered):
                raise ValidationError('Xavfsizlik qoidalari bo\'yicha OS buyruqlarini ishlatishga ruxsat yo\'q.')
        return

    raise ValidationError('Ushbu til uchun xavfsiz kod sinovi qo\'llab-quvvatlanmaydi.')


def validate_uploaded_file(uploaded_file, *, max_size_mb=5, allowed_extensions=None):
    if uploaded_file is None:
        raise ValidationError('Fayl tanlanmadi.')

    filename = getattr(uploaded_file, 'name', '') or ''
    extension = os.path.splitext(filename)[1].lower()
    allowed = set(allowed_extensions or ALLOWED_MEDIA_EXTENSIONS)

    if extension in DANGEROUS_UPLOAD_EXTENSIONS or extension not in allowed:
        raise ValidationError('Fayl formati xavfsizlik qoidalariga mos kelmaydi.')

    size = getattr(uploaded_file, 'size', 0) or 0
    if size <= 0:
        raise ValidationError('Bo\'sh fayl yuklab bo\'lmaydi.')

    max_size_bytes = max_size_mb * 1024 * 1024
    if size > max_size_bytes:
        raise ValidationError(f'Fayl hajmi {max_size_mb} MB dan oshib ketdi.')

    return True


def sanitize_rich_text(value):
    """Remove unsafe HTML while preserving a small, fixed rich-text allowlist."""
    if not isinstance(value, str):
        return ''
    cleaned = bleach.clean(
        value,
        tags=ALLOWED_RICH_TEXT_TAGS,
        attributes=ALLOWED_RICH_TEXT_ATTRIBUTES,
        protocols={'http', 'https', 'mailto'},
        strip=True,
    )
    return mark_safe(bleach.linkify(cleaned))


def validate_profile_image(uploaded_file):
    if uploaded_file is None:
        raise ValidationError('Rasm tanlanmadi.')

    filename = getattr(uploaded_file, 'name', '') or ''
    extension = os.path.splitext(filename)[1].lower()
    if extension not in {'.jpg', '.jpeg', '.png', '.webp'}:
        raise ValidationError('Faqat JPG, PNG yoki WebP formatidagi rasmlar qabul qilinadi.')

    size = getattr(uploaded_file, 'size', 0) or 0
    if size <= 0:
        raise ValidationError('Bo‘sh rasm yuklab bo‘lmaydi.')
    if size > 2 * 1024 * 1024:
        raise ValidationError('Rasm hajmi 2 MB dan oshmasligi kerak.')

    try:
        uploaded_file.seek(0)
        with Image.open(uploaded_file) as image:
            image.verify()
        uploaded_file.seek(0)
    except Exception as exc:
        raise ValidationError('Yaroqli rasm fayli emas.') from exc

    return True
