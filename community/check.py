"""Require the complete expected file list in each distributed app."""
import plistlib
import subprocess
import sys
from pathlib import Path

app = Path(sys.argv[1])
root = app / 'Contents'
sig = subprocess.check_output(['codesign', '-dvv', app], stderr=subprocess.STDOUT, text=True)
if 'Signature=adhoc' not in sig or 'Authority=' in sig:
    raise SystemExit('Unexpected signing identity')
info = plistlib.loads((root / 'Info.plist').read_bytes())
if (info['CFBundleIdentifier'], info['CFBundleShortVersionString'], info['CFBundleExecutable']) != (
        'com.cyshi.magpie.community', sys.argv[2], 'magpie'):
    raise SystemExit('Unexpected app identity')
expected = {'Info.plist', 'MacOS/magpie', '_CodeSignature/CodeResources',
            'Resources/Assets.car', 'Resources/magpie.icns',
            'Resources/LICENSE', 'Resources/THIRD_PARTY_NOTICES'}
files = set()
for f in root.rglob('*'):
    if f.is_symlink():
        raise SystemExit('Unexpected symlink')
    if f.is_file():
        name = str(f.relative_to(root))
        if f.stat().st_size < 1 or f.read_bytes() != (Path('magpie.app/Contents') / name).read_bytes():
            raise SystemExit('Changed package contents: ' + name)
        files.add(name)
if files != expected:
    raise SystemExit('File list mismatch: ' + str(files ^ expected))
print('Verified Apple Silicon bundle, ad hoc identity, licenses and file list:', app.name)
