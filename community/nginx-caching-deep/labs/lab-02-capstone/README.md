# Practical 2 · Capstone: a safe, fast front for an API

> **Goal:** from an empty folder, a Go API and an nginx in front of it that answers fast, keeps users apart, survives a
> broken, slow or dead API, and lets you replace one copy. The checker attacks it.
>
> **Time:** ~90 minutes. **Where:** a new folder, `~/nginx-caching/capstone/`. Read
> [lesson 5](../../chapters/05-in-production/concepts.md) first; practicals 0 and 1 are the warm-up.

```bash
cd ~/nginx-caching
./lab update
mkdir -p capstone/origin capstone/nginx
cd capstone
```

You create everything: there is no `./lab setup p2`. `docker stop cache-nginx cache-origin` frees the memory of the
earlier practicals.

## Task 1 · The API

In `origin/`, a Go module named `shop` (Go 1.27, standard library only) listening on port 9000. `/health` answers `ok`,
at once. The rest take 300 ms and send JSON with `path` (path and query), `host` (the request's Host), `user`, and
`answer` (one counter for the whole program):

| Path | Caching header | Special |
|---|---|---|
| `/products/...` | `max-age=2` | |
| `/feed` | none | |
| `/account` | `private` | |
| `/reports/...` | `max-age=2` | a 500 at once while the file `/tmp/fail` exists |

- `user` is the `session` cookie's value, or else the name after `Bearer ` in `Authorization`, or else `nobody`
- while the file `/tmp/slow` exists, every JSON answer takes 10 seconds more

*Why the files:* a switch you can reach with `docker exec`, to break the API on purpose.

<details><summary>Hint</summary>

One function does the slow work and writes the JSON, with the caching header as a parameter. Five
`http.HandleFunc` lines call it. `r.URL.RequestURI()` is the path with the query.
</details>

<details><summary>Solution</summary>

`origin/go.mod`:

<!-- lint-ok: a file the reader writes, not output -->
```text
module shop

go 1.27
```

`origin/main.go`:

```go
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
```
</details>

Start it, on a network of its own:

```bash
docker network create --label fromzero.course=nginx-caching-deep shop-net
docker run -d --name shop-api --label fromzero.course=nginx-caching-deep --network shop-net \
  -v "$PWD/origin:/src" -w /src golang:1.27.4-alpine go run .
until docker exec shop-api wget -qO- http://127.0.0.1:9000/health 2>/dev/null; do sleep 1; done
```

It compiles first (one to two minutes on the Pi this was written on), then prints `ok`. Nothing after a few minutes? `docker logs shop-api`
has the compiler's error: fix it, then `docker start shop-api`. *Why the label:* `./lab reset p2` removes only containers
with it.

## Task 2 · nginx

`nginx/api.conf`, and a container `shop-nginx` from `nginx:1.30.8-alpine`, with that folder as `/etc/nginx/conf.d`,
on port 8089 of this computer only, network `shop-net`, same label. Requirements:

- a cache in `/var/cache/nginx/shop`, zone `shop` of 10 MB, 100 MB at most, copies dropped after an hour unasked for
- everything is cached, except `/health`
- a 200 is kept 1 second when the API says nothing; no other code is kept
- two hosts never share a copy, and the API sees the host the visitor asked for
- every answer except `/health`'s has `X-Cache-Status`, errors included
- a log `/var/log/nginx/cache.log` with the request, the status, `cache=` and the API's time

<details><summary>Hint</summary>

Set the cache once, in `server`; `/health` gets a location with `proxy_cache off`. The key needs `$host`
([lesson 3](../../chapters/03-whose-answer/concepts.md)).
</details>

<details><summary>Solution</summary>

```nginx
proxy_cache_path /var/cache/nginx/shop levels=1:2 keys_zone=shop:10m
                 inactive=1h max_size=100m use_temp_path=off;

log_format cache '$request_method $uri status=$status cache=$upstream_cache_status '
                 'time=$request_time origin=$upstream_response_time';

server {
    listen 80;
    access_log /var/log/nginx/cache.log cache;

    proxy_set_header Host $host;

    proxy_cache shop;
    proxy_cache_key "$scheme://$host$request_uri";
    proxy_cache_valid 200 1s;

    add_header X-Cache-Status $upstream_cache_status always;

    location / {
        proxy_pass http://shop-api:9000;
    }

    location = /health {
        proxy_cache off;
        proxy_pass http://shop-api:9000;
    }
}
```

```bash
docker run -d --name shop-nginx --label fromzero.course=nginx-caching-deep --network shop-net \
  -p 127.0.0.1:8089:80 -v "$PWD/nginx:/etc/nginx/conf.d:ro" nginx:1.30.8-alpine
```
</details>

Port taken? Use another, here and in the checker, from `~/nginx-caching`: `SHOP_PORT=8099 ./lab check p2`. Ask twice:

```bash
curl -si http://localhost:8089/products/1 | grep -E 'X-Cache|path'
curl -si http://localhost:8089/products/1 | grep -E 'X-Cache|path'
```

```text
X-Cache-Status: MISS
{"path": "/products/1", "host": "localhost", "user": "nobody", "answer": 1}
X-Cache-Status: HIT
{"path": "/products/1", "host": "localhost", "user": "nobody", "answer": 1}
```

Each edit from here on ends with:

```bash
docker exec shop-nginx nginx -t
docker exec shop-nginx nginx -s reload
sleep 1
```

## Task 3 · Keep users apart

A request with a `session` cookie (even `0`) or an `Authorization` header never uses a copy and never leaves one.

<details><summary>Solution</summary>

Outside `server`:

```nginx
map "$cookie_session$http_authorization" $logged_in {
    ""      "";
    default yes;
}
```

In `server`:

```nginx
    proxy_cache_bypass $logged_in;
    proxy_no_cache $logged_in;
```
</details>

## Task 4 · Hold the load, and stay up

- 50 requests at once for a new page make the API compute one answer
- with a copy, a visitor waits for nothing: not a refresh, a 500, a hang, nor a dead API
- without one, the error comes within 5 seconds

<details><summary>Solution</summary>

In `server`:

```nginx
    proxy_connect_timeout 2s;
    proxy_read_timeout 3s;
    proxy_cache_lock on;
    proxy_cache_lock_timeout 1s;
    proxy_cache_use_stale error timeout updating http_500 http_502 http_503 http_504;
    proxy_cache_background_update on;
```

*Why the last timeout:* those waiting for a new page wait for the lock first, then ask the API themselves. Ten at once on a new
page, with the API hanging: all 504, the slowest after 8.0 s with the default lock timeout (5 s), and after 4.0 s with 1 s, in
three runs of each.
</details>

> **Predict first:** 50 requests at once, for a product nobody has asked for. How many different answers?

```bash
seq 50 | xargs -P 50 -I{} curl -s http://localhost:8089/products/load | sort | uniq -c
```

<details><summary>What you see</summary>

```text
     50 {"path": "/products/load", "host": "localhost", "user": "nobody", "answer": 2}
```

One answer, 50 times. Your `answer` number differs (it restarts with the API); the count of lines shouldn't.
</details>

## Task 5 · Replace one copy

A request with the header `X-Refresh: open-sesame` asks the API, and its answer replaces the copy. Any other value changes
nothing.

<details><summary>Hint</summary>

`proxy_cache_bypass` takes several values, and any that isn't empty or `0` counts. A second `map` turns the right
secret into `yes`. Logged-in users' answers must still not be kept.
</details>

<details><summary>Solution</summary>

Outside `server`:

```nginx
map $http_x_refresh $refresh {
    default       "";
    "open-sesame" yes;
}
```

In `server`, in place of the `proxy_cache_bypass` line:

```nginx
    proxy_cache_bypass $logged_in $refresh;
```
</details>

```bash
U=http://localhost:8089/products/9
curl -si $U | grep -E 'X-Cache|path'
curl -si -H 'X-Refresh: guess' $U | grep -E 'X-Cache|path'
curl -si -H 'X-Refresh: open-sesame' $U | grep -E 'X-Cache|path'
curl -si $U | grep -E 'X-Cache|path'
```

```text
X-Cache-Status: MISS
{"path": "/products/9", "host": "localhost", "user": "nobody", "answer": 3}
X-Cache-Status: HIT
{"path": "/products/9", "host": "localhost", "user": "nobody", "answer": 3}
X-Cache-Status: BYPASS
{"path": "/products/9", "host": "localhost", "user": "nobody", "answer": 4}
X-Cache-Status: HIT
{"path": "/products/9", "host": "localhost", "user": "nobody", "answer": 4}
```

## Task 6 · Break it: one location too clever

`/account` is slow, so a colleague adds a location for it, inside `server`:

```nginx
    location = /account {
        proxy_ignore_headers Cache-Control;
        proxy_cache_valid 200 10s;
        proxy_no_cache $arg_fresh;
        proxy_pass http://shop-api:9000;
    }
```

Add it, reload, and ask as alice, then with no cookie:

```bash
curl -si -b session=alice http://localhost:8089/account | grep -E 'X-Cache|path'
curl -si http://localhost:8089/account | grep -E 'X-Cache|path'
```

```text
X-Cache-Status: BYPASS
{"path": "/account", "host": "localhost", "user": "alice", "answer": 5}
X-Cache-Status: HIT
{"path": "/account", "host": "localhost", "user": "alice", "answer": 5}
```

The numbers differ on your machine; the names and the repeated number don't. The second visitor is alice, to nginx. Find it in this order:

1. **The second status** is HIT, so a copy was used. **Whose**: the body says.
2. **Who kept it?** The BYPASS before it. A bypassed answer is kept unless `proxy_no_cache` says no
   ([lesson 3](../../chapters/03-whose-answer/concepts.md)).
3. **Why didn't it say no?** This location has a `proxy_no_cache` of its own, which **replaces** the server's
   `$logged_in`. And `proxy_ignore_headers` threw away the API's `private`.

Remove the location and reload.

> **Predict first:** the config is right again, and the copy was good for 10 seconds. Half a minute later, with no
> cookie: whose name?

```bash
sleep 30
curl -si http://localhost:8089/account | grep -E 'X-Cache|path'
sleep 5
curl -si http://localhost:8089/account | grep -E 'X-Cache|path'
```

```text
X-Cache-Status: STALE
{"path": "/account", "host": "localhost", "user": "alice", "answer": 5}
X-Cache-Status: STALE
{"path": "/account", "host": "localhost", "user": "alice", "answer": 5}
```

Still alice, as `STALE`. The fix stopped new copies, not this one. In a test, 13 requests in a row over 48 seconds (after the
10 ended) were all STALE with alice's name, in three runs, and the API computed a new answer each time: that answer says
`private`, so nginx doesn't keep it, and the old copy stays.

Without `proxy_cache_background_update` the next visitor got
`EXPIRED` and their own answer. The refresh header doesn't help either: it gets you a right answer, but that answer isn't
kept, so the next visitor is alice again.

Remove the copy, as in practical 1:

```bash
docker exec shop-nginx find /var/cache/nginx/shop -type f -delete
curl -si http://localhost:8089/account | grep -E 'X-Cache|path'
```

```text
X-Cache-Status: MISS
{"path": "/account", "host": "localhost", "user": "nobody", "answer": 8}
```

*After a leak: fix the config, then delete the copies.*

## Check your work

The checker sends load, makes the API fail, hang and die (it creates `/tmp/fail` and `/tmp/slow` in `shop-api`, and
stops and starts that container; your files aren't touched), and tries to read one user's answer as another. It took
38.7 s on the Pi this was written on, in one run:

```bash
cd ~/nginx-caching
./lab check p2
```

```text
42/42 passed
```

A `FAIL` names the task. Want a clean start? `./lab reset p2` removes the labelled containers and moves `capstone/` into
`before-reset-<date>/`.

**Done.** The three files you wrote are a front for a real API: change the address in `proxy_pass`, then the lifetimes
([lesson 5](../../chapters/05-in-production/concepts.md)).
