"""Validate a user-selected font plan without writing or removing anything."""
import argparse
from pathlib import Path
from html import escape

import json
from font_plan import default_fonts_dir, read_plan

def review(rows, path):
    from font_plan import sha256
    manifest = json.loads(path.read_text(encoding='utf-8-sig'))
    if manifest.get('verified') is not True:
        raise ValueError('Select a verified backup manifest')
    result = []
    for row in rows:
        name = row['filename']
        matches = [item for item in manifest['entries'] if item['filename'] == name]
        item = matches[0] if len(matches) == 1 else {}
        backup = path.parent / name
        actual = sha256(backup) if backup.is_file() and not backup.is_symlink() else ''
        ok = (item.get('registry_name') == row['registry_name'] and
              item.get('backup_filename') == name and item.get('sha256') == actual == row['sha256'])
        result.append([name, row['registry_name'], item.get('registry_name','未唯一匹配'),
                       row['sha256'], actual or '无备份', '一致' if ok else '停止并复查'])
    return result


def sheet(records):
    rows = ''.join('<tr>'+''.join('<td>'+escape(str(x))+'</td>' for x in record)+'</tr>' for record in records)
    return ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>字体备份复核</title>'
            '<style>@page{size:landscape}body{font:15px system-ui;color:#173747}table{border-collapse:collapse;width:100%;table-layout:fixed}'
            'td,th{border:1px solid #888;overflow-wrap:anywhere;padding:8px}tr{break-inside:avoid}</style>'
            '<h1>字体备份复核单</h1><p>仅核对清单、文件和备份，不读取实时注册表。仍需人工核实依赖。</p>'
            '<table><thead><tr><th>文件</th><th>计划登记名</th><th>备份登记名</th><th>源 SHA-256</th>'
            '<th>备份 SHA-256</th><th>核对</th></tr></thead><tbody>'+rows+'</tbody></table>'
            '<p>复核人 __________　日期 __________</p></html>')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--list-file', required=True)
    parser.add_argument('--fonts-dir', help='Override only for isolated fixtures; apply script always uses Windows Fonts.')
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--print-sheet', type=Path)
    args = parser.parse_args()
    if args.print_sheet and not args.manifest:
        parser.error('--print-sheet requires --manifest')
    comparison = []
    try:
        rows = read_plan(args.list_file, args.fonts_dir or default_fonts_dir())
        if args.manifest:
            comparison = review(rows, args.manifest)
        if args.print_sheet:
            with args.print_sheet.open('x', encoding='utf-8') as out:
                out.write(sheet(comparison))
    except (ValueError, OSError, TypeError, KeyError, AttributeError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps({'mode': 'preview-only', 'count': len(rows), 'entries': rows, 'comparison': comparison,
        'notice': 'Manual dependency review is still required; this does not authorize deletion.'},
        ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
