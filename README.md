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

## Category, colours and docks (Angel Engine 1.2)

**Category.** `package.json` (and a catalog entry) names the character's category: the game or series she is from, or `"Original"`.
The Library shows one pill per category above the cards, and search matches it too. A package without one is sorted by its tags
(`blue archive`, `wuthering-waves`, `original`), else under "Other".

```json
"category": "Blue Archive"
```

**Colours.** `character.json` `"theme": {"accent": "#3E8BE8"}` is her colour. The interface takes it while she is on screen (the
first swatch in Settings > Appearance, on by default); a colour the user picks themselves turns that off. An outfit may have its own
(Pajama Yuuka is violet).

**Docks.** Small apps that belong to her, each a round button under the gear that opens a panel on the right. The engine ships the
dock *types*; a character only fills them in with JSON, so a package never brings code:

```json
"docks": [
  {"type": "messenger", "title": "MomoTalk", "icon": "chat",
   "hint": "Sensei messaged you on MomoTalk, the messenger app everyone in Kivotos uses.",
   "placeholder": "Message Yuuka", "empty": "Text her. She answers like a text, without speaking.",
   "style": {"header": "#F78FA7", "header_text": "#FFFFFF", "background": "#EEF2F6",
             "her_bubble": "#4C5B6F", "her_text": "#FFFFFF", "my_bubble": "#4A8AD8", "my_text": "#FFFFFF"}},
  {"type": "ledger", "id": "seminar_ledger", "title": "Seminar Ledger", "icon": "ledger", "currency": "¥", "budget": 30000,
   "hello": "[warm 0.3] 今月の支出、ちゃんと記録してくださいね。",
   "lines": {"fine": ["[warm 0.4] ..."], "careful": ["[concerned 0.4] ..."], "near": ["[stern 0.45] ..."], "over": ["[stern 0.5] ..."]}}
]
```

| type | what it is |
|---|---|
| `messenger` | a phone messenger with her: the same conversation as the chat, but a message typed here is a text. Her brain is told so (`hint` is added to the engine's own texting note), she answers in short bubbles, one per line, and does not say it out loud. |
| `ledger` | an expense book: amounts and what they were for, this month's total against `budget`. After each entry she says one of `lines` (by how much of the budget is gone: under half `fine`, from half `careful`, from 85% `near`, over `over`) in her own voice. Kept in `data/docks/<id>.json`, so her outfits share one book. |

`icon` is one of `chat`, `note`, `ledger`, `star`. Up to 4 docks. Her lines use her own emotion tags, like `lines.json`.
An outfit (`"extends"`) has her docks unless it lists its own.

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
