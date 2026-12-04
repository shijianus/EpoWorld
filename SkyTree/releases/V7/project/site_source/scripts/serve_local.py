"""Serve the complete unpacked website locally using Python's standard library.

From package/site_source:
    python scripts/serve_local.py --package .. --port 8765
Open http://127.0.0.1:8765/. No dependency installation or internet is needed.
The site metadata is derived in memory; model files are served unchanged.
"""
from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
import zipfile
from release_metadata import build_data, digest, normalize_version, package_path

SITE = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, default=SITE.parent)
    parser.add_argument('--version', default='V7')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--current-zip', type=Path, help='Optional original outer ZIP, kept outside its own unpacked package.')
    args = parser.parse_args()
    package = args.package.resolve()
    current_archive = args.current_zip.resolve() if args.current_zip else None
    archive_metadata = None
    if current_archive:
        with zipfile.ZipFile(current_archive) as archive:
            archive_metadata = {'release_version':normalize_version(args.version),
                                'size_bytes':current_archive.stat().st_size,
                                'sha256':digest(current_archive),
                                'files_in_zip':sum(not item.is_dir() for item in archive.infolist())}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.respond(False)

        def do_HEAD(self):
            self.respond(True)

        def send_json(self, value, head):
            payload = json.dumps(value, ensure_ascii=False).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            if not head:
                self.wfile.write(payload)

        def respond(self, head):
            route = unquote(urlsplit(self.path).path)
            if '\\' in route or any(part in ('.','..') for part in route.split('/')):
                self.send_error(400, 'Invalid path')
                return
            data = build_data(package, SITE, args.version, zip_metadata=archive_metadata, mode='local')
            if route == '/data.json':
                self.send_json(data, head)
                return
            if route == '/releases/catalog.json':
                self.send_json(data['release_catalog'], head)
                return
            for release in data['release_catalog']['releases']:
                if route == '/releases/'+release['version'].lower()+'/release.json':
                    self.send_json(release, head)
                    return
            static = {'/':SITE/'index.html','/index.html':SITE/'index.html',
                      '/viewer.html':SITE/'viewer.html','/demo.html':SITE/'demo.html',
                      '/README_RECONSTRUCTION.md':SITE/'README_RECONSTRUCTION.md'}
            target = static.get(route)
            if current_archive and route in (data['files']['zip']['url'],data['files']['zip']['latest_url']):
                target = current_archive
            if current_archive and route in (data['files']['zip_sha256']['url'],data['files']['zip_sha256']['latest_url']):
                payload = (archive_metadata['sha256']+'  SkyTree_Blender_Complete.zip\n').encode('ascii')
                self.send_response(200)
                self.send_header('Content-Type','text/plain; charset=utf-8')
                self.send_header('Content-Length',str(len(payload)))
                self.send_header('Cache-Control','no-store')
                self.end_headers()
                if not head:
                    self.wfile.write(payload)
                return
            if target is None:
                for release in data['release_catalog']['releases']:
                    artifact = release.get('artifact',{})
                    if route==artifact.get('url') and artifact.get('package_path') and artifact.get('available'):
                        target = package_path(package,artifact['package_path'])
                        break
            if target is None:
                for row in data['files'].values():
                    if route in (row.get('url'),row.get('latest_url')) and row.get('package_path') and row.get('available'):
                        target = package_path(package, row['package_path'])
                        break
            if target is None:
                for row in data.get('runtime_assets', []):
                    if route in (row.get('url'),row.get('latest_url')):
                        target = package_path(package,row['package_path'])
                        break
            if target is None:
                for row in data['geometry_views']+data['videos']:
                    if route in (row['path'],row['latest_url']):
                        target = package_path(package, row['package_path'])
                        break
                    if route==row.get('thumbnail_url') and row.get('thumbnail_package_path'):
                        target = package_path(package,row['thumbnail_package_path'])
                        break
            if target is None:
                for release in data['release_catalog']['releases']:
                    for issue in release.get('issues', []):
                        for evidence in issue.get('evidence', []):
                            if route == evidence.get('path') and evidence.get('package_path'):
                                target = package_path(package, evidence['package_path'])
            if target is None or not target.is_file():
                self.send_error(404, 'This file is not part of the unpacked current release.')
                return
            length = target.stat().st_size
            start, end, status = 0, max(0,length-1), 200
            requested = self.headers.get('Range')
            if requested:
                match = re.fullmatch(r'bytes=(\d*)-(\d*)', requested)
                if not match or not any(match.groups()):
                    self.send_error(416, 'Unsupported range')
                    return
                if match[1]:
                    start = int(match[1])
                    end = min(int(match[2]),length-1) if match[2] else length-1
                else:
                    start = max(0,length-int(match[2]))
                    end = length-1
                if start >= length or end < start:
                    self.send_response(416)
                    self.send_header('Content-Range',f'bytes */{length}')
                    self.end_headers()
                    return
                status = 206
            amount = end-start+1 if length else 0
            content_type = {'glb':'model/gltf-binary','blend':'application/octet-stream','md':'text/markdown; charset=utf-8',
                            'json':'application/json; charset=utf-8','html':'text/html; charset=utf-8'}.get(target.suffix[1:].lower())
            content_type = content_type or mimetypes.guess_type(target.name)[0] or 'application/octet-stream'
            self.send_response(status)
            self.send_header('Content-Type',content_type)
            self.send_header('Content-Length',str(amount))
            self.send_header('Accept-Ranges','bytes')
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            if status == 206:
                self.send_header('Content-Range',f'bytes {start}-{end}/{length}')
            if target.suffix in ('.blend','.zip') or (route.startswith(('/downloads/','/releases/')) and target.suffix == '.html'):
                self.send_header('Content-Disposition','attachment; filename="'+target.name+'"')
            self.end_headers()
            if not head:
                with target.open('rb') as stream:
                    stream.seek(start)
                    remaining = amount
                    try:
                        while remaining:
                            chunk = stream.read(min(1024*1024,remaining))
                            if not chunk:
                                break
                            self.wfile.write(chunk)
                            remaining -= len(chunk)
                    except (BrokenPipeError,ConnectionResetError):
                        pass

    server = ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    print(f'SkyTree local website: http://127.0.0.1:{args.port}/',flush=True)
    print('Stop with Ctrl-C. Master, GLB and website source remain unchanged.',flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
