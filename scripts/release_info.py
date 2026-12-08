"""Validate release metadata and extract notes before publishing."""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TAG_PATTERN = re.compile(r'v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-(alpha|beta|rc)\.(0|[1-9]\d*))?')


def release_info(tag, manifest_version, changelog):
    match = TAG_PATTERN.fullmatch(tag)
    if not match:
        raise ValueError(f'Unsupported tag: {tag}')
    if manifest_version != tag[1:]:
        raise ValueError(f'Manifest version {manifest_version} does not match {tag}')
    prerelease = match.group(4) is not None
    sections = re.split(r'^##\s+', changelog, flags=re.MULTILINE)[1:]
    for candidate in (tag, 'v' + '.'.join(match.groups()[:3])) if prerelease else (tag,):
        for section in sections:
            heading, _, body = section.partition('\n')
            heading = heading.strip()
            if re.match(r'^' + re.escape(candidate) + r'(?=$|\s|:)', heading) and body.strip():
                return {'prerelease': prerelease, 'title': f'EZVIZ Monitor {tag}', 'notes': body.strip() + '\n'}
    raise ValueError(f'No non-empty changelog section for {tag}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('tag')
    parser.add_argument('--notes', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads((ROOT / 'custom_components/ezviz_monitor/manifest.json').read_text(encoding='utf-8'))
    info = release_info(args.tag, manifest['version'], (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8'))
    args.notes.write_text(info['notes'], encoding='utf-8')
    with args.output.open('a', encoding='utf-8') as file:
        file.write(f"prerelease={str(info['prerelease']).lower()}\ntitle={info['title']}\n")


if __name__ == '__main__':
    main()
