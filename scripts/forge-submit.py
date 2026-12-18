#!/usr/bin/env python3
"""Validate and publish one new Forge idea locally. Never push."""

import sys
sys.dont_write_bytecode = True

import argparse
from contextlib import ExitStack
import fcntl
import json
import math
import os
from pathlib import Path
import re
import subprocess
import time


ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / 'STATUS.md'
LOG = ROOT / 'logbook/progress.log'
IDEAS = ROOT / 'forge/ideas'
TIERS = 'ideas research evaluations proposals final-reviews discoveries graveyard'.split()
HEADER = '| pipeline | state | stage | active-artifact | next-action | updated |'
SECTIONS = ['## Question and Value', '## Origin and Prior Work', '## Research Plan', '## Sources']
URL = re.compile(r'''https?://[^\s<>`"']+''', re.I)
ROOTS = {
    'agentic-brain': Path(os.getenv('FORGE_BRAIN_ROOT', '/srv/brain/agentic-brain')),
    'investing-hub': Path(os.getenv('FORGE_INVESTING_ROOT', '/srv/investing/investing-hub')),
}


def run(*cmd, ok=(0,), **identity):
    # Ignore inherited Git repository/index overrides. Even status must be read-only.
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(identity, GIT_OPTIONAL_LOCKS='0', TMPDIR=str(ROOT / '.git'), LC_ALL='C')
    result = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, errors='replace')
    if result.returncode not in ok:
        reason = (result.stderr or result.stdout).strip().replace('\n', ' ')
        raise RuntimeError(f'{cmd[0]} {cmd[1]} failed: {reason}')
    return result.stdout.strip()


def check_path(ref, errors, notes):
    prefix, _, path = ref.partition(':')
    if ':' not in ref:
        prefix, path = '', ref
    if not path or Path(path).is_absolute() or '..' in Path(path).parts:
        errors.append(f'expected relative repository path: {ref}')
    elif prefix and prefix not in ROOTS:
        errors.append(f'unknown repository: {ref}')
    else:
        root = ROOTS.get(prefix, ROOT).resolve()
        if not root.is_dir():
            notes.add(f'note: skipped {prefix} path checks; {root} unavailable')
        elif not (root / path).resolve().is_relative_to(root) or not (root / path).exists():
            errors.append(f'missing or out-of-repository source: {ref}')


def check_sources(lines, cited, errors, notes):
    entries = []
    for line in lines:
        if not line.strip():
            continue
        match = re.fullmatch(r'(\d+)\.[ \t]+(.*)', line)
        if match:
            entries.append([match[1], match[2]])
            if match[1] != str(len(entries)):
                errors.append(f'Sources: expected {len(entries)}. instead of {match[1]}.')
        elif entries and line[0].isspace():
            entries[-1][1] += '\n' + line
        else:
            errors.append(f'Sources: expected numbered entry or indented continuation: {line}')
    if not entries:
        errors.append('Sources: expected a numbered list starting at 1')
    links = []
    for n, text in entries:
        text = text.strip()
        if len(re.findall(r'\[(?:high|medium|low)\]', text)) != 1:
            errors.append(f'source {n}: expected exactly one quality label [high], [medium] or [low]')
        if n not in cited:
            errors.append(f'uncited source [{n}]')
        if re.search(r'''(?:^|[\s`'"(<\[=:])(?:/|[A-Za-z]:[\\/])\S''', URL.sub('', text)):
            errors.append(f'source {n}: absolute filesystem path')
        # A numbered source can group several path-first bullets.
        for part in re.split(r'\n[ \t]+- +(?=`)', text):
            if part.startswith('`') and not URL.match(part, 1):
                ref, sep, _ = part[1:].partition('`')
                if not sep or '\n' in ref:
                    errors.append(f'source {n}: malformed backticked path')
                else:
                    check_path(ref, errors, notes)
                    links.append(ref)
            for url in URL.findall(part):
                url = url.rstrip('.,;:!?]')
                while url.endswith(')') and url.count(')') > url.count('('):
                    url = url[:-1]
                links.append(url)
    for n in sorted(cited - {n for n, _ in entries}):
        errors.append(f'dangling citation [{n}]')
    return list(dict.fromkeys(links))


def check_body(body, errors, notes):
    if not body.isascii():
        errors.append('body must be ASCII')
    lines = body.splitlines()
    if not lines or not re.match(r'^# +\S', lines[0]) or any(
            re.match(r'^ {0,3}#(?:\s|$)', line) for line in lines[1:]):
        errors.append('body must start with a single # Title, without frontmatter')
    headings = [i for i, line in enumerate(lines) if re.match(r'^ {0,3}##(?:\s|$)', line)]
    if [lines[i] for i in headings] != SECTIONS:
        errors.append('expected exactly these sections in order: ' + ', '.join(SECTIONS))
    for i, end in zip(headings, headings[1:] + [len(lines)]):
        if not any(line.strip() for line in lines[i + 1:end]):
            errors.append(f'empty section: {lines[i]}')
    if '## Sources' in lines:
        start = lines.index('## Sources')
        cited = set(re.findall(r'\[(\d+)\]', '\n'.join(lines[:start])))
        return check_sources(lines[start + 1:], cited, errors, notes)
    return []


def check_options(a, errors):
    fields = [('author', a.author), ('next-action', a.next_action), ('origin', a.origin),
              ('git-name', a.git_name), ('git-email', a.git_email)]
    for key, value in fields + [('link', link) for link in a.link]:
        if value is not None:
            if not value.strip() or not value.isascii() or not value.isprintable():
                errors.append(f'{key}: expected one nonempty ASCII line')
            if key in ('origin', 'next-action', 'author') and '|' in value:
                errors.append(f'{key}: no | allowed')
    if len(a.next_action) > 200:
        errors.append('next-action: at most 200 characters')
    if len(a.slug) > 60 or not re.fullmatch('[a-z]+(?:-[a-z]+)*', a.slug):
        errors.append('slug: use lowercase words separated by single hyphens, at most 60 characters')
    if not re.fullmatch('[a-z0-9-]+(?:,[a-z0-9-]+)*', a.tags):
        errors.append('tags: expected comma-separated lowercase letters, digits or hyphens')
    if a.confidence not in ('low', 'medium', 'high'):
        errors.append('confidence: expected low, medium or high')
    try:
        a.wait = float(os.getenv('FORGE_SUBMIT_LOCK_WAIT', '60'))
        if not math.isfinite(a.wait) or a.wait < 0:
            raise ValueError
    except ValueError:
        errors.append('FORGE_SUBMIT_LOCK_WAIT: expected nonnegative seconds')


def repository(slug, errors):
    top, directory = run('git', 'rev-parse', '--show-toplevel', '--absolute-git-dir').splitlines()
    if Path(top) != ROOT or not Path(directory).resolve().is_relative_to(ROOT):
        raise ValueError('expected a Git work tree rooted at the script repository')
    if run('git', 'status', '--porcelain', '--untracked-files=no'):
        errors.append('tracked files and index must be clean')
    if not IDEAS.is_dir() or IDEAS.resolve() != IDEAS:
        errors.append('missing or unsafe forge/ideas directory')
    for tier in TIERS:
        folder = ROOT / 'forge' / tier
        if folder.is_dir() and any(p.name.startswith(slug + '-') and not p.is_dir()
                                   for p in folder.iterdir()):
            errors.append(f'slug already used in forge/{tier}')
    run('git', 'ls-files', '--error-unmatch', '--', 'STATUS.md', 'logbook/progress.log',
        'scripts/validate-ids.sh')
    for path in (BOARD, LOG):
        if path.resolve() != path or not path.is_file() or path.stat().st_nlink != 1:
            raise ValueError(f'unsafe target: {path}')
    return Path(directory)


def read_board():
    lines = BOARD.read_bytes().decode('ascii').splitlines(keepends=True)
    headers = [i for i, line in enumerate(lines) if line.rstrip() == HEADER]
    if len(headers) != 1:
        raise ValueError('STATUS.md: expected one pipeline table')
    start = headers[0] + 2
    if start > len(lines) or not re.fullmatch(r'\|(?: *:?-+:? *\|){6}', lines[start-1].rstrip()):
        raise ValueError('STATUS.md: invalid table separator')
    rows = {}
    for line in lines[start:]:
        if not line.startswith('|'):
            break
        cells = line.split('|')
        pid = cells[1].strip()
        if len(cells) != 8 or not re.fullmatch(r'\d{8}T\d{6}Z', pid) or pid in rows:
            raise ValueError(f'STATUS.md: invalid or repeated pipeline: {pid}')
        rows[pid] = line
    return ''.join(lines[:start]), rows, ''.join(lines[start + len(rows):])


def next_event(log):
    highest = 0
    for path in [LOG, *(LOG.parent / 'archive').glob('progress-*.log')]:
        text = log if path == LOG else path.read_bytes().decode('ascii')
        for number in re.findall(r'^## \[ENT-(\d+)\]', text, re.M):
            highest = max(highest, int(number))
    return f'ENT-{highest + 1:03d}'


def acquire(lock, wait):
    deadline = time.monotonic() + wait
    while True:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            left = deadline - time.monotonic()
            if left <= 0:
                raise TimeoutError('timed out waiting for repo-pull.sync.lock')
            time.sleep(min(left, 0.05))


def new_id(rows):
    while True:
        now = time.gmtime()
        pid = time.strftime('%Y%m%dT%H%M%SZ', now)
        pattern = rf'''(^|[[:space:]])(id|pipeline):[[:space:]]*["']?{pid}'''
        if pid not in rows and not run('git', 'grep', '--cached', '-a', '-l', '-E', pattern,
                                      ok=(0, 1)):
            return pid, time.strftime('%Y-%m-%d %H:%M UTC', now)
        time.sleep(1)


def scalar(value):
    # Use plain YAML for ordinary names and paths, quoting ambiguous strings.
    if (re.match(r'[A-Za-z_]', value) and value == value.strip() and ' #' not in value
            and ': ' not in value and not value.endswith(':')
            and value.lower() not in ('true', 'false', 'null', 'yes', 'no', 'on', 'off')):
        return value
    return json.dumps(value)


def publish(a, body, links):
    prefix, rows, suffix = read_board()
    log = LOG.read_bytes().decode('ascii')
    ent = next_event(log)
    pid, stamp = new_id(rows)
    idea = IDEAS / f'{a.slug}-r01.md'
    artifact = idea.relative_to(ROOT).as_posix()
    paths = [artifact, 'STATUS.md', 'logbook/progress.log']
    tags = ', '.join(map(scalar, a.tags.split(',')))
    refs = ''.join(f'\n  - {scalar(ref)}' for ref in (a.link or links)) or ' []'
    content = (f'---\nname: {scalar(a.slug)}\nid: {pid}\ntier: idea\npipeline: {pid}\n'
               f'author: {scalar(a.author)}\ntags: [{tags}]\nlinks:{refs}\n'
               f'confidence: {a.confidence}\n---\n\n' + body)
    original = prefix + ''.join(rows.values()) + suffix
    rows[pid] = f'| {pid} | active | research | {artifact} | {a.next_action} | {stamp} |\n'
    board = prefix
    for key in sorted(rows):
        if not board.endswith('\n'):
            board += '\n'
        board += rows[key]
    board += suffix
    gap = '' if log.endswith(('\n\n', '\r\n\r\n')) else '\n' if log.endswith('\n') else '\n\n'
    event = (f'{gap}## [{ent}] | {stamp} | {a.author} | research | ref: {artifact} | see: {pid}\n'
             f'Pipeline: {pid}\nStage: ideate. Result: PASS.\nArtifact: {pid}.\n')
    if a.origin is not None:
        event += f'Origin: {a.origin}\n'
    name = a.git_name or a.author
    email = a.git_email or re.sub('[^a-z0-9]', '', a.author.lower()) + '@suggi-workspace.dev'

    # Only undo our own changes, in reverse order, while still holding the lock.
    with ExitStack() as undo:
        with idea.open('xb') as f:
            undo.callback(idea.unlink)
            f.write(content.encode('ascii'))
        undo.callback(BOARD.write_bytes, original.encode('ascii'))
        BOARD.write_bytes(board.encode('ascii'))
        with LOG.open('ab') as f:
            undo.callback(LOG.write_bytes, log.encode('ascii'))
            f.write((event + 'Next: research.\n').encode('ascii'))
        # A failed add can still stage a subset. Reset only these index entries.
        undo.callback(run, 'git', 'reset', '-q', 'HEAD', '--', *paths)
        run('git', 'add', '--', *paths)
        run('git', 'diff', '--cached', '--check')
        run('bash', 'scripts/validate-ids.sh')
        if set(run('git', 'diff', '--cached', '--name-only').splitlines()) != set(paths):
            raise RuntimeError('unexpected staged paths')
        run('git', 'commit', '-m', f'idea: {a.slug} (pipeline {pid})', '--only', '--', *paths,
            GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL=email,
            GIT_COMMITTER_NAME=name, GIT_COMMITTER_EMAIL=email)
        undo.pop_all()
    return dict(pipeline=pid, artifact=artifact, ent=ent, commit=run('git', 'rev-parse', '--short', 'HEAD'))


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, message + '\n')


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    for flag in ('author', 'slug', 'tags', 'confidence', 'next-action'):
        parser.add_argument('--' + flag, required=True)
    parser.add_argument('--origin')
    parser.add_argument('--link', action='append', default=[])
    parser.add_argument('--git-name')
    parser.add_argument('--git-email')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('body', type=Path, metavar='BODY.md')
    a = parser.parse_args()
    errors, notes = [], set()
    check_options(a, errors)
    try:
        body = a.body.read_bytes().decode('ascii', 'replace')
        links = check_body(body, errors, notes)
    except (OSError, RuntimeError) as exc:
        errors.append(str(exc))
    try:
        gitdir = repository(a.slug, errors)
        read_board()
        next_event(LOG.read_bytes().decode('ascii'))
    except (OSError, RuntimeError, ValueError) as exc:
        errors.append(str(exc))
    for line in sorted(notes) + errors:
        print(line, file=sys.stderr)
    if errors:
        return 1
    if a.check:
        print('CHECK PASS')
        return 0

    lock = gitdir / 'repo-pull.sync.lock'
    with os.fdopen(os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o666), 'r+') as f:
        acquire(f, a.wait)
        repository(a.slug, errors)
        # A clean checkout can have changed while waiting for the watcher.
        new_notes = set()
        for ref in links:
            if not URL.match(ref):
                check_path(ref, errors, new_notes)
        for line in sorted(new_notes - notes):
            print(line, file=sys.stderr)
        if errors:
            raise RuntimeError('; '.join(errors))
        result = publish(a, body, links)
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, KeyboardInterrupt) as exc:
        sys.exit(' '.join(str(exc).splitlines()) or 'interrupted')
