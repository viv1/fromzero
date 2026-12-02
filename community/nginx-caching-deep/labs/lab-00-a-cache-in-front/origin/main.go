// A slow API: every answer takes half a second to compute.
// Nothing here knows about caching. You add headers to it in the practical.
package main

import (
	"fmt"
	"log"
	"net/http"
	"sync/atomic"
	"time"
)

var made atomic.Int64 // how many answers this process has computed

func products(w http.ResponseWriter, r *http.Request) {
	time.Sleep(500 * time.Millisecond) // the slow work: a database query, a report, a model
	n := made.Add(1)
	log.Printf("answer %d: %s %s", n, r.Method, r.URL.RequestURI())

	w.Header().Set("Content-Type", "application/json")
	fmt.Fprintf(w, "{\"path\": %q, \"answer\": %d, \"made_at\": %q}\n",
		r.URL.RequestURI(), n, time.Now().Format("15:04:05"))
}

func main() {
	http.HandleFunc("/products/", products)
	http.HandleFunc("/health", func(w http.ResponseWriter, r *http.Request) { fmt.Fprintln(w, "ok") })
	log.Println("listening on :9000")
	log.Fatal(http.ListenAndServe(":9000", nil))
}
