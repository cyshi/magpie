#!/usr/bin/env bash
set -euo pipefail
version=$(cat community/version)
[[ $version =~ ^0\.1\.8129-cyshi\.([1-9][0-9]*)$ ]]
serial=${BASH_REMATCH[1]}
# Asset generators must run on the build host. Cross-compile the app and
# the embedded helper only after the native generators have finished.
make assets-pack
GOARCH=arm64 GOOS=darwin CGO_ENABLED=1 make -o assets-pack app VERSION="$version" TAGS='production cyshi'
app=magpie.app
p=$app/Contents/Info.plist
/usr/libexec/PlistBuddy -c 'Set :CFBundleIdentifier com.cyshi.magpie.community' "$p"
/usr/libexec/PlistBuddy -c 'Set :CFBundleDisplayName Magpie Community' "$p"
/usr/libexec/PlistBuddy -c "Set :CFBundleVersion 8129.$serial.0" "$p"
cp LICENSE "$app/Contents/Resources/LICENSE"
args=()
if [ -f build/darwin/magpie.entitlements ]; then args+=(--entitlements build/darwin/magpie.entitlements); fi
codesign --force --sign - "${args[@]}" "$app"
mkdir dist
zip=dist/magpie-darwin-arm64.zip
dmg=dist/magpie-darwin-arm64.dmg
ditto -c -k --keepParent "$app" "$zip"
tmp=$(mktemp -d)
mkdir "$tmp/image"
ditto "$app" "$tmp/image/Magpie Community.app"
ln -s /Applications "$tmp/image/Applications"
hdiutil create -quiet -format UDZO -volname 'Magpie Community' -srcfolder "$tmp/image" "$dmg"
ditto -x -k "$zip" "$tmp/zip"
hdiutil attach -nobrowse -readonly -mountpoint "$tmp/mount" "$dmg"
trap 'hdiutil detach "$tmp/mount"' EXIT
for copy in "$tmp/zip/magpie.app" "$tmp/mount/Magpie Community.app"; do
  codesign --verify --strict --deep "$copy"
  test "$(lipo "$copy/Contents/MacOS/magpie" -archs)" = arm64
  go version -m "$copy/Contents/MacOS/magpie" > "$tmp/buildinfo"
  grep -E 'tags=.*cyshi' "$tmp/buildinfo"
  python3 community/check.py "$copy" "$version"
done
(cd dist && { echo "# magpie community $version"; shasum -a 256 magpie-darwin-arm64.{zip,dmg}; } > SHA256SUMS)
