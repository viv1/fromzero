# 2 · What nginx keeps, and for how long

> **In one sentence:** nginx turns each request into a key, keeps the answer for that key in a file, and lets the
> origin's headers, or its own config, say how long the file may be used.

<iframe class="stage" src="anim-path.html" style="width:100%;height:640px;border:0" loading="lazy"></iframe>
<script src="../_shared/embed.js"></script>

## The problem it solves

Lesson 1's cache kept a copy for "a while". Three questions decide whether you can trust it: **which** requests share a
copy, **where** is it, and **how long** is it good? Get the first wrong and one page replaces another; the third, and
people see old prices.

## Which: the key

The **cache key** is a string that names a copy. Two requests with the same key share one; nginx builds it from the
request. The default is the address of the origin plus the path and query string exactly as asked. For
`/a?x=1` with `proxy_pass http://cache-origin:9000;` it is:

```text
http://cache-origin:9000/a?x=1
```

| Requests | Same copy? |
|---|---|
| `/a?x=1&y=2` and `/a?y=2&x=1` | no: argument order counts |
| `/a?x=1` and `/A?x=1` | no: case counts |
| `/a?x=1` with `Host: other` | yes: the host isn't in this key (the address in `proxy_pass` is) |
| `HEAD /a` then `GET /a` | yes: nginx asks the origin with GET, and keeps the body |
| `POST /a` | never kept: each POST went to the origin |

## Where: a file, named by the key's MD5

`proxy_cache_path` says where the copies go:

```nginx
proxy_cache_path /var/cache/nginx/api levels=1:2 keys_zone=api:10m
                 inactive=10m max_size=100m use_temp_path=off;
```

| Part | Meaning |
|---|---|
| `/var/cache/nginx/api` | the folder |
| `levels=1:2` | two levels of subfolders, so no folder holds too many files |
| `keys_zone=api:10m` | a 10 MB **shared memory zone** named `api`: the list of keys, shared by nginx's workers |
| `inactive=10m` | drop a copy nobody has asked for in 10 minutes, fresh or not |
| `max_size=100m` | limit on disk use; when it's reached the least recently used go first |
| `use_temp_path=off` | write the copy in the cache folder, then rename it into place |

The **file name** is the MD5 of the key, a 32-digit fingerprint. The last digits name the subfolders: `1:2` means one
digit, then two.

```bash
printf '%s' 'http://cache-origin:9000/a?x=1' | md5sum
docker exec <nginx container> find /var/cache/nginx/api -type f
```

```text
8b63375d38d407710621f0d4052d345a  -
/var/cache/nginx/api/a/45/8b63375d38d407710621f0d4052d345a
```

`8b63...345a` ends in `a`, then `45`. Inside the file, after a binary header, are the key, the origin's headers and the
body:

```text
KEY: http://cache-origin:9000/a?x=1
HTTP/1.1 200 OK
Content-Type: application/json
Content-Length: 56
Connection: close
{"path": "/a?x=1", "answer": 87, "made_at": "09:53:49"}
```

The memory zone holds only the keys and counts; the answers are on disk. So copies survive a restart of nginx: after one, the first
request for a stored URL was a HIT. Delete a file by hand and the next request is a MISS, and nothing is logged.

## How long: who decides

The origin can say how long a copy is good, in several headers. If it says nothing, nginx's own
`proxy_cache_valid` applies. When more than one speaks, the first in this list that does wins:

| Rank | Who | Example |
|---|---|---|
| 1 | `X-Accel-Expires` header, written for nginx only | `X-Accel-Expires: 30` |
| 2 | `Cache-Control: s-maxage`, then `max-age` | `Cache-Control: max-age=30` |
| 3 | `Expires` header, a date | `Expires: Mon, 30 Nov 2026 09:51:36 GMT` |
| 4 | `proxy_cache_valid` in nginx's config | `proxy_cache_valid 200 60s;` |

Tested here with lifetimes of 2 s and 30 s: `X-Accel-Expires` against `Cache-Control`, `Cache-Control` against
`Expires`, `s-maxage` against `max-age`, and headers against `proxy_cache_valid`. The order of the headers made no
difference.

nginx removes `X-Accel-Expires` from the answer it sends on, so browsers never see it. `Cache-Control` and `Expires`
pass through.

`proxy_cache_valid` applies to answers with the codes you name: `proxy_cache_valid 200 60s` kept a 200 and not a 404;
`proxy_cache_valid any 10s` kept both. With no `proxy_cache_valid` and no headers from the origin, nginx kept nothing.

## What stops nginx from keeping an answer

Any one of these made it `MISS` on every request in a test, with `proxy_cache_valid 200 60s` set:

| Origin sends | Note |
|---|---|
| `Cache-Control: no-store`, `private`, `no-cache` or `max-age=0` | any of the four |
| `X-Accel-Expires: 0` | |
| `Expires` in the past | |
| `Set-Cookie` | even with `max-age=30` beside it: a cookie is usually one person's |
| `Vary: *` | other values of `Vary` change the key (lesson 3) |

**nginx doesn't warn you.** The only sign is `MISS` every time, which is why you want the status in a header (or a
log). `X-Accel-Expires: 30` with `Cache-Control: private` **is** kept: rank 1 wins, even over "private". Lesson 3
returns to that.

## Every status

`$upstream_cache_status` is a variable with the result for a request. You choose what to do with it:

```nginx
add_header X-Cache-Status $upstream_cache_status always;
```

| Value | What happened |
|---|---|
| `MISS` | no copy: asked the origin |
| `HIT` | a fresh copy was sent |
| `EXPIRED` | the copy was stale: asked the origin |
| `REVALIDATED` | the copy was stale and the origin said it's still good (lesson 4) |
| `UPDATING` | the copy was stale, and is being refreshed by another request: sent the stale one (lesson 4) |
| `STALE` | a stale copy was sent: the origin failed, or a background update is under way (lesson 4) |
| `BYPASS` | a rule in your config said not to use the copy (lesson 3) |
| empty | no cache for this request, such as a POST or a location without `proxy_cache` (an access log prints `-`) |

`proxy_cache` is what turns the cache on in a location; `proxy_cache_path` only defines it.

## Try it on your computer

**[Practical 0 · A cache in front of a slow API](../../labs/lab-00-a-cache-in-front/index.html)**: write this cache,
find your copy on disk, and make it stop working with one header.

<details>
<summary><b>Go deeper: where the key string comes from, and a trap</b></summary>

`proxy_cache_key` sets the key. Documentation gives the default as `$scheme$proxy_host$request_uri`, "close to" that
([docs](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_cache_key)). The code builds it from the
origin's address with its scheme, as the file above shows:
`http://cache-origin:9000/...`, not `httpcache-origin:9000/...` (that string's MD5 matched no file).

The trap: when `proxy_pass` ends in a URI, nginx rewrites the path before it makes the key. In a test, `/v200/a` and
`/any/a`, both with `proxy_pass http://cache-origin:9000/;`, became `/a` and **shared one copy**. When two
locations shouldn't share copies, give each its own `proxy_cache_key`.
</details>

<details>
<summary><b>Go deeper: the zone, the loader and the inactive timer</b></summary>

nginx's documentation says a 1 MB zone holds about 8,000 keys; the zone holds keys, not answers, so a
`keys_zone=api:10m` covers about 80,000 ([docs](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_cache_path)).

The **cache loader** process starts 60 seconds after nginx does
([source](https://github.com/nginx/nginx/blob/release-1.30.8/src/os/unix/ngx_process_cycle.c)) and reads the folder
into the zone; `cache loader process exited` then appears in the log. Until it has run, a request still finds its file: the first
request right after a restart was a HIT.

The **cache manager** process removes what `inactive` and `max_size` say. With `inactive=3s`, a file nobody asked for was still
on disk at 6 s and gone at 7 s in one run here, not at 3: the manager works in passes.

`inactive` counts from the last request, and it wins over freshness: a copy fresh for an hour is removed after 10
minutes without a request.
</details>

## Common misunderstandings

- **"`proxy_cache_valid 60s` covers every status."** Without a code it covers 200, 301 and 302 (nginx's documentation);
  a 404 was not kept in a test.
- **"`inactive` is how long a copy lives."** It's how long one lives *unasked for*. Freshness is the headers' job.

## Check yourself

<details><summary>1. Your config says <code>proxy_cache_valid 200 10m</code>. The origin sends <code>Cache-Control: max-age=5</code>. How long is a copy fresh?</summary>
5 seconds: an origin header beats proxy_cache_valid. To make nginx's setting win, remove the header at the origin or
tell nginx to ignore it (lesson 3 says when that is dangerous).
</details>

<details><summary>2. After you deploy, every URL is a MISS, even ones asked many times. Name three causes to check, and where.</summary>
The origin now sends a header that stops caching (Set-Cookie, private, no-store): look at the answer with curl -si.
proxy_cache is missing in the location that matches, so the status header is empty, not MISS. Or the key differs each
time, for example a random argument in the URL: look at the KEY line in the files.
</details>

<details><summary>3. Two people ask for <code>/products?page=2&sort=price</code> and <code>/products?sort=price&page=2</code>. How many answers does the origin build?</summary>
Two: argument order is part of the key, and the two addresses aren't the same string, even though they mean the same
thing to your API.
</details>

**Next:** [Practical 0 · A cache in front of a slow API](../../labs/lab-00-a-cache-in-front/index.html), then
[lesson 3 · Whose answer is it?](../03-whose-answer/concepts.md).
