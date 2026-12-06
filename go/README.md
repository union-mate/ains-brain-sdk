# AINS Brain — Go SDK

Official zero-dependency Go client for the AINS Brain long-term memory API.

## Install

```bash
go get github.com/union-mate/ains-brain-sdk/go@v0.1.0-beta.1
```

## Quickstart

```go
package main

import (
	"context"
	"fmt"
	"log"
	"os"

	ainsbrain "github.com/union-mate/ains-brain-sdk/go"
)

func main() {
	ctx := context.Background()
	brain, err := ainsbrain.New(os.Getenv("AINS_BRAIN_API_KEY"))
	if err != nil {
		log.Fatal(err)
	}

	// Store raw text (automatic Idempotency-Key + retries)
	res, err := brain.Retain(ctx, ainsbrain.RetainRequest{
		UserID: "user-1",
		Text:   "We moved to 88 George St, Sydney 2000 last week.",
	})
	if err != nil {
		log.Fatal(err)
	}
	if res.IsPending() {
		st, err := brain.WaitForRequest(ctx, res.RequestID, 0, 0)
		if err != nil {
			log.Fatal(err)
		}
		fmt.Println("settled:", st.Status)
	}

	// Recall current facts (add AsOf for any past RFC 3339 date)
	rec, err := brain.Recall(ctx, ainsbrain.RecallRequest{
		UserID: "user-1",
		Query:  "Where should we ship this order?",
	})
	if err != nil {
		log.Fatal(err)
	}
	for _, f := range rec.Facts {
		fmt.Printf("%s: %s (%s)\n", f.ID, f.Fact, f.SourceText)
	}
}
```
