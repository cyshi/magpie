//go:build cyshi

package update

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestCommunityRelease(t *testing.T) {
	if !community || !githubOnly() || releaseRepo != "cyshi/magpie" ||
		!strings.HasPrefix(ReleasePage("1.2.3"), "https://github.com/cyshi/magpie/releases/") ||
		!Newer("0.1.8129-cyshi.10", "0.1.8129-cyshi.9") {
		t.Fatal("incorrect community update settings")
	}
	r := &Release{Version: "0.1.8129-cyshi.1", Assets: map[string]Asset{AppAsset(): {}}}
	if r.verify() == nil {
		t.Fatal("unsigned update accepted")
	}
	if path := os.Getenv("COMMUNITY_ARTIFACTS"); path != "" {
		read := func(name string) string {
			b, err := os.ReadFile(filepath.Join(path, name))
			if err != nil {
				t.Fatal(err)
			}
			return string(b)
		}
		r.Version = os.Getenv("COMMUNITY_VERSION")
		r.Assets = map[string]Asset{"magpie-darwin-arm64.zip": {}, "magpie-darwin-arm64.dmg": {}}
		r.Signed = &Signed{Sums: read("SHA256SUMS"), Sig: read("SHA256SUMS.sig")}
		if err := r.verify(); err != nil {
			t.Fatal(err)
		}
		r.Signed.Sums += " "
		if r.verify() == nil {
			t.Fatal("tampered manifest accepted")
		}
		r.Signed.Sums = read("SHA256SUMS")
		r.Version += ".1"
		if r.verify() == nil {
			t.Fatal("retagged update accepted")
		}
	}
}
