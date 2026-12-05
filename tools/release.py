"""List, verify, and restore the published SkyTree archives with Python 3.11+."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import shutil
import stat
import sys
from tempfile import TemporaryDirectory
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile

if sys.version_info >= (3, 13):
    from ntpath import isreserved as reserved_windows_name
else:
    def reserved_windows_name(name):
        return PureWindowsPath(name).is_reserved()


ROOT = Path(__file__).resolve().parents[1]
DOWNLOADS = ROOT / '.local' / 'skytree' / 'downloads'
CATALOG = ROOT / 'SkyTree' / 'releases' / 'catalog.json'
HASH_FILES = {'file_manifest.json', 'SHA256SUMS.txt'}
SOURCE_SUFFIXES = {'.py', '.json', '.md', '.txt', '.js', '.css', '.html', '.csv'}
SOURCE_EXCLUSIONS = {'SkyTree_Local_Viewer.html', 'site_source/demo.html'}
SHA256 = re.compile(r'[0-9a-f]{64}')
CHUNK_SIZE = 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_catalog():
    data = json.loads(CATALOG.read_bytes())
    entries = {entry['version']: entry for entry in data['releases']}
    require(len(entries) == len(data['releases']), 'Duplicate release version')
    require(data['latest'] in entries, 'Latest release version is missing')
    return data, entries


def download_url(data, entry):
    return f"https://github.com/{data['repository']}/releases/download/{entry['tag']}/{entry['filename']}"


def file_sha256(file):
    with file.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def archive_sha256(archive, entry):
    require(archive.stat().st_size == entry['size_bytes'], f'Unexpected archive size: {archive}')
    require(file_sha256(archive) == entry['sha256'], f'Archive SHA-256 mismatch: {archive}')


def archive_path(entry, requested):
    if requested is not None:
        return requested.resolve(strict=True)
    candidates = [ROOT / path for path in entry['local_paths']]
    candidates.append(DOWNLOADS / entry['filename'])
    return next((path for path in candidates if path.is_file()), None)


def fetch_archive(data, entry):
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    target = DOWNLOADS / entry['filename']
    print(f'Downloading {download_url(data, entry)}', flush=True)
    with TemporaryDirectory(prefix='skytree-download-', dir=DOWNLOADS) as temp:
        partial = Path(temp) / target.name
        request = Request(download_url(data, entry), headers={'User-Agent': 'EpoWorld-release-tool'})
        for attempt in range(3):
            try:
                with urlopen(request, timeout=90) as response, partial.open('wb') as output:
                    shutil.copyfileobj(response, output, CHUNK_SIZE)
                break
            except OSError as error:
                if attempt == 2 or isinstance(error, HTTPError) and error.code in (403, 404):
                    raise
                time.sleep(2 ** attempt)
        archive_sha256(partial, entry)
        if target.exists():
            archive_sha256(target, entry)
        else:
            partial.rename(target)
    return target


def checked_members(package):
    paths = set()
    members = {}
    for info in package.infolist():
        require(info.orig_filename == info.filename, f'Noncanonical archive path: {info.orig_filename}')
        name = info.filename.rstrip('/')
        parts = name.split('/')
        require(all(part and part not in {'.', '..'} and not part.endswith(('.', ' '))
                    and '\\' not in part and ':' not in part and not reserved_windows_name(part)
                    for part in parts), f'Unsafe archive path: {info.filename}')
        require(not stat.S_ISLNK(info.external_attr >> 16), f'Unexpected symlink: {name}')
        require(name.casefold() not in paths, f'Duplicate archive path: {name}')
        paths.add(name.casefold())
        if not info.is_dir():
            members[name] = info
    return members


def archive_manifest(package, members, entry):
    manifest = json.loads(package.read('file_manifest.json'))
    exclusions = set(manifest.get('self_hash_exclusion', manifest.get('manifest_hash_exclusions', [])))
    require(exclusions == HASH_FILES, 'Archive has unexpected checksum exclusions')
    expected = {record['path']: record for record in manifest['files']}
    require(len(members) == entry['file_count'], 'Unexpected number of archive files')
    require(len(expected) == len(manifest['files']) and set(members) == set(expected) | HASH_FILES,
            'Package manifest and ZIP contents differ')
    recorded_hashes = {}
    for line in package.read('SHA256SUMS.txt').decode('utf-8-sig').splitlines():
        if line.strip() and not line.lstrip().startswith('#'):
            digest, path = line.split(maxsplit=1)
            recorded_hashes[path.lstrip('*')] = digest
    require(recorded_hashes == {name: record['sha256'] for name, record in expected.items()},
            'SHA256SUMS.txt and file_manifest.json disagree')
    return expected


def verify_package(archive, entry, destination=None):
    archive_sha256(archive, entry)
    with ZipFile(archive) as package:
        members = checked_members(package)
        expected = archive_manifest(package, members, entry)
        for name, member in members.items():
            record = expected.get(name)
            if record:
                require(member.file_size == record['size_bytes'], f'Unexpected member size: {name}')
            with package.open(member) as source:
                if destination is None:
                    digest = hashlib.file_digest(source, 'sha256').hexdigest()
                else:
                    target = destination.joinpath(*PurePosixPath(name).parts)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    hasher = hashlib.sha256()
                    with target.open('xb') as output:
                        while chunk := source.read(CHUNK_SIZE):
                            hasher.update(chunk)
                            output.write(chunk)
                    digest = hasher.hexdigest()
            if record:
                require(digest == record['sha256'], f'SHA-256 mismatch: {name}')
    print(f"{entry['version']}: {len(members)} files, {len(expected)} member checksums, archive SHA-256 OK")


def restore(archive, entry, destination):
    require(not destination.exists(), f'Destination already exists: {destination}')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='skytree-restore-', dir=destination.parent) as temp:
        staged = Path(temp) / 'project'
        staged.mkdir()
        verify_package(archive, entry, staged)
        require(not destination.exists(), f'Destination already exists: {destination}')
        staged.rename(destination)
    print(f'Restored {destination}')


def export_sources(archive, entry):
    """Preserve reviewable archive text verbatim, separate from restored binaries."""
    verify_package(archive, entry)
    base = CATALOG.parent / entry['version']
    records = []
    with ZipFile(archive) as package:
        for name, info in sorted(checked_members(package).items()):
            if (PurePosixPath(name).suffix not in SOURCE_SUFFIXES
                    or name in SOURCE_EXCLUSIONS or info.file_size > 2 * CHUNK_SIZE):
                continue
            content = package.read(info)
            content.decode('utf-8-sig')
            target = base / 'project' / name
            if target.exists():
                require(target.read_bytes() == content, f'Source differs from archive: {target}')
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
            records.append({'path': name, 'size_bytes': len(content),
                            'sha256': hashlib.sha256(content).hexdigest()})
    snapshot = {
        'schema_version': 1, 'version': entry['version'],
        'archive': entry['filename'], 'archive_sha256': entry['sha256'],
        'policy': 'Verbatim UTF-8 text up to 2 MiB; exclude embedded binary viewers.',
        'files': records,
    }
    (base / 'source_snapshot.json').write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    (base / (entry['filename'] + '.sha256')).write_text(
        f"{entry['sha256']}  {entry['filename']}\n", encoding='utf-8', newline='\n')
    print(f"{entry['version']}: preserved {len(records)} source and documentation files")


def check_repository(data, entries):
    archives = {entry['filename']: entry for entry in entries.values()}
    history = json.loads((CATALOG.parent / 'history.json').read_bytes())
    for original in history['archives']:
        entry = archives[original['asset']]
        require((entry['sha256'], entry['size_bytes'], entry['file_count']) ==
                (original['sha256'], original['size_bytes'], original['files']),
                f"Release catalog differs from historical inventory: {original['asset']}")
    tags = set()
    for version, entry in entries.items():
        require(version == entry['version'] and SHA256.fullmatch(entry['sha256']), f'Invalid release: {version}')
        require(entry['size_bytes'] > 0 and entry['file_count'] > 0, f'Invalid archive: {version}')
        require(entry['tag'] not in tags and entry['filename'].endswith('.zip'), f'Invalid tag or filename: {version}')
        tags.add(entry['tag'])
        for key in ('notes', 'preview'):
            require((ROOT / entry[key]).is_file(), f'Missing {key} for {version}')
        notes = (ROOT / entry['notes']).read_text(encoding='utf-8')
        require(download_url(data, entry) in notes, f'Missing download URL for {version}')
        require(entry['sha256'] in notes, f'Missing SHA-256 in {version} release notes')
        snapshot_path = ROOT / entry['source_snapshot']
        snapshot = json.loads(snapshot_path.read_bytes())
        require((snapshot['version'], snapshot['archive'], snapshot['archive_sha256']) ==
                (version, entry['filename'], entry['sha256']), f'Invalid source identity: {version}')
        require(snapshot['files'], f'Empty source snapshot: {version}')
        names = set()
        for record in snapshot['files']:
            name = record['path']
            parts = name.split('/')
            require(all(part and part not in {'.', '..'} and ':' not in part and '\\' not in part
                        for part in parts), f'Unsafe source snapshot path: {name}')
            require(name not in names, f'Duplicate source record: {version}/{name}')
            names.add(name)
            source = snapshot_path.parent / 'project' / name
            require(source.is_file() and source.stat().st_size == record['size_bytes'] and
                    file_sha256(source) == record['sha256'], f'Archive source mismatch: {version}/{name}')
        checksum = snapshot_path.parent / (entry['filename'] + '.sha256')
        require(checksum.read_text(encoding='utf-8').split() == [entry['sha256'], entry['filename']],
                f'Invalid archive checksum file: {version}')
        specification = json.loads((ROOT / entry['specification']).read_bytes())
        require((specification['version'], specification['kind']) == (version, entry['kind']),
                f'Invalid specification identity: {version}')
        require(specification['archive'] == {key: entry[key] for key in
                ('filename', 'size_bytes', 'sha256', 'file_count')}, f'Archive specification mismatch: {version}')
        require(specification['limitations'] and specification['evidence'], f'Missing evidence: {version}')
        for evidence in specification['evidence']:
            source = ROOT / evidence['path']
            require(source.is_file() and file_sha256(source) == evidence['sha256'],
                    f'Specification evidence mismatch: {evidence["path"]}')
        require(any(image['path'] == preview['source']['file'] for image in specification['images']
                    for preview in json.loads((ROOT / 'docs/assets/media.json').read_bytes())['files']
                    if preview['path'] == entry['preview']), f'Missing primary image specification: {version}')
    media = json.loads((ROOT / 'docs/assets/media.json').read_bytes())
    for entry in media['files']:
        path = ROOT / entry['path']
        require(path.is_file(), f'Missing preview: {path}')
        require(file_sha256(path) == entry['sha256'], f'Preview SHA-256 mismatch: {path}')
        release = entries[entry['release']]
        manifest = json.loads((ROOT / release['source_snapshot']).parent.joinpath('project/file_manifest.json').read_bytes())
        original = next((row for row in manifest['files'] if row['path'] == entry['source']['file']), None)
        require(original and original['sha256'] == entry['source']['sha256'] and
                entry['source']['archive'] == release['filename'], f'Preview source mismatch: {path}')
    known_media = {entry['path'] for entry in media['files']}
    require(all(entry['preview'] in known_media for entry in entries.values()), 'Missing preview provenance')
    markdown = [*ROOT.glob('*.md'), *(ROOT / 'docs').rglob('*.md')]
    for page in markdown:
        content = page.read_text(encoding='utf-8')
        for href in re.findall(r'(?<!!)\[[^\]\n]+\]\(([^)\s]+)\)|!\[[^\]\n]*\]\(([^)\s]+)\)', content):
            relative = next(value for value in href if value).split('#', 1)[0]
            if relative and not re.match(r'^[a-z][a-z0-9+.-]*://', relative, re.I):
                require((page.parent / relative).exists(), f'Broken local link in {page.relative_to(ROOT)}: {relative}')
    print(f"Checked {len(entries)} releases, {len(known_media)} preview files and {len(markdown)} Markdown pages.")


def main():
    data, entries = read_catalog()
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('list', help='List available versioned release assets')
    commands.add_parser('check', help='Check the Git repository catalog, previews and Markdown links')
    for name in ('verify', 'restore', 'sources'):
        command = commands.add_parser(name)
        command.add_argument('version', nargs='?', default=data['latest'], type=str.upper, choices=entries)
        command.add_argument('--archive', type=Path, help='Use an existing archive')
        if name == 'restore':
            command.add_argument('--output', type=Path, help='Restore into a new directory')
    args = parser.parse_args()
    if args.command == 'list':
        for version, entry in entries.items():
            print(f"{version:3}  {entry['size_bytes']:>11,} bytes  {entry['kind']:8}  {download_url(data, entry)}")
        return
    if args.command == 'check':
        check_repository(data, entries)
        return
    entry = entries[args.version]
    archive = archive_path(entry, args.archive)
    if args.command in ('verify', 'sources'):
        require(archive is not None, 'Local ZIP not found. Pass --archive or run restore first.')
        if args.command == 'sources':
            export_sources(archive, entry)
        else:
            verify_package(archive, entry)
    else:
        destination = (args.output or ROOT / '.local' / 'skytree' / args.version / 'project').resolve()
        require(not destination.exists(), f'Destination already exists: {destination}')
        restore(archive if archive is not None else fetch_archive(data, entry), entry, destination)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, BadZipFile, KeyError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
