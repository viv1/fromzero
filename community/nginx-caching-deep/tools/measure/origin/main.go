package main

import (
	"fmt"
	"log"
	"net/http"
	"strconv"
	"strings"
	"sync/atomic"
	"time"
)

var made atomic.Int64

func main() {
	http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		q := r.URL.Query()
		ms := 500
		if v := q.Get("ms"); v != "" {
			ms, _ = strconv.Atoi(v)
		}
		time.Sleep(time.Duration(ms) * time.Millisecond)
		n := made.Add(1)
		log.Printf("answer %d: %s %s inm=%q", n, r.Method, r.URL.RequestURI(), r.Header.Get("If-None-Match"))
		for _, h := range q["h"] {
			if k, v, ok := strings.Cut(h, ":"); ok {
				w.Header().Add(k, v)
			}
		}
		if e := q.Get("etag"); e != "" {
			w.Header().Set("ETag", `"`+e+`"`)
			if r.Header.Get("If-None-Match") == `"`+e+`"` {
				w.WriteHeader(304)
				return
			}
		}
		code := 200
		if v := q.Get("code"); v != "" {
			code, _ = strconv.Atoi(v)
		}
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(code)
		fmt.Fprintf(w, "{\"path\": %q, \"answer\": %d, \"made_at\": %q}\n", r.URL.RequestURI(), n, time.Now().Format("15:04:05"))
	})
	log.Fatal(http.ListenAndServe(":9000", nil))
}
