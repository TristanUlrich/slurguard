"""slurguard on the command line: the same commands and options as the JavaScript one.

    python -m slurguard --help

Exit code of check and audit: 0 when everything passes, 1 when the worst verdict is review
(held for a person), 2 when something is refused; 64 on misuse.
Never call it from a server with a file path that came from a user: it reads the files it is given.
"""
import json
import sys

from . import Guard, PRESETS, SlurguardError

HELP = """slurguard: keeps slurs out of usernames and short public text.

usage:
  slurguard check NAME...          the verdict for each name (or one per line on standard input)
  slurguard find WORD              the entries a word triggers, disguised or not
  slurguard list                   the entries in force (no words unless --terms)
  slurguard audit FILE             which names in a file (one per line) would be refused or held
  slurguard learn FILE             suggestions from moderators' decisions (JSON lines:
                                   {"text": "...", "decision": "allow" | "review" | "refuse"})
  slurguard export                 the settings, to edit and pass back with --config

options:
  --preset NAME     relaxed, standard (default), strict or kids
  --locale CODES    the project's languages, comma-separated (es or hi,ur): wakes the words that
                    are slurs only there, and lets through the ordinary words of those languages
  --max-length N    longest accepted text (default 4096; a username field wants about 30)
  --config FILE     settings saved with export
  --text            judge sentences (word by word) instead of names
  --json            one JSON object per line
  --why             with check: every match, with its listed term (for logs only you read)
  --category NAME   with list
  --lang CODE       with list
  --terms           with list and find: include the words themselves (moderation only)
  --help, --version

exit code of check and audit: 0 all allowed, 1 something held for review, 2 something refused,
64 misuse.

Note: --terms and --why print slurs and hate symbols; they exist for moderation only."""

KNOWN = {'--preset', '--locale', '--max-length', '--config', '--category', '--lang', '--text', '--json', '--why', '--terms', '--help', '--version', '-h'}
VALUED = {'--preset', '--locale', '--max-length', '--config', '--category', '--lang'}
RANK = {'allow': 0, 'review': 1, 'refuse': 2}


def fail(msg):
    sys.stderr.write('slurguard: %s\nRun slurguard --help.\n' % msg)
    sys.exit(64)


def read_text(path):
    try:
        with open(path, encoding='utf-8') as f:
            return f.read()
    except OSError as e:
        fail('cannot read "%s" (%s)' % (path, e.strerror or e))


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    for a in args:
        if a.startswith('-') and a != '-' and a not in KNOWN:
            fail('unknown option "%s"' % a)
    opts = {}
    for name in VALUED:
        if name in args:
            k = args.index(name)
            if k + 1 >= len(args) or args[k + 1].startswith('--'):
                fail('%s needs a value' % name)
            opts[name] = args[k + 1]
            del args[k:k + 2]
    flags = set()
    for name in ('--text', '--json', '--why', '--terms', '--help', '--version', '-h'):
        while name in args:
            args.remove(name)
            flags.add(name)
    if '--help' in flags or '-h' in flags:
        print(HELP)
        return 0
    if '--version' in flags:
        from importlib.metadata import version, PackageNotFoundError
        try:
            v = version('slurguard')
        except PackageNotFoundError:
            v = '0.1.0'
        print('%s (data %s)' % (v, Guard().data_version))
        return 0
    cmd, rest = (args[0], args[1:]) if args else (None, [])

    options = {}
    if '--config' in opts:
        try:
            options = json.loads(read_text(opts['--config']))
        except ValueError as e:
            fail('"%s" is not valid JSON (%s)' % (opts['--config'], e))
    if '--preset' in opts:
        options['preset'] = opts['--preset']
    if '--locale' in opts:
        options['locale'] = [x.strip() for x in opts['--locale'].split(',') if x.strip()]
    if '--max-length' in opts:
        if not opts['--max-length'].isdigit() or int(opts['--max-length']) < 1:
            fail('--max-length needs a whole number above 0')
        options['maxLength'] = int(opts['--max-length'])
    try:
        guard = Guard(options)
    except SlurguardError as e:
        fail('%s (presets: %s)' % (str(e).replace('slurguard: ', '', 1), ', '.join(PRESETS)))
    mode = 'text' if '--text' in flags else 'name'
    as_json = '--json' in flags

    def show(o):
        print(json.dumps(o, ensure_ascii=False, indent=None if as_json else 2))

    if cmd == 'check':
        items = rest or ([x for x in sys.stdin.read().splitlines() if x.strip()] if not sys.stdin.isatty() else [])
        if not items:
            fail('check needs a name, or names on standard input')
        worst = 0
        for t in items:
            r = guard.explain(t, mode) if '--why' in flags else guard.check(t, mode)
            worst = max(worst, RANK[r['verdict']])
            if as_json or '--why' in flags:
                show(dict(text=t, **r))
            else:
                print('%-7s %s%s' % (r['verdict'], t, '  (%s)' % r['code'] if r['code'] else ''))
        return worst
    if cmd == 'find':
        if not rest:
            fail('find needs a word')
        show([e if '--terms' in flags else {k: v for k, v in e.items() if k != 'term'} for e in guard.find(' '.join(rest))])
        return 0
    if cmd == 'list':
        show(guard.list(category=opts.get('--category'), lang=opts.get('--lang'), with_terms='--terms' in flags))
        return 0
    if cmd == 'audit':
        if not rest:
            fail('audit needs a file, one name per line')
        names = [x.strip() for x in read_text(rest[0]).splitlines() if x.strip()]
        out = guard.audit(names, mode)
        for o in out:
            show(o) if as_json else print('%-7s %s  (%s)' % (o['verdict'], o['text'], ', '.join(o['ids'])))
        sys.stderr.write('%d of %d names would be refused or held\n' % (len(out), len(names)))
        return max([0] + [RANK[o['verdict']] for o in out])
    if cmd == 'learn':
        if not rest:
            fail('learn needs a file of decisions, one JSON object per line')
        decisions = []
        for k, line in enumerate(read_text(rest[0]).splitlines()):
            if line.strip():
                try:
                    decisions.append(json.loads(line))
                except ValueError:
                    fail('line %d of "%s" is not JSON' % (k + 1, rest[0]))
        show(guard.learn(decisions))
        return 0
    if cmd == 'export':
        show(guard.export())
        return 0
    fail('unknown command "%s"' % cmd if cmd else 'a command is needed')


if __name__ == '__main__':
    sys.exit(main())
