"""Turn one contiguous, reviewed range into an immutable release candidate."""
import json
import os
from pathlib import Path
import re
import subprocess

base = '790d04d449f7fb30598293bee334dac619cd0e28'
sha = os.environ['GITHUB_SHA']
before = os.environ['BEFORE']
receipt = 'community/review.json'
version = Path('community/version')
notes = Path('community/notes.md')


def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def ancestor(a, b):
    return subprocess.call(['git', 'merge-base', '--is-ancestor', a, b]) == 0


def safe_fix(k):
    require(len(git('rev-list', '-1', '--parents', k).split()) == 2, 'No merge commits')
    subject = git('show', '-s', '--format=%s', k)
    require(re.search(r'\b(fix(es|ed)?|correct|prevent|avoid|restore|regression)\b', subject, re.I)
            and not re.search(r'\b(feat|feature|add|new|support|introduce)\b', subject, re.I), 'Manual review: ' + subject)
    paths = git('diff', '--no-renames', '--name-only', k + '^', k).splitlines()
    require(0 < len(paths) <= 8, 'Review size')
    for p in paths:
        require(re.fullmatch(r'internal/(gui/assets/[\w.-]+\.css|(gui|tui)/[\w.-]+\.go)', p)
                and not re.search(r'auth|agent|proxy|secret|token|key|http|net|gateway|socket|file|path|shell|command|plugin|exec|update|telemet|sync|db|storage|migrat|security|privacy|permission|session|account|server|config|settings|provider|login|import|export|web|bridge|terminal|push', p, re.I),
                'Manual review: ' + p)
        require(git('ls-tree', k, '--', p).startswith('100644 blob ')
                and git('ls-tree', k + '^', '--', p).startswith('100644 blob '), 'Existing files only')
    stats = git('diff', '--numstat', k + '^', k).splitlines()
    require(sum(int(v) for line in stats for v in line.split()[:2]) <= 160, 'Large patch')
    lines = '\n'.join(l for l in git('diff', '-U0', k + '^', k).splitlines() if l.startswith(('+', '-')))
    require(not re.search(r'(?i)(https?:|url\(|@import|//go:|unsafe|os\.|exec\.|net\.|http\.|sql\.|syscall|password|auth|token|telemetry|cookie|credential)', lines),
            'Sensitive patch')


def prepare():
    require(git('rev-parse', 'origin/dev') == sha, 'Superseded run')
    v = version.read_text().strip()
    require(re.fullmatch(r'0\.1\.8129-cyshi\.[1-9]\d*', v), 'Unexpected community version')
    changes = git('diff', '--name-only', before, sha).splitlines()
    control = {'.github/workflows/community.yml', 'community/checklive/main.go',
               'community/plan.py', 'community/publish.py', 'community/README.md',
               'internal/update/community_test.go'}
    if changes and set(changes) <= control:
        last = git('rev-parse', 'refs/tags/v' + v + '^{commit}')
        require(ancestor(last, sha) and set(git('diff', '--name-only', last, sha).splitlines())
                <= control | {receipt}, 'Public check requires the released updater')
        with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
            print('version=' + v, file=out)
            print('live_only=true', file=out)
        return
    for_review = changes == [receipt]
    data = json.loads(Path(receipt).read_text())
    build = True
    if for_review:
        require(git('rev-list', '--parents', '-1', sha).split() == [sha, before], 'One manifest commit only')
        prior = json.loads(git('show', before + ':' + receipt))
        old, new = data['since'], data['through']
        require(set(data) == {'since', 'through', 'fixes', 'pending', 'ignored'}, 'Review fields')
        require(old == prior['through'] and re.fullmatch('[0-9a-f]{40}', new) and old != new, 'Non-contiguous range')
        git('fetch', '--no-tags', 'https://github.com/yetone/magpie.git', 'refs/heads/main')
        require(ancestor(base, old) and ancestor(old, new) and ancestor(new, 'FETCH_HEAD'), 'Not upstream')
        main = git('rev-parse', 'origin/main')
        require(ancestor(main, 'FETCH_HEAD'), 'Diverged main')
        commits = git('rev-list', '--topo-order', '--reverse', old + '..' + new).splitlines()
        require(0 < len(commits) <= 300, 'Split the review')
        fixes, pending, ignored = (data[k] for k in ('fixes', 'pending', 'ignored'))
        require(all(isinstance(x, dict) for x in (fixes, pending, ignored)), 'Expected maps')
        require(all(pending.get(k) == v for k, v in prior['pending'].items()), 'Lost held item')
        held = set(pending) - set(prior['pending'])
        require(set(commits) == set(fixes) | held | set(ignored)
                and len(commits) == len(fixes) + len(held) + len(ignored), 'Missing or duplicate classification')
        require(all(x in ('R', 'F') for x in pending.values()) and all(x == 'D' for x in ignored.values()), 'Bad classification')
        for k in ignored:
            require(all(p.startswith(('docs/', 'site/')) or p.endswith('.md')
                        for p in git('diff', '--name-only', k + '^', k).splitlines()), 'Not documentation')
        require(len(fixes) <= 8, 'Too many fixes')
        build = bool(fixes)
        if build:
            last = git('rev-parse', 'refs/tags/v' + v + '^{commit}')
            require(ancestor(last, sha) and set(git('diff', '--name-only', last, sha).splitlines()) <= control | {receipt},
                    'Unreleased development changes')
            summary = []
            for k in commits:
                if k not in fixes:
                    continue
                safe_fix(k)
                require(re.fullmatch(r'[\u4e00-\u9fffA-Za-z0-9 ，。]{3,120}', fixes[k]), 'Invalid release note')
                require(not ancestor(k, sha) and not git('log', '-1', '--format=%H', '--fixed-strings',
                        '--grep=(cherry picked from commit ' + k + ')', sha), 'Already merged')
                git('cherry-pick', '-x', k)
                summary.append('- ' + fixes[k] + ' (' + k[:10] + ')')
            v = v.rsplit('.', 1)[0] + '.' + str(int(v.rsplit('.', 1)[1]) + 1)
            version.write_text(v + '\n')
            notes.write_text('\n'.join(summary) + '\n')
            git('add', str(version), str(notes))
            git('commit', '-m', 'release: Magpie Community ' + v)
        if main != new and ancestor(main, new):
            require(not git('diff', '--name-only', main, new, '--', '.github/workflows'), 'Review workflows before advancing main')
            git('push', 'origin', new + ':refs/heads/main')
        else:
            require(ancestor(new, main), 'Diverged upstream')
    else:
        require(receipt not in changes or (before == base and data == {
            'since': base, 'through': base, 'fixes': {}, 'ignored': {}, 'pending': {}}), 'Do not mix a review with code changes')
        require(str(version) in changes and git('rev-list', '--parents', '-1', sha).split() == [sha, before],
                'Manual releases require an explicit version commit')
        require(ancestor(base, sha), 'Wrong branch lineage')
    if build:
        candidate = git('rev-parse', 'HEAD')
        Path('plan').mkdir()
        Path('plan/notes.md').write_text(notes.read_text())
        if candidate != sha:
            git('branch', 'reviewed', candidate)
            git('bundle', 'create', 'plan/source.bundle', 'refs/heads/reviewed', '^' + sha)
        with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
            print('candidate=' + candidate, file=out)
            print('version=' + v, file=out)


if __name__ == '__main__':
    prepare()
