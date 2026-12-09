"""Rebuild source snapshots after the second engineering baseline pass."""
import argparse
import hashlib
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUDIT = Path(__file__).resolve().parent
IGNORED_DIRS = {'.git', '__pycache__', 'dist', 'node_modules'}
TEXT_SUFFIXES = {'.md', '.html', '.json', '.py', '.sh', '.cpp', '.hpp', '.h', '.mm',
                 '.metal', '.ts', '.tsx', '.css', '.txt'}
TEXT_NAMES = {'.gitignore', 'Dockerfile', 'Makefile'}


def inventory(project):
    paths, excluded = [], []
    for path in (ROOT / project).rglob('*'):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT / project).as_posix()
        if any(part in IGNORED_DIRS or part.endswith('.dSYM') for part in path.relative_to(ROOT / project).parts):
            continue
        if path.suffix in TEXT_SUFFIXES or path.name in TEXT_NAMES:
            paths.append(path)
        else:
            excluded.append(rel)
    return sorted(paths, key=lambda p: p.relative_to(ROOT / project).as_posix()), sorted(excluded)


def snapshot(project):
    paths, excluded = inventory(project)
    digest = hashlib.sha256()
    files = []
    for path in paths:
        rel = path.relative_to(ROOT / project).as_posix()
        body = path.read_bytes()
        digest.update(rel.encode() + b'\0' + body + b'\0')
        files.append({'path': rel, 'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()})
    return {'project': project, 'frozenAt': datetime.now(timezone(timedelta(hours=8))).isoformat(),
            'algorithm': 'SHA256 concatenated sorted UTF-8 relative POSIX path + NUL + bytes + NUL',
            'snapshotSha256': digest.hexdigest(),
            'excludedDirectories': ['.git', '__pycache__', 'dist', 'node_modules', '*.dSYM'],
            'excludedNontextFiles': excluded, 'files': files,
            'baselineScope': 'native core and frontend; prompt/research/audit evidence external; no current prompt file'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    for number in range(7, 11):
        project = 'adc-%03d' % number
        result = snapshot(project)
        if args.write:
            dest = AUDIT / project / 'final-manifest.json'
            dest.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
        print(project, result['snapshotSha256'], len(result['files']),
              'excluded:', ', '.join(result['excludedNontextFiles']))
