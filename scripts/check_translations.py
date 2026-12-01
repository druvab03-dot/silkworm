"""
check_translations.py – Audit EN/KN/HI coverage across TRANSLATIONS, JSON files,
new templates/JS, and new API views (Phase 11).

Run: python3 scripts/check_translations.py
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANGS = ('en', 'kn', 'hi')


def load_translations_js():
    """Extract TRANSLATIONS object from frontend/js/translations.js via node."""
    js_path = ROOT / 'frontend' / 'js' / 'translations.js'
    cmd = [
        'node', '-e',
        (
            f"const fs=require('fs');"
            f"const code=fs.readFileSync({json.dumps(str(js_path))},'utf8');"
            f"const m=code.match(/const TRANSLATIONS = (\\{{[\\s\\S]*?\\n\\}});/);"
            f"if(!m) process.exit(2);"
            f"const obj=eval('('+m[1]+')');"
            f"console.log(JSON.stringify(obj));"
        ),
    ]
    out = subprocess.check_output(cmd, text=True)
    return json.loads(out)


def check_translations_dict(tr):
    """Check that every key in TRANSLATIONS has non-empty en, kn, hi."""
    all_keys = set()
    for lang in LANGS:
        all_keys.update(tr.get(lang, {}).keys())

    gaps = []
    for key in sorted(all_keys):
        for lang in LANGS:
            val = tr.get(lang, {}).get(key)
            if not isinstance(val, str) or not val.strip():
                gaps.append(f"translations.js: missing/empty '{key}' for '{lang}'")
    return len(all_keys), gaps


def _check_lang_obj(obj, ctx, gaps):
    """Check a {en, kn, hi} dict for missing/empty entries."""
    checked = 1
    for lang in LANGS:
        val = obj.get(lang)
        if isinstance(val, list):
            if not val:
                gaps.append(f"{ctx}: empty list for '{lang}'")
        elif not isinstance(val, str) or not val.strip():
            gaps.append(f"{ctx}: missing/empty '{lang}'")
    return checked


def check_json_files():
    """Check JSON content files added in Phases 6-10 for EN/KN/HI completeness."""
    checked = 0
    gaps = []

    # 1. farm_management/data/harvest_rules.json
    hr_path = ROOT / 'farm_management' / 'data' / 'harvest_rules.json'
    if hr_path.is_file():
        data = json.loads(hr_path.read_text(encoding='utf-8'))
        if 'disclaimer' in data:
            checked += _check_lang_obj(data['disclaimer'], 'harvest_rules.json:disclaimer', gaps)
        for rule in data.get('rules', []):
            checked += _check_lang_obj(rule.get('advice', {}), f"harvest_rules.json:rule[{rule.get('id')}].advice", gaps)

    # 2. farm_management/data/rearing_roadmap.json
    rr_path = ROOT / 'farm_management' / 'data' / 'rearing_roadmap.json'
    if rr_path.is_file():
        data = json.loads(rr_path.read_text(encoding='utf-8'))
        if 'disclaimer' in data:
            checked += _check_lang_obj(data['disclaimer'], 'rearing_roadmap.json:disclaimer', gaps)
        for st in data.get('stages', []):
            sid = st.get('id')
            for field in ('name', 'moulting_care', 'spraying_disinfection_schedule',
                          'bed_cleaning_schedule', 'dos', 'donts', 'common_risks', 'disease_check_timing'):
                checked += _check_lang_obj(st.get(field, {}), f"rearing_roadmap.json:{sid}.{field}", gaps)
            checked += _check_lang_obj(
                st.get('feeding', {}).get('leaf_guidance', {}),
                f"rearing_roadmap.json:{sid}.feeding.leaf_guidance",
                gaps,
            )

    # 3. knowledge_base/chatbot_kb.json
    kb_path = ROOT / 'knowledge_base' / 'chatbot_kb.json'
    if kb_path.is_file():
        data = json.loads(kb_path.read_text(encoding='utf-8'))
        for entry in data.get('entries', []):
            eid = entry.get('id')
            for field in ('question', 'keywords', 'answer'):
                checked += _check_lang_obj(entry.get(field, {}), f"chatbot_kb.json:{eid}.{field}", gaps)

    return checked, gaps


def scan_hardcoded_strings():
    """Scan new Phase 8-10 templates/JS for hard-coded English user-facing strings."""
    targets = [
        ROOT / 'frontend' / 'outbreak.html',
        ROOT / 'frontend' / 'rearing_guide.html',
        ROOT / 'frontend' / 'static' / 'js' / 'chatbot.js',
    ]
    findings = []
    # Look for hardcoded English sentences in quotes inside JS/HTML text (heuristic)
    pattern = re.compile(r"['\"]([A-Z][a-z]+(?:\s+[a-zA-Z]{2,}){2,}[^'\"]*)['\"]")
    ignore_prefixes = ('Silkworm Care', 'OpenStreetMap', 'Content-Type', 'GET', 'POST')
    for path in targets:
        if not path.is_file():
            continue
        for lineno, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            if 'UI_TEXT' in line or 'en:' in line or 't(' in line or 'console.' in line or 'throw new Error' in line:
                continue
            for m in pattern.finditer(line):
                text = m.group(1)
                if text.startswith(ignore_prefixes):
                    continue
                findings.append(f"{path.relative_to(ROOT)}:{lineno}: {text}")
    return findings


def main():
    tr = load_translations_js()
    tr_keys, tr_gaps = check_translations_dict(tr)
    json_keys, json_gaps = check_json_files()
    hardcoded = scan_hardcoded_strings()

    total_checked = tr_keys + json_keys
    total_gaps = len(tr_gaps) + len(json_gaps) + len(hardcoded)

    print(f"TRANSLATIONS keys checked: {tr_keys} (gaps: {len(tr_gaps)})")
    print(f"JSON content keys checked: {json_keys} (gaps: {len(json_gaps)})")
    print(f"Total keys checked: {total_checked}")
    print(f"Hardcoded English string hits in new templates/JS: {len(hardcoded)}")

    for g in tr_gaps + json_gaps:
        print("  GAP:", g)
    for h in hardcoded:
        print("  HARDCODED:", h)

    return 1 if (tr_gaps or json_gaps) else 0


if __name__ == '__main__':
    sys.exit(main())
