# Practical 0 · A cache in front of a slow API

> **Goal:** nginx keeping copies of a slow API's answers: you write the config, find a copy on disk by its key, let
> the API set the lifetime, then make caching stop with one header and find out why.
>
> **Time:** ~40 minutes. **Where:** your own computer: files in `~/nginx-caching/`, commands in a terminal in that
> folder. Needs Docker. Read [lesson 1](../../chapters/01-the-same-answer/concepts.md) and
> [lesson 2](../../chapters/02-what-nginx-keeps/concepts.md) first.

## Task 1 · Get the lab

```bash
mkdir -p ~/nginx-caching
cd ~/nginx-caching
curl -fo lab http://localhost:8800/nginx-caching-deep/tools/lab
chmod +x lab
./lab setup p0
```

The first run downloads Go and compiles the API: one to two minutes on the Pi this was written on. It ends with:

```text
ready for p0. Next:  curl http://localhost:...
```

<details><summary>What setup did</summary>

It fetched three files (yours to edit: `origin/main.go`, `origin/go.mod`, `nginx/api.conf`) and started two containers
on their own Docker network:

| Container | What it runs |
|---|---|
| `cache-origin` | `go run .` on your `origin/` folder: the slow API, port 9000 inside the network. Its compiled files are kept in a volume, so a restart after an edit takes seconds |
| `cache-nginx` | nginx 1.30.8, with your `nginx/` folder as its config folder, published on port 8088 of this computer only |

nginx finds the API by its name, `cache-origin`. Run setup again whenever you like: it keeps what you have.
`./lab reset p0` starts over: it removes the containers and moves your `origin/` and `nginx/` folders into
`before-reset-<date>/`. If port 8088 is taken, setup says so and gives you the way to use another:
then use that port in the commands here.
</details>

Ask the API through nginx, twice:

```bash
curl http://localhost:8088/products/1
curl http://localhost:8088/products/1
```

`answer` goes up by one each time, and each takes half a second: no cache yet. Look at `origin/main.go` and
`nginx/api.conf`: a short Go program and a config that only passes requests on.

## Task 2 · Write the cache

Edit **`nginx/api.conf`**:

- a cache in `/var/cache/nginx/api`, two folder levels (1 and 2 characters), a 10 MB memory zone named `api`,
  copies dropped after 10 minutes unasked for, at most 100 MB, temporary files in the cache folder itself
- requests for paths that start with `/products/` go to the API **and** use that cache; everything else (such as
  `/health`) goes to the API without it
- answers with code 200 are kept 60 seconds when the API says nothing
- every answer to a `/products/` request, whatever its code, has a header `X-Cache-Status` holding nginx's cache status

<details><summary>Hint</summary>

`proxy_cache_path` goes outside `server`; the rest goes in a new `location /products/ { ... }` that repeats
`proxy_pass` and adds `proxy_cache`, `proxy_cache_valid` and `add_header ... always`. *Why `always`:* without it,
`add_header` skips error answers.
</details>

<details><summary>Solution</summary>

```nginx
proxy_cache_path /var/cache/nginx/api levels=1:2 keys_zone=api:10m
                 inactive=10m max_size=100m use_temp_path=off;

server {
    listen 80;

    location / {
        proxy_pass http://cache-origin:9000;
    }

    location /products/ {
        proxy_pass http://cache-origin:9000;
        proxy_cache api;
        proxy_cache_valid 200 60s;
        add_header X-Cache-Status $upstream_cache_status always;
    }
}
```
</details>

Check the config, then have nginx load it:

```bash
docker exec cache-nginx nginx -t
docker exec cache-nginx nginx -s reload
sleep 1
```

```text
nginx: the configuration file /etc/nginx/nginx.conf syntax is ok
nginx: configuration file /etc/nginx/nginx.conf test is successful
2026/11/30 10:18:42 [notice] 30#30: signal process started
```

The last line is the reload (your date and numbers differ). Every reload prints one; it isn't an error, but it
isn't proof either: nginx refuses a reload that changes an existing cache's path or `levels=`, keeps the old config
and says so only in `docker logs --tail 3 cache-nginx` (`[emerg]`). For those, `docker restart cache-nginx`.
*Why `-t` first:* a reload with a broken config keeps the old one running. *Why `sleep 1`:* a reload happens in the
background, so a request sent at once may still be answered by the old config.

> **Predict first:** you ask for `/products/1` twice. What are the two statuses, and are the two `answer` numbers the
> same?

```bash
curl -si http://localhost:8088/products/1
curl -si http://localhost:8088/products/1
```

<details><summary>What you see</summary>

```text
X-Cache-Status: MISS

{"path": "/products/1", "answer": 3, "made_at": "10:18:43"}
...
X-Cache-Status: HIT

{"path": "/products/1", "answer": 3, "made_at": "10:18:43"}
```

MISS, then HIT, with the same answer number and time. The number includes Task 1's two requests; yours differ from
these, but match each other.
</details>

Compare the time, for a product nginx hasn't seen:

```bash
curl -s -o /dev/null -w '%{time_total}\n' http://localhost:8088/products/2
curl -s -o /dev/null -w '%{time_total}\n' http://localhost:8088/products/2
```

About half a second, then a few thousandths.

## Task 3 · Find the copy

The copy of `/products/1` is a file in the container. Its name is the MD5 of its key.

> **Predict first:** what is the key for `/products/1`? (Lesson 2 shows how nginx builds it.)

```bash
printf '%s' 'http://cache-origin:9000/products/1' | md5sum
docker exec cache-nginx find /var/cache/nginx/api -type f
```

```text
dee4de6c7d9ae53f9c66151f7590c71f  -
/var/cache/nginx/api/f/71/dee4de6c7d9ae53f9c66151f7590c71f
```

The MD5 and a file name match (you also see the file for product 2). Read it:

```bash
docker exec cache-nginx strings /var/cache/nginx/api/f/71/dee4de6c7d9ae53f9c66151f7590c71f
```

```text
KEY: http://cache-origin:9000/products/1
HTTP/1.1 200 OK
Content-Type: application/json
...
{"path": "/products/1", "answer": 3, "made_at": "10:18:43"}
```

The body is your MISS from task 2: the same answer number and time.

If the file is already gone, ask for `/products/1` again and repeat: copies unasked for during 10 minutes are removed.

## Task 4 · Let the API decide

The API knows how long its answers are good. Make it say so: in **`origin/main.go`**, add a `Cache-Control` header of
`max-age=5` to the product answer, next to the `Content-Type` one.

<details><summary>Solution</summary>

```go
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "max-age=5")
```
</details>

Then restart the API and wait for it:

```bash
docker restart cache-origin
until curl -sf http://localhost:8088/health; do sleep 1; done
```

*Why the loop:* `go run` compiles your edit first; nginx answers `502` until the API listens again. If `ok` never
appears, `docker logs --tail 5 cache-origin` shows the compiler's error.

> **Predict first:** your config says 60 seconds, the API says 5. You ask for `/products/30`, again, and once more
> after 6 seconds. What are the three statuses?

```bash
curl -si http://localhost:8088/products/30 | grep X-Cache
curl -si http://localhost:8088/products/30 | grep X-Cache
sleep 6
curl -si http://localhost:8088/products/30 | grep X-Cache
```

<details><summary>What you see</summary>

```text
X-Cache-Status: MISS
X-Cache-Status: HIT
X-Cache-Status: EXPIRED
```

After 6 seconds it's EXPIRED: the header's 5 seconds beat `proxy_cache_valid`'s 60.
</details>

## Task 5 · Break it: a cookie

A colleague adds a visit counter to the API. In `origin/main.go`, after the `Cache-Control` line, add:

```go
	http.SetCookie(w, &http.Cookie{Name: "visit", Value: "1"})
```

Restart the API, as in task 4, and ask for a product nginx hasn't seen:

```bash
docker restart cache-origin
until curl -sf http://localhost:8088/health; do sleep 1; done
curl -si http://localhost:8088/products/40
curl -si http://localhost:8088/products/40
```

Both are `MISS`, and `answer` goes up by one (the count started again with the API). Nothing failed. The product page still works, half a second slower,
and nginx's log says only that the requests were answered. Run the checker:

```bash
./lab check p0
```

```text
  FAIL the second request is a HIT with the same answer
...
  FAIL the origin sends no Set-Cookie with a product
```

Find it without the checker, in this order:

1. **Status**: is it `MISS` (nginx tried to cache) or no header at all (this location doesn't cache)?
2. **Headers**: `curl -si` again. Compare them with lesson 2's list of what stops nginx from keeping an answer.
3. **The cause**: `Set-Cookie: visit=1`. A cookie usually belongs to one person, so nginx won't give it to anyone else.

Remove the cookie line from `origin/main.go` (the fix belongs at the API: a product page has no reason to set one) and
restart the API as before. Keep the `max-age=5`.

## Check your work

```bash
./lab check p0
```

```text
17/17 passed
```

<details>
<summary><b>Go deeper: why not tell nginx to ignore the cookie</b></summary>

`proxy_ignore_headers Set-Cookie` makes nginx keep the answer anyway, cookie included: the **first visitor's
cookie** is then stored and sent to everyone who gets the copy. Lesson 3 shows that leak and when ignoring a header is
safe.
</details>

**Next:** [lesson 3 · Whose answer is it?](../../chapters/03-whose-answer/concepts.md).
