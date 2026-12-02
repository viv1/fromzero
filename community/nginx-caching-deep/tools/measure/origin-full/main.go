// The origin for lessons 3-5's measurements: says who it thinks is asking, sends the headers a request names, and
// can be switched at run time to fail or slow down (/ctl, called inside the container, never through nginx).
//
//	query: ms=N (work, default 500)  code=N  h=Name:Value (repeatable)  etag=X  size=N (bytes of padding)
//	       cheap=1 (look at If-None-Match before the slow work)
//	/ctl?code=500&ms=3000   every later answer has that code and takes that long; /ctl alone: back to normal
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

var made, forceCode, forceMS atomic.Int64

func num(s string, d int) int {
	if n, err := strconv.Atoi(s); err == nil {
		return n
	}
	return d
}

func main() {
	http.HandleFunc("/health", func(w http.ResponseWriter, r *http.Request) { fmt.Fprintln(w, "ok") })
	http.HandleFunc("/ctl", func(w http.ResponseWriter, r *http.Request) {
		forceCode.Store(int64(num(r.URL.Query().Get("code"), 0)))
		forceMS.Store(int64(num(r.URL.Query().Get("ms"), 0)))
		fmt.Fprintf(w, "code %d ms %d\n", forceCode.Load(), forceMS.Load())
	})
	http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		q := r.URL.Query()
		for _, h := range q["h"] {
			if k, v, ok := strings.Cut(h, ":"); ok {
				w.Header().Add(k, v)
			}
		}
		w.Header().Set("Content-Type", "application/json")
		etag, inm := "", r.Header.Get("If-None-Match")
		if q.Get("etag") != "" {
			etag = `"` + q.Get("etag") + `"`
			w.Header().Set("ETag", etag)
		}
		same := etag != "" && inm == etag
		if same && q.Get("cheap") == "1" {
			log.Printf("304 at once: %s %s inm=%q", r.Method, r.URL.RequestURI(), inm)
			w.WriteHeader(304)
			return
		}
		ms := num(q.Get("ms"), 500)
		if n := forceMS.Load(); n > 0 {
			ms = int(n)
		}
		time.Sleep(time.Duration(ms) * time.Millisecond)
		n := made.Add(1)
		code := num(q.Get("code"), 200)
		if c := forceCode.Load(); c > 0 {
			code = int(c)
		}
		user := "nobody"
		if c, err := r.Cookie("session"); err == nil {
			user = c.Value
		} else if a, ok := strings.CutPrefix(r.Header.Get("Authorization"), "Bearer "); ok {
			user = a
		}
		log.Printf("answer %d: %d %s %s user=%s host=%s inm=%q", n, code, r.Method, r.URL.RequestURI(), user, r.Host, inm)
		if same {
			w.WriteHeader(304)
			return
		}
		w.WriteHeader(code)
		fmt.Fprintf(w, "{\"user\": %q, \"host\": %q, \"lang\": %q, \"answer\": %d, \"made_at\": %q}\n%s",
			user, r.Host, r.Header.Get("Accept-Language"), n, time.Now().Format("15:04:05"), strings.Repeat("x", num(q.Get("size"), 0)))
	})
	log.Fatal(http.ListenAndServe(":9000", nil))
}
