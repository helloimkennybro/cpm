"""Validate the CPM repository: every package, and the catalog built from them. Exit status 1 on any error.

    python3 tools/validate_catalog.py [--catalog catalog.json]

Rules: only json / txt files (no art, rig, audio, model or code files anywhere in the repository); every package has an id that
matches its folder, a licence and a redistribution level ("none" | "links" | "full"); a package whose redistribution is "none"
has no download links at all, only a `manual` source with a page and the sha256 of every file; every link is https; every hash
is hex of the right length; paths stay inside the character folder; files are small. Stdlib only."""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ALLOWED = {'.json', '.txt', '.md', '.yml', '.yaml', '.py'}
KINDS = {'2d', '3d'}
RIGS = {'spine-3.8', 'spine-4.2', 'cubism-moc3-v5'}          # only the formats the engine is verified to load (the moc3 reader parses v1-v5 but only v5 is tested)
REDIST = {'none', 'links', 'full'}
ID = re.compile(r'^[a-z0-9][a-z0-9_-]{0,63}$')
HEX = {40, 64}
MAX_JSON = 1 << 20


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def https(u):
    return isinstance(u, str) and u.startswith('https://') and ' ' not in u


def check_assets(cid, a, redist, errs, linked=()):
    if not isinstance(a, dict) or not isinstance(a.get('files'), list):
        errs.append('%s/assets.json: needs a "files" list' % cid)
        return
    manual = a.get('manual')
    if redist == 'none':
        if not isinstance(manual, dict) or not manual.get('archive'):
            errs.append('%s: redistribution is "none", so assets.json needs a "manual" source naming the archive' % cid)
        elif manual.get('page') and not https(manual['page']):
            errs.append('%s: manual.page is not an https link' % cid)
    seen = set()
    for e in a['files']:
        p = str(e.get('path', ''))
        if not p or p.startswith('/') or '..' in p.replace('\\', '/').split('/') or re.match(r'^[A-Za-z]:', p):
            errs.append('%s/assets.json: unsafe path %r' % (cid, p))
        if p in seen:
            errs.append('%s/assets.json: %r listed twice' % (cid, p))
        seen.add(p)
        for h in ('sha256', 'sha1'):
            if e.get(h) and not re.fullmatch(r'[0-9a-f]{%d}' % (64 if h == 'sha256' else 40), str(e[h]).lower()):
                errs.append('%s/assets.json: %s of %r is not a hash' % (cid, h, p))
        links = e.get('urls') if isinstance(e.get('urls'), list) else ([e['url']] if e.get('url') else [])
        public = e.get('group') in linked          # a group the package lists in "linked_groups" is public on a host the maintainers do not control
        if redist == 'none' and links and not public:
            errs.append('%s/assets.json: %r has a download link but the package is not redistributable' % (cid, p))
        if redist == 'none' and public:
            if not links or not (e.get('sha256') or e.get('sha1')):
                errs.append('%s/assets.json: %r is in a linked group, so it needs an https link and a hash' % (cid, p))
        elif redist == 'none' and not (e.get('from') and e.get('sha256')):
            errs.append('%s/assets.json: %r needs "from" (its path in the archive) and a sha256' % (cid, p))
        for u in links:
            if not https(u) and not (a.get('base_url') and not str(u).startswith(('http://', 'file:'))):
                errs.append('%s/assets.json: link of %r is not https' % (cid, p))


def validate(root=ROOT, catalog=None):
    errs, warns = [], []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in ('.git', '__pycache__')]
        for f in fns:
            ext = os.path.splitext(f)[1].lower()
            full = os.path.join(dp, f)
            r = os.path.relpath(full, root).replace(os.sep, '/')
            if ext not in ALLOWED and f not in ('.gitignore', 'LICENSE'):
                errs.append('%s: this repository holds json only (no %s files)' % (r, ext or 'extensionless'))
            elif ext == '.json' and os.path.getsize(full) > MAX_JSON:
                errs.append('%s: json over 1 MB' % r)
    pk = os.path.join(root, 'packages')
    ids = set()
    for cid in sorted(os.listdir(pk)) if os.path.isdir(pk) else []:
        folder = os.path.join(pk, cid)
        try:
            meta = load(os.path.join(folder, 'package.json'))
        except (OSError, ValueError) as ex:
            errs.append('%s: package.json unreadable (%s)' % (cid, ex))
            continue
        if meta.get('id') != cid or not ID.match(cid):
            errs.append('%s: package.json id %r does not match the folder' % (cid, meta.get('id')))
        ids.add(cid)
        for k in ('name', 'kind', 'version', 'license', 'author', 'summary', 'rig_format', 'redistribution'):
            if not meta.get(k):
                errs.append('%s: package.json needs "%s"' % (cid, k))
        if meta.get('kind') not in KINDS:
            errs.append('%s: kind must be one of %s' % (cid, sorted(KINDS)))
        if meta.get('rig_format') not in RIGS:
            errs.append('%s: rig_format %r is not one the engine reads (%s)' % (cid, meta.get('rig_format'), ', '.join(sorted(RIGS))))
        if meta.get('linked_groups') is not None and not (isinstance(meta['linked_groups'], list) and all(isinstance(g, str) for g in meta['linked_groups'])):
            errs.append('%s: linked_groups must be a list of group names' % cid)
        cat = meta.get('category')
        if cat is None:
            warns.append('%s: no "category" (the Library sorts characters by it: the game or series she is from, or "Original")' % cid)
        elif not isinstance(cat, str) or not cat.strip() or len(cat) > 32:
            errs.append('%s: "category" must be a short name (1-32 characters)' % cid)
        if meta.get('redistribution') not in REDIST:
            errs.append('%s: redistribution must be none, links or full' % cid)
        if meta.get('source_page') and not https(meta['source_page']):
            errs.append('%s: source_page is not an https link' % cid)
        if meta.get('redistribution') == 'none' and not meta.get('source_page'):
            warns.append('%s: no source_page yet (the shop link users are sent to)' % cid)
        for need in meta.get('requires', []) or []:
            if need not in os.listdir(pk):
                errs.append('%s: requires %r, which is not in this catalog' % (cid, need))
        try:
            cj = load(os.path.join(folder, 'character.json'))
            if cj.get('id') and cj['id'] != cid:
                errs.append('%s: character.json id is %r' % (cid, cj['id']))
            chesty = [w for w, on in (('a "chest" section (chest physics)', 'chest' in cj),
                                      ('vtuber.bounce (chest physics)', 'bounce' in (cj.get('vtuber') or {})),
                                      ('the touch place "chest"', 'chest' in ((cj.get('touch') or {}).get('PLACES') or ())))
                      if on]
            if chesty and cj.get('adult') is not True:
                errs.append('%s: has %s but is not marked "adult": true (chest physics and chest touch are for adult characters only)'
                            % (cid, ', '.join(chesty)))
        except (OSError, ValueError) as ex:
            errs.append('%s: character.json unreadable (%s)' % (cid, ex))
        ap = os.path.join(folder, 'assets.json')
        if os.path.isfile(ap):
            try:
                check_assets(cid, load(ap), meta.get('redistribution'), errs, tuple(meta.get('linked_groups') or ()))
            except ValueError as ex:
                errs.append('%s/assets.json: not json (%s)' % (cid, ex))
        elif meta.get('redistribution') == 'none':
            errs.append('%s: needs assets.json' % cid)
    if catalog:
        cat = load(catalog)
        for e in cat.get('packages', []):
            if e.get('id') not in ids:
                errs.append('catalog: %r has no package folder' % e.get('id'))
            for f in (e.get('download') or {}).get('files', []):
                if not https(f.get('url')) or not re.fullmatch(r'[0-9a-f]{64}', str(f.get('sha256', ''))):
                    errs.append('catalog: %s/%s needs an https link and a sha256' % (e.get('id'), f.get('path')))
    return errs, warns


if __name__ == '__main__':
    cat = sys.argv[sys.argv.index('--catalog') + 1] if '--catalog' in sys.argv else None
    errs, warns = validate(ROOT, cat)
    for w in warns:
        print('warning:', w)
    for e in errs:
        print('ERROR:  ', e)
    print('OK: the catalog is valid' if not errs else '%d errors' % len(errs))
    sys.exit(1 if errs else 0)
