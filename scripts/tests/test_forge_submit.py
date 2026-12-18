"""Exercise the CLI in disposable Git repositories, never the live board."""

from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest


SCRIPTS = Path(__file__).resolve().parents[1]
TIERS = 'ideas research evaluations proposals final-reviews discoveries graveyard'
HEADER = """---
name: status
id: 20200101T010101Z
tier: control
author: Link
---
# STATUS.md -- Open Pipelines

| pipeline | state | stage | active-artifact | next-action | updated |
|:--|:--|:--|:--|:--|:--|
"""
FIRST = '| 20200101T010102Z | active | research | forge/ideas/a-r01.md | A. | 2020-01-01 01:01 UTC |\n'
LAST = '| 29990101T010102Z | active | research | forge/ideas/z-r01.md | Z. | 2999-01-01 01:01 UTC |\n'
FOOTER = '\nKeep this text.\n'
LOG = """<!-- progress.log -- append-only Forge stage events.
     Every event is a multiline ENT block. Counters are sequential per file.
     See logbook/protocol.md. -->

## [ENT-001] | 2020-01-01 01:01 UTC | A | research | ref: forge/ideas/a-r01.md | see: 20200101T010102Z
Pipeline: 20200101T010102Z
Stage: ideate. Result: PASS.
Artifact: 20200101T010102Z.
Next: research.

## [ENT-002] | 2999-01-01 01:01 UTC | Z | research | ref: forge/ideas/z-r01.md | see: 29990101T010102Z
Pipeline: 29990101T010102Z
Stage: ideate. Result: PASS.
Artifact: 29990101T010102Z.
Next: research.
"""
BODY = """# A question

## Question and Value
Why now [1]?

## Origin and Prior Work
Compare [2][1].

## Research Plan
Read both.

## Sources
1. `STATUS.md` -- earlier work. [high]
2. Example. See https://example.org/a,
   https://example.org/a and <http://example.org/b>.
   [medium]
"""
IDEA = 'forge/ideas/test-idea-r01.md'
ARGS = ['--author', 'Test Agent-2', '--slug', 'test-idea', '--tags', 'a1,b-c',
        '--confidence', 'medium', '--next-action', 'Compare them.']


class ForgeSubmitTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='forge-submit-')
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name).resolve()
        self.repo = self.cwd / 'forge'
        self.script = self.repo / 'scripts/forge-submit.py'
        self.script.parent.mkdir(parents=True)
        for name in ('forge-submit.py', 'validate-ids.sh'):
            shutil.copyfile(SCRIPTS / name, self.script.parent / name)
        for tier in TIERS.split():
            (self.repo / 'forge' / tier).mkdir(parents=True)
        self.archive = self.repo / 'logbook/archive'
        self.archive.mkdir(parents=True)
        (self.archive / 'progress-2020-01-01.log').write_text('## [ENT-042] | older\n')
        self.board = self.repo / 'STATUS.md'
        self.board.write_text(HEADER + FIRST + LAST + FOOTER)
        self.log = self.repo / 'logbook/progress.log'
        self.log.write_text(LOG)
        self.body = self.cwd / 'body.md'
        self.body.write_text(BODY)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        self.env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
                        FORGE_BRAIN_ROOT=str(self.cwd / 'brain'),
                        FORGE_INVESTING_ROOT=str(self.cwd / 'investing'),
                        FORGE_SUBMIT_LOCK_WAIT='2')
        self.git('init', '-q', '-b', 'main')
        self.commit_fixture()

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.repo, env=self.env, text=True)

    def commit_fixture(self):
        self.git('add', '.')
        self.git('-c', 'user.name=Fixture', '-c', 'user.email=test@example.org',
                 'commit', '-qm', 'fixture')

    def submit(self, *extra, code=0, body=None):
        path = 'body.md' if body is None else '/dev/stdin'
        result = subprocess.run([sys.executable, self.script, *ARGS, *extra, path],
                                cwd=self.cwd, env=self.env, input=body, capture_output=True,
                                timeout=10)
        self.assertEqual(result.returncode, code, result.stderr)
        return result.stdout.decode(), result.stderr.decode()

    def snapshot(self, include_git=True):
        return {p: p.read_bytes() for p in self.repo.rglob('*')
                if p.is_file() and (include_git or '.git' not in p.parts)}

    def refuse(self, *args, body=None):
        before = self.snapshot()
        out, err = self.submit(*args, code=1, body=body)
        self.assertEqual(out, '')
        self.assertTrue(err)
        self.assertNotIn('Traceback', err)
        self.assertEqual(before, self.snapshot())
        return err

    def test_flags(self):
        for flag, values in (
                ('--author', ['', '  ', 'a\nb', '\xe9']),
                ('--slug', ['', 'Upper', 'a--b', '-a', 'a-', 'a_b', '../a', 'a' * 61]),
                ('--tags', ['', ',a', 'a,,b', 'a,', 'a,B', 'a b', 'a_']),
                ('--next-action', ['', 'x|y', 'x\ny', '\xe9', 'x' * 201]),
                ('--origin', ['x|y', 'x\ry', '\xe9']),
                ('--confidence', ['unlikely']), ('--link', ['x\ny', '\xe9'])):
            for value in values:
                with self.subTest(flag=flag, value=value):
                    self.refuse(flag, value)
        self.submit('--check', '--slug', 'a' * 60, '--next-action', 'x' * 200)

    def test_body(self):
        for old, new in (
                ('# A question', '---\nid: 1\n---\n# Title'), ('# A question', '#  '),
                ('## Research Plan', ''), ('Read both.', '  '), ('## Sources', ''),
                ('## Research Plan', '## Checklist\n\n## Research Plan'),
                ('## Sources', '## Research Plan\nMore.\n## Sources'),
                ('[high]', ''), ('[medium]', '[medium] [low]'), ('[medium]', '[HIGH]'),
                ('1. `', '0. `'), ('2. Example.', '3. Example.'), ('2. Example.', '1. Text.'),
                ('   [medium]', '[medium]'), ('[2]', ''), ('[2]', '[2][3]'),
                ('STATUS.md', 'missing.md'), ('STATUS.md', '/etc/hosts'),
                ('`STATUS.md`', '\n   `missing.md`'), ('STATUS.md', 'agentic-brain:/x'),
                ('STATUS.md', '../body.md'), ('Example.', 'Example. See /tmp/draft.'),
                ('Example.', 'Example. See `/abs/path`.'), ('Why', 'Wh\xff')):
            with self.subTest(old=old, new=new):
                self.refuse(body=BODY.replace(old, new).encode('latin1'))
        wrong_order = BODY.replace('Research Plan', 'A').replace('Origin and Prior Work',
                      'Research Plan').replace('## A\n', '## Origin and Prior Work\n')
        self.refuse(body=wrong_order.encode())

    def test_check_reports_all_problems(self):
        err = self.refuse('--check', '--slug', 'A_B', '--tags', ',a', '--next-action', '|',
                          body=BODY.replace('[high]', '').replace('[2]', '[9]').encode())
        for problem in ('slug', 'tags', 'next-action', 'label', 'uncited', '[9]'):
            self.assertIn(problem, err)
        self.assertGreaterEqual(len(err.splitlines()), 6)

    def test_slug_taken_in_each_tier(self):
        for tier in TIERS.split():
            with self.subTest(tier=tier):
                path = self.repo / 'forge' / tier / 'test-idea-evaluation-r02.md'
                path.touch()
                self.assertIn('slug', self.refuse())
                path.unlink()

    def test_grouped_path_and_backticked_url(self):
        grouped = BODY.replace('earlier work.', 'earlier work.\n   - `doc.md` -- related.')
        self.refuse('--check', body=grouped.encode())
        (self.repo / 'doc.md').touch()
        self.submit(body=grouped.replace('Example.', '`https://example.org/c`').encode())
        self.assertIn('  - STATUS.md\n  - doc.md\n  - https://example.org/c\n',
                      (self.repo / IDEA).read_text())

    def test_wrong_root(self):
        (self.repo / '.git').rename(self.repo / 'saved.git')
        self.refuse('--check')
        self.refuse()

    def test_dirty_tracked_files(self):
        self.log.write_text(LOG + 'another edit\n')
        self.assertIn('clean', self.refuse())
        self.git('add', 'logbook/progress.log')
        self.assertIn('clean', self.refuse('--check'))

    def test_cross_repo_paths(self):
        for prefix, root in [('agentic-brain', 'brain'), ('investing-hub', 'investing')]:
            with self.subTest(prefix=prefix):
                body = BODY.replace('STATUS.md', prefix + ':doc.md').encode()
                out, err = self.submit('--check', body=body)
                self.assertEqual(out, 'CHECK PASS\n')
                self.assertIn('skip', err.lower())
                self.refuse(body=body.replace(b'doc.md', b'/absolute'))
                (self.cwd / root).mkdir()
                self.refuse(body=body)
                (self.cwd / root / 'doc.md').touch()
                self.assertEqual(self.submit('--check', body=body), ('CHECK PASS\n', ''))

    def test_check_read_only(self):
        before = self.snapshot()
        self.assertEqual(self.submit('--check'), ('CHECK PASS\n', ''))
        self.assertEqual(before, self.snapshot())

    def test_submit(self):
        before = self.git('rev-parse', 'HEAD').strip()
        (self.repo / 'unrelated').touch()
        out, err = self.submit('--origin', 'Direct request.')
        self.assertEqual(err, '')
        self.assertEqual(len(out.splitlines()), 1)
        result = json.loads(out)
        pid = result['pipeline']
        stamp = datetime.strptime(pid, '%Y%m%dT%H%M%SZ').strftime('%Y-%m-%d %H:%M UTC')
        self.assertEqual(result, dict(pipeline=pid, artifact=IDEA, ent='ENT-043',
                                     commit=self.git('rev-parse', '--short', 'HEAD').strip()))
        expected = f"""---
name: test-idea
id: {pid}
tier: idea
pipeline: {pid}
author: Test Agent-2
tags: [a1, b-c]
links:
  - STATUS.md
  - https://example.org/a
  - http://example.org/b
confidence: medium
---

"""
        self.assertEqual((self.repo / IDEA).read_bytes(), (expected + BODY).encode())
        row = f'| {pid} | active | research | {IDEA} | Compare them. | {stamp} |\n'
        self.assertEqual(self.board.read_bytes(), (HEADER + FIRST + row + LAST + FOOTER).encode())
        event = f"""
## [ENT-043] | {stamp} | Test Agent-2 | research | ref: {IDEA} | see: {pid}
Pipeline: {pid}
Stage: ideate. Result: PASS.
Artifact: {pid}.
Origin: Direct request.
Next: research.
"""
        self.assertEqual(self.log.read_bytes(), (LOG + event).encode())
        self.assertEqual(self.git('rev-parse', 'HEAD^').strip(), before)
        self.assertCountEqual(self.git('diff', '--name-only', 'HEAD^', 'HEAD').splitlines(),
                              [IDEA, 'STATUS.md', 'logbook/progress.log'])
        identity = 'Test Agent-2 <testagent2@suggi-workspace.dev>'
        self.assertEqual(self.git('log', '-1', '--format=%an <%ae>%n%cn <%ce>%n%s'),
                         f'{identity}\n{identity}\nidea: test-idea (pipeline {pid})\n')
        self.assertEqual(self.git('status', '--porcelain'), '?? unrelated\n')

    def test_derived_paths_and_urls_in_order(self):
        body = BODY.replace('STATUS.md', 'agentic-brain:topic.md').replace(
            'Example.', '`logbook/progress.log` -- Compare')
        out, err = self.submit(body=body.encode())
        self.assertIn('skip', err.lower())
        self.assertEqual(json.loads(out)['artifact'], IDEA)
        self.assertIn('links:\n  - agentic-brain:topic.md\n  - logbook/progress.log\n'
                      '  - https://example.org/a\n  - http://example.org/b\nconfidence:',
                      (self.repo / IDEA).read_text())

    def test_unterminated_row_remains_intact(self):
        self.board.write_text(HEADER + FIRST + LAST.rstrip())
        self.commit_fixture()
        self.submit()
        self.assertTrue(self.board.read_bytes().endswith(LAST.rstrip().encode()))

    def test_explicit_links_identity_and_empty_board(self):
        self.board.write_text(HEADER)
        self.log.write_text(LOG + '\n')
        (self.archive / 'progress-2020-02-01.log').write_text('## [ENT-999] | older\n')
        self.commit_fixture()
        self.submit('--link', 'http://example.org/b', '--link', 'STATUS.md',
                    '--git-name', 'Another', '--git-email', 'one@example.org',
                    body=BODY.rstrip().encode())
        data = (self.repo / IDEA).read_bytes()
        self.assertIn(b'links:\n  - http://example.org/b\n  - STATUS.md\nconfidence:', data)
        self.assertTrue(data.endswith(BODY.rstrip().encode()))
        self.assertIn(LOG + '\n## [ENT-1000]', self.log.read_text())
        self.assertNotIn('Origin:', self.log.read_text())
        self.assertIn(IDEA, self.board.read_text())
        self.assertEqual(self.git('log', '-1', '--format=%an %ae %cn %ce'),
                         'Another one@example.org Another one@example.org\n')
        self.assertEqual(self.git('status', '--porcelain'), '')

    def test_id_collision_retries_with_fresh_clock(self):
        import runpy
        from unittest.mock import call, patch

        (self.repo / 'other.txt').write_text('pipeline: 20200102T020202Z\n')
        self.commit_fixture()
        cli = runpy.run_path(str(self.script))
        _, rows, _ = cli['read_board']()
        # Tracked id, STATUS-only row, tracked pipeline outside Markdown, then free.
        ids = ['20200101T010101Z', '20200101T010102Z', '20200102T020202Z', '20200103T030303Z']
        clock = [time.strptime(pid, '%Y%m%dT%H%M%SZ') for pid in ids]
        with patch('time.gmtime', side_effect=clock), patch('time.sleep') as wait:
            self.assertEqual(cli['new_id'](rows), (ids[-1], '2020-01-03 03:03 UTC'))
            self.assertEqual(wait.call_args_list, [call(1)] * 3)

    def test_lock_timeout(self):
        self.env['FORGE_SUBMIT_LOCK_WAIT'] = '0.2'
        with (self.repo / '.git/repo-pull.sync.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            start = time.monotonic()
            self.assertIn('lock', self.refuse())
            self.assertGreaterEqual(time.monotonic() - start, 0.2)

    def assert_rolled_back(self, reason):
        before = self.snapshot(include_git=False)
        head = self.git('rev-parse', 'HEAD')
        out, err = self.submit(code=1)
        self.assertEqual(out, '')
        self.assertEqual(len(err.splitlines()), 1)
        self.assertIn(reason, err)
        self.assertEqual(before, self.snapshot(include_git=False))
        self.assertEqual(self.git('rev-parse', 'HEAD'), head)
        self.assertEqual(self.git('status', '--porcelain'), '')

    def test_partial_git_add_rollback(self):
        # Git can stage the other paths even when an ignored path makes add fail.
        (self.repo / '.gitignore').write_text(IDEA + '\n')
        self.commit_fixture()
        self.assert_rolled_back('git add')

    def test_validator_rollback(self):
        (self.repo / 'duplicate.md').write_text('---\nid: 20200101T010101Z\n---\n')
        self.commit_fixture()
        self.assert_rolled_back('DUPLICATE ID')

    def test_diff_check_rollback(self):
        self.body.write_text(BODY.replace('Read both.', 'Read both.  '))
        self.assert_rolled_back('diff')

    def test_commit_rollback(self):
        hook = self.repo / '.git/hooks/pre-commit'
        hook.write_text('#!/bin/sh\nexit 1\n')
        hook.chmod(0o755)
        self.assert_rolled_back('commit')


if __name__ == '__main__':
    unittest.main()
