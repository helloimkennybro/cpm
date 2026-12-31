# CPM: Character Package Manager catalog for Angel Engine

Angel Engine is made for Blue Archive fans first; packages for characters from other games and creators are welcome too.

This repository holds **JSON only**: what Angel Engine needs to list, install and load a character.
It never holds art, rigs, voices, music or model weights, and a CI check refuses any such file.

```
packages/<id>/
    package.json      catalog card: name, kind, rig_format, licence, redistribution, source_page, requires
    character.json    the character: personality, touch map, reactions, voice settings
    lines.json ...    her lines
    assets.json       the asset downloader's map: every file the character needs, with its link, sha256 and size
```

## What a package can contain

A package is JSON, but the assets it points to differ by what the creator allows (`redistribution` in `package.json`):

| redistribution | meaning | what `assets.json` holds |
|---|---|---|
| `links` | the files are public on a host the maintainers do not control | an https link for each file (mirrors allowed) and its sha256 |
| `full` | the creator allows hosting the files | the same, and the files may sit on a CDN or a release |
| `none` | the creator forbids redistribution | **no links**: a `manual` source (the shop page and archive name) and, per file, its path inside the archive and its sha256 |

Sometimes a package is only JSON and everything is downloaded. Sometimes the mesh and textures sit in a release asset.
It depends on legal availability and on the licence the creator gave, which is recorded in `license` and credited in the app.
Nothing is ever hosted here without that permission.

## How a character gets installed

1. The user points Angel Engine at this catalog (Settings > Library).
2. Install downloads the few JSON files, each checked against the sha256 in the catalog.
3. The asset downloader reads `assets.json` and fetches each file from its link, verifying hashes, resuming partial downloads and never overwriting a valid file.
4. For `redistribution: none` the user gets the archive from the shop with their own account. The app finds it in Downloads (or the user picks it), unpacks only the files listed, and verifies each hash.
5. The autoloader finds the installed character and loads it with the right rig runtime.

## Adding a character

1. Create `packages/<id>/` with the files above. `rig_format` must be one the engine reads (`spine-3.8`, `spine-4.2`, `cubism-moc3-v5`).
2. Fill `assets.json` with real links and hashes (`tools/make_assets_manifest.py` in the engine repo builds it from a character folder). Never invent a link or a hash.
3. Run `python tools/validate_catalog.py`, then `python -m unittest discover -s tests`.
4. Build the catalog: `python tools/build_catalog.py --base https://raw.githubusercontent.com/OWNER/REPO/COMMIT/`.

## Camellia

Camellia (椿) is by shibutani (渋谷芒), a free BOOTH model. The creator's terms: no streaming, no monetization, no resale.
This repository holds only her JSON. The model is not here and is not mirrored anywhere by this project.
