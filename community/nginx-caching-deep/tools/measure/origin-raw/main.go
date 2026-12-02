// Like ../origin, but writes the response by hand so the h= headers go out in the
// order given in the query (net/http sorts them). Always Connection: close.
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
		code := 200
		if v := q.Get("code"); v != "" {
			code, _ = strconv.Atoi(v)
		}
		var hdr strings.Builder
		for _, h := range q["h"] {
			if k, v, ok := strings.Cut(h, ":"); ok {
				fmt.Fprintf(&hdr, "%s: %s\r\n", k, v)
			}
		}
		body := fmt.Sprintf("{\"path\": %q, \"answer\": %d, \"made_at\": %q}\n", r.URL.RequestURI(), n, time.Now().Format("15:04:05"))
		if e := q.Get("etag"); e != "" {
			fmt.Fprintf(&hdr, "ETag: \"%s\"\r\n", e)
			if r.Header.Get("If-None-Match") == `"`+e+`"` {
				code, body = 304, ""
			}
		}
		conn, buf, _ := w.(http.Hijacker).Hijack()
		defer conn.Close()
		fmt.Fprintf(buf, "HTTP/1.1 %d %s\r\n%sContent-Type: application/json\r\nContent-Length: %d\r\nConnection: close\r\n\r\n", code, http.StatusText(code), hdr.String(), len(body))
		if r.Method != "HEAD" {
			buf.WriteString(body)
		}
		buf.Flush()
	})
	log.Fatal(http.ListenAndServe(":9000", nil))
}
