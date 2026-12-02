package main

import (
	"fmt"
	"log"
	"net/http"
	"os"
	"strings"
	"sync/atomic"
	"time"
)

var made atomic.Int64

func exists(path string) bool {
	_, err := os.Stat(path)
	return err == nil
}

// user: the session cookie, or the name after "Bearer " in Authorization, or nobody.
func user(r *http.Request) string {
	if c, err := r.Cookie("session"); err == nil && c.Value != "" {
		return c.Value
	}
	if name, ok := strings.CutPrefix(r.Header.Get("Authorization"), "Bearer "); ok {
		return name
	}
	return "nobody"
}

// answer does the slow work, then sends one JSON object. cacheControl is sent when it isn't empty.
func answer(w http.ResponseWriter, r *http.Request, cacheControl string) {
	time.Sleep(300 * time.Millisecond)
	if exists("/tmp/slow") {
		time.Sleep(10 * time.Second)
	}
	w.Header().Set("Content-Type", "application/json")
	if cacheControl != "" {
		w.Header().Set("Cache-Control", cacheControl)
	}
	fmt.Fprintf(w, "{\"path\": %q, \"host\": %q, \"user\": %q, \"answer\": %d}\n",
		r.URL.RequestURI(), r.Host, user(r), made.Add(1))
}

func main() {
	http.HandleFunc("/health", func(w http.ResponseWriter, r *http.Request) { fmt.Fprintln(w, "ok") })
	http.HandleFunc("/products/", func(w http.ResponseWriter, r *http.Request) { answer(w, r, "max-age=2") })
	http.HandleFunc("/feed", func(w http.ResponseWriter, r *http.Request) { answer(w, r, "") })
	http.HandleFunc("/account", func(w http.ResponseWriter, r *http.Request) { answer(w, r, "private") })
	http.HandleFunc("/reports/", func(w http.ResponseWriter, r *http.Request) {
		if exists("/tmp/fail") {
			http.Error(w, "broken", http.StatusInternalServerError)
			return
		}
		answer(w, r, "max-age=2")
	})
	log.Fatal(http.ListenAndServe(":9000", nil))
}
