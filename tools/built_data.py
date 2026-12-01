"""The built data as one object: the core plus every language pack (js/data)."""
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def load_all():
    folder = os.path.join(ROOT, 'js', 'data')
    core = json.load(open(os.path.join(folder, 'core.json'), encoding='utf-8'))
    entries = list(core['entries'])
    for lang in core.get('packs', []):
        entries += json.load(open(os.path.join(folder, 'packs', lang + '.json'), encoding='utf-8'))['entries']
    return dict(core, entries=entries)
