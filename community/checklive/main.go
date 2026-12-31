// Command checklive verifies the public version, provenance and asset URLs outside the offline unit suite.
package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/yetone/magpie/internal/update"
)

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Minute)
	defer cancel()
	rel, err := update.Latest(ctx)
	if err != nil {
		log.Fatal(err)
	}
	want := os.Getenv("COMMUNITY_LIVE")
	if rel.Version != want || rel.URL != "https://github.com/cyshi/magpie/releases/tag/v"+want {
		log.Fatalf("unexpected release %q (%s)", rel.Version, rel.URL)
	}
	for _, ext := range []string{"zip", "dmg"} {
		name := "magpie-darwin-arm64." + ext
		a := rel.Assets[name]
		if len(a.SHA256) != 64 || a.URL != "https://github.com/cyshi/magpie/releases/download/v"+want+"/"+name {
			log.Fatal("unverified asset: ", name)
		}
		fmt.Println(name, a.SHA256)
	}
	fmt.Println("Authenticated", rel.URL)
}
