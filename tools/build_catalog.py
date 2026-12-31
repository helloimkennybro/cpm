"""Build catalog.json from packages/*/package.json and the json files next to each.

    python3 tools/build_catalog.py --base https://raw.githubusercontent.com/OWNER/cpm/COMMIT/ [--out catalog.json]

The result is the catalog format Angel Engine reads (Settings > Library > catalog URL). Every entry's `download.files` lists the
package's json files (character.json, lines, assets.json ...) with a pinned link, sha256 and size, so installing a character
downloads only those few kilobytes; art, rig, voice and music are fetched later by the engine's asset downloader from the links
inside assets.json (or imported by the user from the archive a shop gave them). Stdlib only."""
import hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
META_KEYS = ('id', 'name', 'variant', 'category', 'kind', 'version', 'summary', 'author', 'license', 'tags', 'rig_format', 'redistribution',
             'requires', 'source', 'source_page', 'credit', 'linked_groups')


def build(base, root=ROOT, local=False):
    """local=True also accepts http://127.0.0.1 (tests only)."""
    ok = base.startswith('https://') or (local and base.startswith('http://127.0.0.1'))
    if not ok or not base.endswith('/'):
        raise SystemExit('--base must be an https link ending in "/", for example https://raw.githubusercontent.com/OWNER/cpm/COMMIT/')
    pk = os.path.join(root, 'packages')
    entries = []
    for cid in sorted(os.listdir(pk)):
        folder = os.path.join(pk, cid)
        if not os.path.isfile(os.path.join(folder, 'package.json')):
            continue
        with open(os.path.join(folder, 'package.json'), encoding='utf-8') as f:
            meta = json.load(f)
        files = []
        names = sorted(os.path.relpath(os.path.join(dp, f), folder).replace(os.sep, '/') for dp, _, fs in os.walk(folder) for f in fs)
        for name in names:
            if name == 'package.json' or not name.endswith(('.json', '.txt')):
                continue
            with open(os.path.join(folder, *name.split('/')), 'rb') as fh:
                data = fh.read()
            files.append({'path': name, 'url': base + 'packages/%s/%s' % (cid, name), 'sha256': hashlib.sha256(data).hexdigest(),
                          'size': len(data)})
        entry = {k: meta[k] for k in META_KEYS if k in meta and meta[k] not in ('', None)}
        entry['download'] = {'files': files}
        entry['size'] = sum(x['size'] for x in files)
        entries.append(entry)
    return {'version': 1, '_about': 'Angel Engine character catalog. JSON only: no art, rig, voice or music is hosted here.',
            'packages': entries}


if __name__ == '__main__':
    a = sys.argv[1:]
    base = a[a.index('--base') + 1] if '--base' in a else ''
    out = a[a.index('--out') + 1] if '--out' in a else os.path.join(ROOT, 'catalog.json')
    cat = build(base)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(cat, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('wrote %s: %d packages' % (out, len(cat['packages'])))
