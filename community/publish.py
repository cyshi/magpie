"""Publish only the files the verifier approved for this dev candidate."""
import hashlib
import json
import os
from pathlib import Path
import subprocess


def run(*args):
    return subprocess.check_output(args, text=True).strip()


def check(ok, reason):
    if not ok:
        raise SystemExit(reason)


repo = 'cyshi/magpie'
v = os.environ['VERSION']
tag = 'v' + v
sha = os.environ['GITHUB_SHA']
head = os.environ['CANDIDATE']
root = Path('dist')


def api(path):
    return json.loads(run('gh', 'api', 'repos/' + repo + '/' + path))


if head != sha:
    run('git', 'fetch', 'plan/source.bundle', 'refs/heads/reviewed')
    check(run('git', 'rev-parse', 'FETCH_HEAD') == head, 'Candidate mismatch')
    run('git', 'merge-base', '--is-ancestor', sha, head)
check(run('git', 'show', head + ':community/version') == v, 'Version mismatch')
names = ['magpie-darwin-arm64.zip', 'magpie-darwin-arm64.dmg', 'SHA256SUMS', 'SHA256SUMS.sig']
check({p.name for p in root.iterdir()} == set(names), 'Unexpected files')
digests = {n: 'sha256:' + hashlib.sha256((root / n).read_bytes()).hexdigest() for n in names}
expected = '# magpie community ' + v + '\n' + ''.join(digests[n][7:] + '  ' + n + '\n' for n in names[:2])
check((root / names[2]).read_text() == expected, 'Wrong digests')
body = run('git', 'show', head + ':community/notes.md') + '\n\n'
body += 'Apple Silicon · 临时签名，未经 Apple 公证。安装前请备份配置并退出其他 Magpie 版本。'
body += '\n\n[Source and license](https://github.com/cyshi/magpie/tree/' + head + ')'
live = api('commits/dev')['sha']
check(live in (sha, head), 'Dev moved')
releases = api('releases')
existing = [r for r in releases if r['tag_name'] == tag]
prior = [r for r in releases if not r['draft'] and not r['prerelease']]
if prior:
    last = api('releases/latest')['tag_name']
    check(last.startswith('v0.1.8129-cyshi.') and int(last.split('.')[-1]) < int(tag.split('.')[-1]), 'Version must increase')
    run('git', 'merge-base', '--is-ancestor', 'refs/tags/' + last + '^{commit}', sha)
else:
    check(tag == 'v0.1.8129-cyshi.1', 'Missing previous release')
check(not api('git/matching-refs/tags/' + tag), 'Unexpected existing tag')
if not existing:
    run('gh', 'release', 'create', tag, '--draft', '--repo', repo, '--target', head,
        '--title', 'Magpie Community ' + v + ' · macOS arm64', '--notes', body, *[str(root / n) for n in names])
draft, = [r for r in api('releases') if r['tag_name'] == tag]
check(draft['draft'] and not draft['prerelease'] and draft['target_commitish'] == head
      and draft['body'].replace('\r\n', '\n').strip() == body.strip(), 'Wrong draft')
check({x['name']: x['digest'] for x in draft['assets']} == digests, 'Remote assets changed')
if live != head:
    run('git', 'push', 'origin', head + ':refs/heads/dev')
check(api('commits/dev')['sha'] == head, 'Dev moved')
run('gh', 'release', 'edit', tag, '--repo', repo, '--draft=false', '--latest')
check(api('releases/latest')['tag_name'] == tag and api('git/ref/tags/' + tag)['object']['sha'] == head, 'Wrong public release')
for n in names:
    run('curl', '-fsSLI', '--retry', '4', '--retry-all-errors', '--max-time', '60',
        'https://github.com/' + repo + '/releases/latest/download/' + n)
print('Published https://github.com/' + repo + '/releases/tag/' + tag)
