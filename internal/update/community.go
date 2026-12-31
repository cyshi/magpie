package update

import (
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"fmt"
	"regexp"
	"strings"
)

// Only community builds select this release identity. Keep upstream builds
// and their fixture tests on their own signature and release channel.
var community bool

func useCommunity() {
	community = true
	releaseRepo = "cyshi/magpie"
	attestRepo = releaseRepo
	attestID.Repo = "https://github.com/" + releaseRepo
	attestID.SAN = "^" + regexp.QuoteMeta(attestID.Repo+"/.github/workflows/community.yml@refs/heads/dev") + "$"
}

// The fork has no access to the official Ed25519 key. Require a Sigstore
// bundle over the complete versioned checksum list, even when offline or
// receiving an update from a peer. No unsigned legacy releases.
func (rel *Release) verifyCommunity() error {
	if rel.Signed == nil || !Released(rel.Version) {
		return errors.New("missing community release signature or version")
	}
	lines := strings.Split(strings.TrimSuffix(rel.Signed.Sums, "\n"), "\n")
	if len(lines) != 3 || lines[0] != "# magpie community "+rel.Version {
		return errors.New("wrong community checksum list or version")
	}
	digest := sha256.Sum256([]byte(rel.Signed.Sums))
	if err := verifyBundle([]byte(rel.Signed.Sig), digest[:]); err != nil {
		return fmt.Errorf("community release provenance: %w", err)
	}
	for i, ext := range []string{"zip", "dmg"} {
		name := "magpie-darwin-arm64." + ext
		hash, file, ok := strings.Cut(lines[i+1], "  ")
		raw, err := hex.DecodeString(hash)
		if !ok || file != name || err != nil || len(raw) != sha256.Size {
			return errors.New("invalid community file list")
		}
		a, exists := rel.Assets[name]
		if !exists {
			continue
		}
		if a.SHA256 != "" && a.SHA256 != hash {
			return errors.New("community checksum mismatch")
		}
		a.SHA256 = hash
		rel.Assets[name] = a
	}
	for name := range rel.Assets {
		if name != "magpie-darwin-arm64.zip" && name != "magpie-darwin-arm64.dmg" {
			return errors.New("unexpected community file")
		}
	}
	if len(rel.Assets) == 0 {
		return errors.New("empty community release")
	}
	return nil
}
