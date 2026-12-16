"""Read-only plan validation shared by audit and backup commands."""
import hashlib
import os
from pathlib import Path

# A conservative deny-list is an extra guard, not a complete dependency detector.
PROTECTED_PREFIXES = ('arial', 'calibri', 'cambria', 'candara', 'comic', 'consola',
    'constan', 'corbel', 'cour', 'frank', 'gabriola', 'georgia', 'impact', 'lucon',
    'malgun', 'marlett', 'micross', 'mingliu', 'msjh', 'msyh', 'msyi', 'pala',
    'seg', 'sim', 'sylfaen', 'symbol', 'tahoma', 'times', 'trebuc', 'verdana',
    'webdings', 'wingding', 'yu', 'cm', 'stix', 'dejavumath', 'noto', 'deng')
EXTENSIONS = {'.ttf', '.otf', '.ttc', '.fon'}

def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()

def read_plan(plan, fonts_dir):
    root = Path(fonts_dir).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('Font root must be an existing directory.')
    result = []; seen = set()
    for line_number, line in enumerate(Path(plan).read_text(encoding='utf-8-sig').splitlines(), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split(' | ')
        if len(parts) != 2 or not all(p.strip() for p in parts):
            raise ValueError(f'Invalid plan line {line_number}; expected filename | registry name.')
        filename, registry_name = (p.strip() for p in parts)
        if '/' in filename or '\\' in filename or ':' in filename or filename in ('.', '..'):
            raise ValueError(f'Line {line_number}: use a plain filename, never a path.')
        if Path(filename).suffix.lower() not in EXTENSIONS:
            raise ValueError(f'Line {line_number}: unsupported font extension.')
        if filename.lower().startswith(PROTECTED_PREFIXES):
            raise ValueError(f'Line {line_number}: protected/system/math font family.')
        if filename.lower() in seen:
            raise ValueError(f'Line {line_number}: duplicate filename.')
        seen.add(filename.lower())
        unresolved = root / filename
        if unresolved.is_symlink():
            raise ValueError(f'Line {line_number}: symbolic links are not accepted.')
        target = unresolved.resolve(strict=True)
        if target.parent != root or not target.is_file():
            raise ValueError(f'Line {line_number}: target is not a file directly inside the font root.')
        result.append({'filename': filename, 'registry_name': registry_name,
            'original_path': str(target), 'bytes': target.stat().st_size,
            'sha256': sha256(target)})
    if not result:
        raise ValueError('The plan contains no selected fonts.')
    by_registration = {}
    for row in result:
        key = row['registry_name'].casefold()
        by_registration.setdefault(key, []).append(row['filename'])
    for row in result:
        related = by_registration[row['registry_name'].casefold()]
        if len(related) > 1:
            row['warning'] = 'Multiple files reference this registration. Review before proceeding.'
            row['conflicting_filenames'] = related
    return result

def default_fonts_dir():
    if os.name != 'nt':
        raise ValueError('Real font audit requires Windows. Pass a fixture directory for tests.')
    return Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts'
