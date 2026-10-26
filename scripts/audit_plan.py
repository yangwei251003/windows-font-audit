"""Validate a user-selected font plan without writing or removing anything."""
import argparse
import json
from font_plan import default_fonts_dir, read_plan

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--list-file', required=True)
    parser.add_argument('--fonts-dir', help='Override only for isolated fixtures; apply script always uses Windows Fonts.')
    args = parser.parse_args()
    try:
        rows = read_plan(args.list_file, args.fonts_dir or default_fonts_dir())
    except (ValueError, OSError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps({'mode': 'preview-only', 'count': len(rows), 'entries': rows,
        'notice': 'Manual dependency review is still required; this does not authorize deletion.'},
        ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
