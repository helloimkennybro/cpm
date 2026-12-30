"""CPM tests: the real packages validate, the builder pins hashes, and the validator refuses what it must."""
import hashlib, json, os, shutil, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import build_catalog, validate_catalog

BASE = 'https://example.invalid/cpm/abc123/'


def jl(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def jd(obj, path):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f)


def copy_repo():
    d = tempfile.mkdtemp(prefix='cpm_test_')
    shutil.copytree(os.path.join(ROOT, 'packages'), os.path.join(d, 'packages'))
    return d


class CPM(unittest.TestCase):
    def test_real_packages_are_valid(self):
        errs, _ = validate_catalog.validate(ROOT)
        self.assertEqual(errs, [])

    def test_builder_pins_every_file(self):
        cat = build_catalog.build(BASE)
        self.assertEqual({e['id'] for e in cat['packages']}, {'yuuka', 'yuuka_pajama', 'camellia'})
        for e in cat['packages']:
            for f in e['download']['files']:
                src = os.path.join(ROOT, 'packages', e['id'], f['path'])
                with open(src, 'rb') as fh:
                    data = fh.read()
                self.assertEqual(f['sha256'], hashlib.sha256(data).hexdigest())
                self.assertEqual(f['size'], len(data))
                self.assertTrue(f['url'].startswith(BASE))

    def test_builder_refuses_a_bad_base(self):
        for bad in ('', 'http://x/', 'https://x/no-trailing-slash'):
            with self.assertRaises(SystemExit):
                build_catalog.build(bad)

    def test_catalog_validates(self):
        d = copy_repo()
        out = os.path.join(d, 'catalog.json')
        json.dump(build_catalog.build(BASE, ROOT), open(out, 'w', encoding='utf-8'))
        errs, _ = validate_catalog.validate(d, out)
        self.assertEqual(errs, [])
        shutil.rmtree(d)

    def test_media_is_refused_anywhere(self):
        d = copy_repo()
        for name in ('x.png', 'x.moc3', 'x.skel', 'x.mp3', 'x.safetensors', 'x.zip'):
            with open(os.path.join(d, 'packages', 'camellia', name), 'wb') as f:
                f.write(b'\0')
            errs, _ = validate_catalog.validate(d)
            self.assertTrue(any(name in e for e in errs), name)
            os.remove(os.path.join(d, 'packages', 'camellia', name))
        shutil.rmtree(d)

    def test_protected_package_cannot_carry_links(self):
        d = copy_repo()
        p = os.path.join(d, 'packages', 'camellia', 'assets.json')
        a = jl(p)
        a['files'][0]['url'] = 'https://example.invalid/model.moc3'
        jd(a, p)
        errs, _ = validate_catalog.validate(d)
        self.assertTrue(any('not redistributable' in e for e in errs), errs)
        shutil.rmtree(d)

    def test_linked_group_may_have_links_on_a_protected_package(self):
        d = copy_repo()
        try:
            ap = os.path.join(d, 'packages', 'camellia', 'assets.json')
            a = jl(ap)
            voice = [e for e in a['files'] if e.get('group') == 'voice']
            self.assertTrue(voice and all(e['urls'] and (e.get('sha256') or e.get('sha1')) for e in voice))
            errs, _ = validate_catalog.validate(d)
            self.assertEqual(errs, [])
            # the same link on a model file is still refused
            rig = [e for e in a['files'] if e.get('group') == 'rig'][0]
            rig['urls'] = ['https://example.invalid/model.moc3']
            jd(a, ap)
            errs, _ = validate_catalog.validate(d)
            self.assertTrue(any('not redistributable' in e for e in errs), errs)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_a_linked_voice_file_needs_a_hash_and_https(self):
        d = copy_repo()
        try:
            ap = os.path.join(d, 'packages', 'camellia', 'assets.json')
            a = jl(ap)
            v = [e for e in a['files'] if e.get('group') == 'voice'][0]
            v.pop('sha1', None)
            v.pop('sha256', None)
            jd(a, ap)
            errs, _ = validate_catalog.validate(d)
            self.assertTrue(any('needs an https link and a hash' in e for e in errs), errs)
            v['sha1'] = '0' * 40
            v['urls'] = ['http://example.invalid/a.ogg']
            jd(a, ap)
            errs, _ = validate_catalog.validate(d)
            self.assertTrue(any('not https' in e for e in errs), errs)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_voice_setup_travels_but_no_audio_or_transcripts(self):
        cat = build_catalog.build(BASE)
        for e in cat['packages']:
            paths = [f['path'] for f in e['download']['files']]
            if e['id'] in ('yuuka', 'camellia'):
                self.assertIn('voices/voice.json', paths)
                self.assertIn('voices/clip_metadata/manifest.json', paths)
            self.assertFalse([p for p in paths if p.endswith(('.ogg', '.wav', '.mp3')) or 'transcripts' in p], paths)
        for dp, _, fs in os.walk(os.path.join(ROOT, 'packages')):
            for f in fs:
                if f == 'manifest.json':
                    m = jl(os.path.join(dp, f))
                    self.assertFalse([k for v in m.values() for k, x in v.items() if k in ('transcript_ja', 'translation_en', 'romaji', 'kana', 'auto_transcript') and x])

    def test_protected_package_needs_the_manual_source_and_hashes(self):
        d = copy_repo()
        p = os.path.join(d, 'packages', 'camellia', 'assets.json')
        a = jl(p)
        del a['manual']
        a['files'][1].pop('sha256')
        jd(a, p)
        errs, _ = validate_catalog.validate(d)
        self.assertTrue(any('manual' in e for e in errs), errs)
        self.assertTrue(any('sha256' in e for e in errs), errs)
        shutil.rmtree(d)

    def test_unsafe_paths_and_bad_hashes(self):
        d = copy_repo()
        p = os.path.join(d, 'packages', 'yuuka', 'assets.json')
        a = jl(p)
        a['files'][0]['path'] = '../../evil.json'
        a['files'][1]['sha256'] = 'zz'
        jd(a, p)
        errs, _ = validate_catalog.validate(d)
        self.assertTrue(any('unsafe path' in e for e in errs), errs)
        self.assertTrue(any('not a hash' in e for e in errs), errs)
        shutil.rmtree(d)

    def test_id_must_match_folder_and_rig_must_be_known(self):
        d = copy_repo()
        p = os.path.join(d, 'packages', 'yuuka', 'package.json')
        m = jl(p)
        m['id'] = 'someone_else'
        m['rig_format'] = 'mystery-3000'
        jd(m, p)
        errs, _ = validate_catalog.validate(d)
        self.assertTrue(any('does not match the folder' in e for e in errs), errs)
        self.assertTrue(any('rig_format' in e for e in errs), errs)
        shutil.rmtree(d)

    def test_the_protected_model_is_absent(self):
        for dp, _d, fs in os.walk(ROOT):
            for f in fs:
                self.assertNotIn(os.path.splitext(f)[1].lower(), {'.moc3', '.png', '.skel', '.atlas', '.mp3', '.ogg', '.wav'}, os.path.join(dp, f))


if __name__ == '__main__':
    unittest.main(verbosity=2)
