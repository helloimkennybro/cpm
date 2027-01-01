# CPM

The character catalog for [Angel Engine](https://github.com/helloimkennybro/angel-engine). Open **Settings > Library** in the app to browse
and install from it. Made for Blue Archive fans first, but characters from anywhere are welcome.

**This repo is JSON only.** No art, rigs, voices, music or models, ever (CI refuses them). A package just says what the character is
and where to get her files, with a hash for every file:

```
packages/<id>/
    package.json      the catalog card: name, category, licence, where it's from
    character.json    personality, touch map, reactions, voice, colours, docks
    lines.json        her lines
    assets.json       every file she needs: link (or the shop archive), sha256, size
```

If the creator forbids reuploads, there are no links at all: you grab the archive from their shop yourself, and the app checks
every file against its hash.

## Add a character

1. Make `packages/<id>/` with the files above. Full format: `docs/FORMAT.md`.
2. Use real links and hashes only (`tools/make_assets_manifest.py` in the engine repo builds `assets.json` for you).
3. Run `python tools/validate_catalog.py` and `python -m unittest discover -s tests`.
4. Rebuild the catalog: `python tools/build_catalog.py --base https://raw.githubusercontent.com/OWNER/REPO/COMMIT/`.

## Camellia

Camellia (椿) is by shibutani (渋谷芒), a free BOOTH model: no streaming, no monetization, no resale. Only her JSON is here;
the model is never mirrored by this project.
