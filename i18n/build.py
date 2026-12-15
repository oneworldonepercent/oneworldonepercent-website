#!/usr/bin/env python3
"""Build the multilingual start pages of oneworldonepercent.org.

Source of truth:
  i18n/template.html   page layout with {{key}} placeholders
  i18n/<lang>.json     all texts of one language (en.json is the master)

Output (committed, served by Netlify from website/):
  website/index.html        English (main page)
  website/<lang>/index.html all other languages

Browser-language detection: a tiny inline script on the English page sends
first-time visitors (arriving from outside the site) to their language, if we
have it. No cookies, no storage. Netlify's own Language= redirects were not
used because they mis-handle browsers with several languages set.

Run:  python3 i18n/build.py
"""
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "i18n"
OUT = ROOT / "website"
BASE = "https://oneworldonepercent.org"

# code, native name, text direction, hreflang, og:locale
LANGS = [
    ("en", "English", "ltr", "en", "en_GB"),
    ("de", "Deutsch", "ltr", "de", "de_DE"),
    ("es", "Español", "ltr", "es", "es_ES"),
    ("fr", "Français", "ltr", "fr", "fr_FR"),
    ("pt", "Português", "ltr", "pt", "pt_BR"),
    ("it", "Italiano", "ltr", "it", "it_IT"),
    ("ar", "العربية", "rtl", "ar", "ar_AR"),
    ("zh", "中文", "ltr", "zh-Hans", "zh_CN"),
    ("hi", "हिन्दी", "ltr", "hi", "hi_IN"),
    ("bn", "বাংলা", "ltr", "bn", "bn_BD"),
    ("ur", "اردو", "rtl", "ur", "ur_PK"),
    ("ru", "Русский", "ltr", "ru", "ru_RU"),
    ("id", "Bahasa Indonesia", "ltr", "id", "id_ID"),
    ("ja", "日本語", "ltr", "ja", "ja_JP"),
    ("tr", "Türkçe", "ltr", "tr", "tr_TR"),
    ("sw", "Kiswahili", "ltr", "sw", "sw_KE"),
]


def url(code):
    return f"{BASE}/" if code == "en" else f"{BASE}/{code}/"


def switcher(current):
    cur_name = next(n for c, n, *_ in LANGS if c == current)
    items = []
    for code, name, _d, hl, _o in LANGS:
        href = "/" if code == "en" else f"/{code}/"
        attrs = ' aria-current="true"' if code == current else ""
        items.append(f'<li><a href="{href}" lang="{hl}" hreflang="{hl}"{attrs}>{name}</a></li>')
    globe = ('<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
             'stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/>'
             '<path d="M3 12h18"/><path d="M12 3a14 14 0 0 1 0 18a14 14 0 0 1 0-18z"/></svg>')
    return ('<details class="lang"><summary aria-label="Language">' + globe +
            f'<span>{cur_name}</span></summary><ul>' + "".join(items) + "</ul></details>")


def hreflang():
    lines = [f'<link rel="alternate" hreflang="{hl}" href="{url(c)}">' for c, _n, _d, hl, _o in LANGS]
    lines.append(f'<link rel="alternate" hreflang="x-default" href="{url("en")}">')
    return "\n".join(lines)


def render(template, t, code, direction, oglocale, canonical_code):
    mail = ("mailto:oneworld.onepercent@gmail.com?subject=" + quote(t["mail_subject"]) +
            "&amp;body=" + quote(t["mail_body"]))
    wa = "https://wa.me/?text=" + quote(t["wa_text"] + " " + url(canonical_code))
    special = {
        "@lang": next(hl for c, _n, _d, hl, _o in LANGS if c == code),
        "@dir": direction,
        "@canonical": url(canonical_code),
        "@hreflang": hreflang(),
        "@oglocale": oglocale,
        "@home": "/" if code == "en" else f"/{code}/",
        "@switcher": switcher(code),
        "@mailto": mail,
        "@whatsapp": wa,
        "@detect": DETECT if code == "en" else "",
    }

    def sub(m):
        key = m.group(1)
        if key in special:
            return special[key]
        if key not in t:
            raise KeyError(f"{code}: missing key '{key}'")
        # keep numbers and their unit together (e.g. "1 %", "35 €")
        val = t[key].replace(" %", "\u00a0%").replace(" €", "\u00a0€")
        # attribute values must not contain markup
        return html.escape(val, quote=True) if key in ATTR_KEYS else val

    return re.sub(r"\{\{([@\w]+)\}\}", sub, template)


DETECT = """<script>
(function(){try{
  var have=%s;
  if(document.referrer.indexOf(location.host)>-1)return;
  var l=(navigator.languages&&navigator.languages[0])||navigator.language||"";
  l=l.toLowerCase().split("-")[0];
  if(l!=="en"&&have.indexOf(l)>-1)location.replace("/"+l+"/"+location.hash);
}catch(e){}})();
</script>""" % json.dumps([c for c, *_ in LANGS if c != "en"])

ATTR_KEYS = {"meta_title", "meta_desc", "og_desc", "alt_rice", "alt_market"}


def main():
    template = (SRC / "template.html").read_text(encoding="utf-8")
    master = json.loads((SRC / "en.json").read_text(encoding="utf-8"))
    problems = []
    built = []
    for code, _name, direction, _hl, oglocale in LANGS:
        path = SRC / f"{code}.json"
        if not path.exists():
            problems.append(f"{code}: no translation file, skipped")
            continue
        t = json.loads(path.read_text(encoding="utf-8"))
        missing = sorted(set(master) - set(t))
        extra = sorted(set(t) - set(master))
        if missing or extra:
            problems.append(f"{code}: missing {missing} extra {extra}")
            continue
        page = render(template, t, code, direction, oglocale, code)
        if code == "en":
            (OUT / "index.html").write_text(page, encoding="utf-8")
        else:
            (OUT / code).mkdir(exist_ok=True)
            (OUT / code / "index.html").write_text(page, encoding="utf-8")
        built.append(code)
    for p in problems:
        print("WARN", p, file=sys.stderr)
    print("built:", " ".join(built))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
