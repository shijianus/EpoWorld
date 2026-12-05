import contextlib
import hashlib
import io
import json
from pathlib import Path
import stat
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import release
import publish_releases


class ArchiveTests(unittest.TestCase):
    def make_archive(self, directory, corrupt_member=False):
        content = b'original scene notes\n'
        expected = {'path': 'docs/notes.md', 'size_bytes': len(content),
                    'sha256': hashlib.sha256(content).hexdigest()}
        archive = Path(directory) / 'example.zip'
        with ZipFile(archive, 'w') as package:
            package.writestr('docs/notes.md', content.replace(b'original', b'modified') if corrupt_member else content)
            package.writestr('file_manifest.json', json.dumps({
                'self_hash_exclusion': sorted(release.HASH_FILES), 'files': [expected]}))
            package.writestr('SHA256SUMS.txt', expected['sha256'] + '  docs/notes.md\n')
        entry = {'version': 'V1', 'filename': archive.name, 'size_bytes': archive.stat().st_size,
                 'sha256': release.file_sha256(archive), 'file_count': 3}
        return archive, entry

    def test_restore_checks_members_and_preserves_existing_destination(self):
        with TemporaryDirectory() as directory, contextlib.redirect_stdout(io.StringIO()):
            archive, entry = self.make_archive(directory)
            destination = Path(directory) / 'restored'
            release.restore(archive, entry, destination)
            self.assertEqual((destination / 'docs/notes.md').read_bytes(), b'original scene notes\n')
            with self.assertRaisesRegex(ValueError, 'already exists'):
                release.restore(archive, entry, destination)
            self.assertEqual((destination / 'docs/notes.md').read_bytes(), b'original scene notes\n')

    def test_corrupt_member_rolls_back_restore(self):
        with TemporaryDirectory() as directory:
            archive, entry = self.make_archive(directory, corrupt_member=True)
            destination = Path(directory) / 'restored'
            with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
                release.restore(archive, entry, destination)
            self.assertFalse(destination.exists())
            self.assertEqual([p.name for p in Path(directory).iterdir()], ['example.zip'])

    def test_rejects_unsafe_paths_and_symlinks(self):
        for name in ['../escape.txt', '/absolute.txt', 'C:/escape.txt', 'CON.txt',
                     'dir/../escape.txt', 'dir\\escape.txt', 'dir/name.']:
            with self.subTest(name=name), TemporaryDirectory() as directory:
                archive = Path(directory) / 'unsafe.zip'
                with ZipFile(archive, 'w') as package:
                    package.writestr(name, b'unsafe')
                if '\\' in name:
                    archive.write_bytes(archive.read_bytes().replace(
                        name.replace('\\', '/').encode(), name.encode()))
                with ZipFile(archive) as package, self.assertRaises(ValueError):
                    release.checked_members(package)
        with TemporaryDirectory() as directory:
            archive = Path(directory) / 'symlink.zip'
            info = ZipInfo('link')
            info.create_system = 3
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            with ZipFile(archive, 'w') as package:
                package.writestr(info, '../escape')
            with ZipFile(archive) as package, self.assertRaisesRegex(ValueError, 'symlink'):
                release.checked_members(package)

    def test_rejects_case_collisions(self):
        with TemporaryDirectory() as directory:
            archive = Path(directory) / 'duplicate.zip'
            with ZipFile(archive, 'w') as package:
                package.writestr('Scene.txt', b'one')
                package.writestr('scene.txt', b'two')
            with ZipFile(archive) as package, self.assertRaisesRegex(ValueError, 'Duplicate'):
                release.checked_members(package)

    def test_source_export_is_verbatim_and_refuses_modified_snapshot(self):
        with TemporaryDirectory() as directory, contextlib.redirect_stdout(io.StringIO()):
            archive, entry = self.make_archive(directory)
            catalog = Path(directory) / 'releases/catalog.json'
            with patch.object(release, 'CATALOG', catalog):
                release.export_sources(archive, entry)
                source = catalog.parent / 'V1/project/docs/notes.md'
                self.assertEqual(source.read_bytes(), b'original scene notes\n')
                snapshot = json.loads((catalog.parent / 'V1/source_snapshot.json').read_bytes())
                self.assertEqual(snapshot['archive_sha256'], entry['sha256'])
                source.write_bytes(b'local edits')
                with self.assertRaisesRegex(ValueError, 'differs from archive'):
                    release.export_sources(archive, entry)
                self.assertEqual(source.read_bytes(), b'local edits')


class PublicationTests(unittest.TestCase):
    def test_links_pin_commit_and_bundle_images_stay_local(self):
        page = release.ROOT / 'docs/releases/v7.md'
        text = '![View](../../docs/assets/v7/overview.webp) [Source](../../SkyTree/releases/V7/project)'
        result = publish_releases.rendered_links(text, page, 'owner/repo', 'abc123',
                                                {'docs/assets/v7/overview.webp': 'previews/overview.webp'})
        self.assertIn('![View](previews/overview.webp)', result)
        self.assertIn('https://github.com/owner/repo/tree/abc123/SkyTree/releases/V7/project', result)

    def test_document_packages_are_reproducible_and_self_checked(self):
        data, _ = release.read_catalog()
        with TemporaryDirectory() as directory:
            first = Path(directory) / 'one'
            second = Path(directory) / 'two'
            first.mkdir()
            second.mkdir()
            one = publish_releases.build_plan(data, first, 'abc123')
            two = publish_releases.build_plan(data, second, 'abc123')
            self.assertEqual(one, two)
            self.assertEqual(len(one['releases']), 7)
            self.assertEqual(one['latest_tag'], 'skytree-v7')
            self.assertEqual([r['version'] for r in one['releases'] if r['prerelease']], ['V2'])
            for row in one['releases']:
                self.assertEqual(row['assets'], next(r['assets'] for r in two['releases'] if r['version'] == row['version']))
                bundle = first / row['assets'][0]['filename']
                with ZipFile(bundle) as package:
                    manifest = json.loads(package.read('DOCUMENT_MANIFEST.json'))
                    self.assertEqual(set(package.namelist()), {r['path'] for r in manifest['files']} | {'DOCUMENT_MANIFEST.json'})
                    for member in manifest['files']:
                        content = package.read(member['path'])
                        self.assertEqual(hashlib.sha256(content).hexdigest(), member['sha256'])

    def test_original_archive_mismatch_stops_before_writes(self):
        entry = {'tag': 'old', 'original_archive': 'original.zip', 'original_size': 100,
                 'original_sha256': '1' * 64}
        remote = {'assets': [{'name': 'original.zip', 'size': 100, 'digest': 'sha256:' + '2' * 64}]}
        class ReadOnlyAPI:
            def request(self, path, **kwargs):
                if kwargs:
                    raise AssertionError('Must not write before verifying original identity')
                return remote
        with TemporaryDirectory() as directory, self.assertRaisesRegex(ValueError, 'identity mismatch'):
            publish_releases.synchronize(ReadOnlyAPI(), {'releases': [entry]}, Path(directory), publish=True)

    def test_recovery_release_preserves_prerelease_state(self):
        entry = {'tag': 'skytree-v2-recovery', 'name': 'Recovery', 'prerelease': True}
        remote = {'name': 'Recovery', 'body': 'notes', 'draft': False, 'prerelease': True}
        publish_releases.check_release_notes(entry, remote, 'notes')
        remote['prerelease'] = False
        with self.assertRaisesRegex(ValueError, 'publication state mismatch'):
            publish_releases.check_release_notes(entry, remote, 'notes')


if __name__ == '__main__':
    unittest.main()
