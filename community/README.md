# Magpie Community for Apple Silicon

The dev branch starts at yetone/magpie v0.1.8129. Main is the upstream mirror. Never merge it wholesale into dev. The fork keeps the original data folder. Back it up and quit other Magpie versions before installing. The DMG uses a distinct app name and bundle ID. The updater ZIP keeps magpie.app inside to match the staging code. Ad hoc signing provides no Apple publisher identity or notarization.

## Updates

Only builds with the cyshi tag use this channel. The app checks cyshi/magpie GitHub Releases for Latest on all channels. It requires a Sigstore build provenance bundle in SHA256SUMS.sig for the versioned SHA256SUMS, pinned to this repository's community.yml on dev, and verifies downloaded file hashes and the app signature. This replaces the official signing key for these builds. An invalid or missing proof prevents the update. Official builds keep the original key and endpoint. Community versions use 0.1.8129-cyshi.N with a strictly increasing N.

## Releases

A cloud review writes only community/review.json. Read plan.py for the machine checks. Every commit in since..through belongs to fixes, pending (F or R), or ignored (documentation only). Preserve all pending entries. An approved feature requires separate human-directed development and a manual version change. The workflow fast-forwards main, builds a detached candidate with selected fixes and advances dev only after tests, package checks, provenance verification and draft validation. No fixes means no release. A failed run blocks the next review until resolved.

For a deliberate dev release, update notes.md and increment version in a single commit without touching review.json. Inspect the Actions summary and public updater check. Keep repository write access limited. Never add Apple identities, developer credentials or user configuration to this repo.
