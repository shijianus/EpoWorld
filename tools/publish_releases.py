"""Plan, synchronize, or check existing GitHub Releases without changing original ZIPs/tags."""

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import release

ROOT = release.ROOT
LINK = re.compile(r'(!?)\[([^\]\n]*)\]\(([^)\s]+)\)')


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, check=True, capture_output=True,
                          text=True, encoding='utf-8').stdout.strip()


def rendered_links(markdown, page, repository, commit, bundle_images=None):
    def convert(match):
        prefix, label, href = match.groups()
        if re.match(r'^[a-z][a-z0-9+.-]*:', href, re.I) or href.startswith('#'):
            return match.group(0)
        relative, sep, anchor = href.partition('#')
        target = (page.parent / relative).resolve()
        path = target.relative_to(ROOT).as_posix()
        if bundle_images is not None and path in bundle_images:
            url = bundle_images[path]
        else:
            host = 'raw.githubusercontent.com' if prefix else 'github.com'
            route = f'{repository}/{commit}' if prefix else f'{repository}/blob/{commit}'
            if not prefix and target.is_dir():
                route = f'{repository}/tree/{commit}'
            url = f'https://{host}/{route}/{quote(path)}'
        return f'{prefix}[{label}]({url}{sep}{anchor})'
    return LINK.sub(convert, markdown)


def deterministic_zip(target, files):
    target.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(target, 'w', compression=ZIP_DEFLATED, compresslevel=9) as package:
        for name, content in sorted(files.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            package.writestr(info, content, compress_type=ZIP_DEFLATED, compresslevel=9)


def build_plan(data, output, commit):
    media = json.loads((ROOT / 'docs/assets/media.json').read_bytes())
    rows = []
    for entry in data['releases']:
        version = entry['version']
        page = ROOT / entry['notes']
        notes = page.read_text(encoding='utf-8')
        images = {row['path']: 'previews/' + Path(row['path']).name
                  for row in media['files'] if row['release'] == version}
        files = {local: (ROOT / path).read_bytes() for path, local in images.items()}
        files.update({
            'README.md': rendered_links(notes, page, data['repository'], commit, images).encode('utf-8'),
            'specification.json': (ROOT / entry['specification']).read_bytes(),
            'source_snapshot.json': (ROOT / entry['source_snapshot']).read_bytes(),
            'media.json': (json.dumps({'files': [row for row in media['files'] if row['release'] == version]},
                                    ensure_ascii=False, indent=2) + '\n').encode('utf-8'),
            'TECHNICAL_SPECIFICATION.md': rendered_links(
                (ROOT / 'docs/TECHNICAL_SPECIFICATION.md').read_text(encoding='utf-8'),
                ROOT / 'docs/TECHNICAL_SPECIFICATION.md', data['repository'], commit).encode('utf-8'),
            entry['filename'] + '.sha256': f"{entry['sha256']}  {entry['filename']}\n".encode('ascii'),
            'BUILD_INFO.json': (json.dumps({'version': version, 'source_commit': commit,
                                           'original_archive_sha256': entry['sha256']}, indent=2) + '\n').encode('utf-8'),
        })
        files['DOCUMENT_MANIFEST.json'] = (json.dumps({'files': [
            {'path': name, 'size_bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest()}
            for name, content in sorted(files.items())]}, indent=2) + '\n').encode('utf-8')
        bundle = output / f'SkyTree_{version}_Release_Docs.zip'
        deterministic_zip(bundle, files)
        checksum = bundle.with_name(bundle.name + '.sha256')
        checksum.write_bytes(f'{release.file_sha256(bundle)}  {bundle.name}\n'.encode('ascii'))
        body = rendered_links(notes, page, data['repository'], commit)
        body += f'\n\n文档与实图补充基于提交 [`{commit[:12]}`](https://github.com/{data["repository"]}/commit/{commit})；原始工程附件与标签保持其已发布身份。\n'
        body_path = output / f'{version}.md'
        body_path.write_text(body, encoding='utf-8')
        rows.append({'version': version, 'tag': entry['tag'], 'name': f'天空树 {version} · {entry["title"]}',
                     'prerelease': entry['kind'] == 'recovery',
                     'body_file': body_path.name, 'original_archive': entry['filename'],
                     'original_sha256': entry['sha256'], 'original_size': entry['size_bytes'],
                     'assets': [{'filename': p.name, 'size_bytes': p.stat().st_size, 'sha256': release.file_sha256(p)}
                                for p in [bundle, checksum]]})
    history = '# 天空树历史版本归档\n\n原始 ZIP 保留发布字节。各版本页已补充实际规格、源码快照、使用方法、多角度实图与文档附件。\n\n'
    history += '| 版本 | 工程类型 | 包内文件数 | 技术说明 |\n| --- | --- | ---: | --- |\n'
    for entry in data['releases']:
        history += f'| [{entry["version"]}](https://github.com/{data["repository"]}/releases/tag/{entry["tag"]}) | {entry["kind"]} | {entry["file_count"]} | [规格与实图](https://github.com/{data["repository"]}/blob/{commit}/{entry["notes"]}) |\n'
    history += '\nV2 为检查点恢复版，原 V2 整包尚缺；V7 保持最新版本入口。本合辑的 V1、V3–V6 原始 ZIP 继续提供集中下载。\n'
    (output / 'history.md').write_text(history, encoding='utf-8')
    plan = {'repository': data['repository'], 'source_commit': commit,
            'latest_tag': next(e['tag'] for e in data['releases'] if e['version'] == data['latest']),
            'releases': rows}
    (output / 'plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return plan


class GitHub:
    def __init__(self, repository):
        self.base = 'https://api.github.com/repos/' + repository
        token = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
        if token:
            authorization = 'Bearer ' + token
        else:
            result = subprocess.run(['git', 'credential', 'fill'],
                                    input='protocol=https\nhost=github.com\n\n',
                                    text=True, capture_output=True, check=True, cwd=ROOT)
            credential = dict(line.split('=', 1) for line in result.stdout.splitlines() if '=' in line)
            authorization = 'Basic ' + base64.b64encode(
                (credential['username'] + ':' + credential['password']).encode()).decode()
        self.headers = {'User-Agent': 'EpoWorld-release-maintenance', 'Authorization': authorization,
                        'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28'}

    def request(self, path, method='GET', payload=None, content_type=None, raw=False):
        url = path if path.startswith('https://') else self.base + path
        headers = dict(self.headers)
        if urlsplit(url).hostname not in {'api.github.com', 'uploads.github.com'}:
            headers.pop('Authorization')
        if content_type:
            headers['Content-Type'] = content_type
        if isinstance(payload, dict):
            payload = json.dumps(payload, ensure_ascii=False).encode('utf-8')
            headers['Content-Type'] = 'application/json'
        with urlopen(Request(url, data=payload, headers=headers, method=method), timeout=60) as response:
            content = response.read()
        return content if raw else json.loads(content) if content else None


def check_original(entry, remote):
    assets = {asset['name']: asset for asset in remote['assets']}
    original = assets.get(entry['original_archive'])
    release.require(original is not None, f'Missing original archive: {entry["tag"]}')
    release.require(original['size'] == entry['original_size'] and
                    original.get('digest') == 'sha256:' + entry['original_sha256'],
                    f'Remote archive identity mismatch: {entry["tag"]}')
    return assets


def check_release_notes(entry, remote, body):
    release.require(remote['name'] == entry['name'] and remote['body'] == body,
                    f'Release notes mismatch: {entry["tag"]}')
    release.require(not remote['draft'] and remote['prerelease'] == entry['prerelease'],
                    f'Release publication state mismatch: {entry["tag"]}')


def synchronize(api, plan, output, publish):
    results = []
    for entry in plan['releases']:
        remote = api.request('/releases/tags/' + quote(entry['tag']))
        assets = check_original(entry, remote)
        original_checksum = assets.get(entry['original_archive'] + '.sha256')
        release.require(original_checksum is not None, f'Missing original checksum: {entry["tag"]}')
        checksum_content = api.request(original_checksum['browser_download_url'], raw=True).decode('utf-8-sig')
        release.require(checksum_content.split() == [entry['original_sha256'], entry['original_archive']],
                        f'Invalid published checksum: {entry["tag"]}')
        for expected in entry['assets']:
            old = assets.get(expected['filename'])
            matches = old and old.get('digest') == 'sha256:' + expected['sha256'] and old['size'] == expected['size_bytes']
            if publish and not matches:
                if old:
                    api.request('/releases/assets/' + str(old['id']), method='DELETE')
                content = (output / expected['filename']).read_bytes()
                upload = remote['upload_url'].split('{', 1)[0] + '?name=' + quote(expected['filename'])
                new = api.request(upload, method='POST', payload=content, content_type='application/octet-stream')
                release.require(new.get('digest') == 'sha256:' + expected['sha256'],
                                f'Uploaded document digest mismatch: {expected["filename"]}')
            else:
                release.require(matches, f'Remote documentation missing or outdated: {expected["filename"]}')
            if not publish:
                downloaded = api.request(old['browser_download_url'], raw=True)
                release.require(hashlib.sha256(downloaded).hexdigest() == expected['sha256'],
                                f'Downloaded document mismatch: {expected["filename"]}')
        body = (output / entry['body_file']).read_text(encoding='utf-8')
        payload = {'name': entry['name'], 'body': body,
                   'prerelease': entry['prerelease'],
                   'make_latest': 'true' if entry['tag'] == plan['latest_tag'] else 'false'}
        if publish:
            api.request('/releases/' + str(remote['id']), method='PATCH', payload=payload)
        else:
            check_release_notes(entry, remote, body)
        results.append({'tag': entry['tag'], 'original_sha256': entry['original_sha256'],
                        'documentation': entry['assets'], 'status': 'published' if publish else 'verified'})
        print(f'{entry["version"]}: original ZIP, checksum, release notes and document assets OK', flush=True)
    history = api.request('/releases/tags/skytree-history')
    history_body = (output / 'history.md').read_text(encoding='utf-8')
    if publish:
        api.request('/releases/' + str(history['id']), method='PATCH',
                    payload={'body': history_body, 'make_latest': 'false'})
    else:
        release.require(history['body'] == history_body, 'Historical collection notes mismatch')
    latest = api.request('/releases/latest')
    release.require(latest['tag_name'] == plan['latest_tag'], 'Latest release changed unexpectedly')
    report = {'repository': plan['repository'], 'source_commit': plan['source_commit'],
              'latest_tag': latest['tag_name'], 'mode': 'publish' if publish else 'check-remote', 'releases': results}
    (output / ('published.json' if publish else 'verified.json')).write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['plan', 'publish', 'check-remote'])
    args = parser.parse_args()
    data, entries = release.read_catalog()
    release.check_repository(data, entries)
    commit = git('rev-parse', 'HEAD')
    output = ROOT / '.local/publishing' / commit
    if args.mode != 'plan':
        release.require(not git('status', '--porcelain'), 'Commit local changes before synchronizing Releases.')
    plan = build_plan(data, output, commit)
    print(f'Prepared seven release notes and document bundles in {output}', flush=True)
    if args.mode != 'plan':
        synchronize(GitHub(data['repository']), plan, output, args.mode == 'publish')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as error:
        print(f'Release maintenance failed: {error}', file=sys.stderr)
        sys.exit(1)
