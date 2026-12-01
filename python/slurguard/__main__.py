"""slurguard on the command line: the same commands as the JavaScript one.

    python -m slurguard check "some name" [--why] [--preset strict] [--config rules.json]
    python -m slurguard find "n1gg3r"
    python -m slurguard list [--category racism] [--lang fr] [--terms]
    python -m slurguard audit names.txt
    python -m slurguard export > rules.json

Exit code: 0 when everything passes, 1 when something is refused or held, 2 on misuse.
"""
import argparse
import json
import sys

from . import Guard, PRESETS


def main(argv=None):
    p = argparse.ArgumentParser(prog='slurguard', epilog='Note: --terms prints slurs and hate symbols; it exists for moderation only.')
    p.add_argument('command', choices=['check', 'find', 'list', 'audit', 'export'])
    p.add_argument('rest', nargs='*')
    p.add_argument('--preset', choices=PRESETS)
    p.add_argument('--config')
    p.add_argument('--category')
    p.add_argument('--lang')
    p.add_argument('--why', action='store_true')
    p.add_argument('--terms', action='store_true')
    a = p.parse_args(argv)

    options = json.load(open(a.config, encoding='utf-8')) if a.config else {}
    if a.preset:
        options['preset'] = a.preset
    guard = Guard(options)

    def show(o):
        print(json.dumps(o, ensure_ascii=False, indent=2))

    if a.command == 'check':
        worst = 0
        for t in a.rest:
            r = guard.explain(t) if a.why else guard.check(t)
            if r['verdict'] != 'allow':
                worst = 1
            if a.why:
                show(dict(text=t, **r))
            else:
                ids = list(dict.fromkeys(m['id'] for m in r['matches']))
                print('%-7s %s%s' % (r['verdict'], t, '  (%s)' % ', '.join(ids) if ids else ''))
        return worst
    if a.command == 'find':
        show([e if a.terms else {k: v for k, v in e.items() if k != 'term'} for e in guard.find(' '.join(a.rest))])
        return 0
    if a.command == 'list':
        show(guard.list(category=a.category, lang=a.lang, with_terms=a.terms))
        return 0
    if a.command == 'audit':
        names = [x.strip() for x in open(a.rest[0], encoding='utf-8') if x.strip()]
        out = guard.audit(names)
        for o in out:
            print('%-7s %s  (%s)' % (o['verdict'], o['text'], ', '.join(o['ids'])))
        sys.stderr.write('%d of %d names would be refused or held\n' % (len(out), len(names)))
        return 1 if out else 0
    show(guard.export())
    return 0


if __name__ == '__main__':
    sys.exit(main())
