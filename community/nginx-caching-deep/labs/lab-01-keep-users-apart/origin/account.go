// Two answers that are about the person who asks, known by a "session" cookie. (A real session is a long random
// string; here it's simply the user's name, so you can see whose answer you got.)
package main

import (
	"fmt"
	"net/http"
	"time"
)

func user(r *http.Request) string {
	if c, err := r.Cookie("session"); err == nil && c.Value != "" {
		return c.Value
	}
	return "nobody"
}

func account(w http.ResponseWriter, r *http.Request) {
	time.Sleep(500 * time.Millisecond)
	w.Header().Set("Content-Type", "application/json")
	fmt.Fprintf(w, "{\"page\": \"account\", \"user\": %q, \"made_at\": %q}\n", user(r), time.Now().Format("15:04:05"))
}

func recommendations(w http.ResponseWriter, r *http.Request) {
	time.Sleep(500 * time.Millisecond)
	w.Header().Set("Content-Type", "application/json")
	fmt.Fprintf(w, "{\"page\": \"recommendations\", \"user\": %q, \"made_at\": %q}\n", user(r), time.Now().Format("15:04:05"))
}

func init() {
	http.HandleFunc("/account", account)
	http.HandleFunc("/recommendations", recommendations)
}
