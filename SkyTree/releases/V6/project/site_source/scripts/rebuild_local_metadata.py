"""Rebuild website metadata from the unpacked package, without archive self-hashes."""
from pathlib import Path
import argparse
from release_metadata import build_data, write_json

SITE = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, default=SITE.parent)
    parser.add_argument('--version', default='V6')
    args = parser.parse_args()
    data = build_data(args.package.resolve(), SITE, args.version, mode='local')
    write_json(SITE/'data.json', data)
    write_json(SITE/'releases'/'catalog.json', data['release_catalog'])
    print({'local_data':str(SITE/'data.json'), 'version':args.version, 'archive_hash_included':False})


if __name__ == '__main__':
    main()
