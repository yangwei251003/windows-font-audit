"""Back up selected font files and verify SHA-256; does not alter registrations."""
import argparse
import json
from pathlib import Path
import shutil
from font_plan import default_fonts_dir, read_plan, sha256

def backup(plan, fonts_dir, destination):
    rows = read_plan(plan, fonts_dir)
    target = Path(destination).resolve()
    font_root = Path(fonts_dir).resolve()
    if target == font_root or target.is_relative_to(font_root):
        raise ValueError('Backup directory must be outside the font directory.')
    # Fail if the destination already exists; never overwrite another backup.
    target.mkdir(parents=True, exist_ok=False)
    for row in rows:
        output = target / row['filename']
        shutil.copy2(row['original_path'], output)
        if sha256(output) != row['sha256'] or sha256(row['original_path']) != row['sha256']:
            raise ValueError('Source or backup changed; stop before applying any cleanup.')
        row['backup_filename'] = row['filename']
    manifest = {'schema_version': 1, 'verified': True, 'font_root': str(font_root), 'entries': rows}
    (target / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf8')
    return manifest

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--list-file', required=True)
    parser.add_argument('--backup-dir', required=True)
    parser.add_argument('--fonts-dir')
    args = parser.parse_args()
    try:
        result = backup(args.list_file, args.fonts_dir or default_fonts_dir(), args.backup_dir)
    except (ValueError, OSError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps({'backup_verified': True, 'count': len(result['entries'])}))

if __name__ == '__main__':
    main()
