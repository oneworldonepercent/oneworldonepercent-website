# Translations

The start page exists in 16 languages. **Do not edit `website/index.html` or `website/<lang>/index.html` by hand**, they are generated.

- `template.html`: layout with `{{key}}` placeholders
- `en.json`: English master text; every other `<lang>.json` must have exactly the same keys
- `build.py`: writes `website/index.html` (English) and `website/<lang>/index.html`

Change a text: edit `en.json` (and the other languages), then run `python3 i18n/build.py` and commit everything.
Add a language: add a line to `LANGS` in `build.py`, create `<code>.json`, run the build.

All non-English texts were translated with AI and are marked as such in the footer.
Impressum and Datenschutz stay in German only (legal requirement).
