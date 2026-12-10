"""Refresh only explicitly reviewed existing manifest entries; never run automatically in CI."""
import argparse
import hashlib
from pathlib import Path, PurePosixPath
import re
import sys


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(name):
    p = PurePosixPath(name)
    if (not name or not p.parts or p.is_absolute() or '..' in p.parts or '\\' in name
            or not name.isascii() or p.as_posix() in ('.', 'manifest.sha256')
            or any(part.startswith('.') and part not in ('.github', '.gitignore', '.gitattributes') for part in p.parts)):
        raise ValueError(f'Unsafe manifest path: {name}')
    return p.as_posix()


def refresh(root, reviewed):
    root = Path(root).resolve()
    manifest = root / 'manifest.sha256'
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError('Manifest is missing or symlinked')
    requested = [canonical(name) for name in reviewed]
    if not requested or len(set(requested)) != len(requested):
        raise ValueError('Supply unique explicitly reviewed paths')
    approved = set(requested)
    seen, changed, output = set(), [], []
    for line in manifest.read_text(encoding='utf-8').splitlines():
        expected, name = line.split('  ', 1)
        if not re.fullmatch(r'[0-9a-f]{64}', expected):
            raise ValueError('Invalid manifest digest')
        key = canonical(name)
        if key in seen:
            raise ValueError(f'Duplicate manifest path: {key}')
        seen.add(key)
        file = root / key
        if not file.is_file() or file.is_symlink() or any(p.is_symlink() for p in file.parents if p != root and root in p.parents):
            raise ValueError(f'Missing or symlinked source: {key}')
        actual = digest(file)
        if actual != expected:
            if key not in approved:
                raise ValueError(f'Unreviewed source mismatch: {key}')
            changed.append(key)
        output.append(f'{actual if key in approved else expected}  {name}')
    if not approved <= seen:
        raise ValueError(f'Unlisted reviewed paths: {sorted(approved - seen)}')
    if changed:
        # Preserve manifest entry order and original name spellings; no new entries.
        manifest.write_bytes(('\n'.join(output) + '\n').encode('utf-8'))
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reviewed_paths', nargs='+', help='Existing repo-relative paths explicitly reviewed by the maintainer')
    args = parser.parse_args()
    try:
        changed = refresh(Path(__file__).resolve().parents[1], args.reviewed_paths)
    except (OSError, ValueError) as exc:
        print(f'MANIFEST REFRESH BLOCKED: {exc}', file=sys.stderr)
        return 1
    print('Refreshed: ' + (', '.join(changed) if changed else 'no changes'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
