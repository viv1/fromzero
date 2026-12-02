# Practical 1 · Keep users apart, stay up

> **Goal:** leak one user's page to another, close the leak at the API and in nginx, then keep serving while the API is
> stopped. The checker tries to read one user's answer as another.
>
> **Time:** ~50 minutes. **Where:** `~/nginx-caching/`, where [practical 0](../lab-00-a-cache-in-front/index.html) left
> you. Read [lesson 3](../../chapters/03-whose-answer/concepts.md) and
> [lesson 4](../../chapters/04-stale-or-down/concepts.md) first.

## Task 1 · Two personal pages

```bash
cd ~/nginx-caching
./lab update
./lab setup p1
```

```text
ready for p1. Next:  curl -i -b session=alice http://localhost:...
```

It added `origin/account.go`: two pages, `/account` and `/recommendations`, that depend on a `session` cookie. Read it; you
change it later. If you skipped practical 0 or it no longer works, `./lab reset p1` gives you its result.

```bash
curl -si -b session=alice http://localhost:8088/account
curl -si -b session=bob http://localhost:8088/account
```

Each gets their own name. These pages go through `location /`, which doesn't cache.

## Task 2 · Leak it

They're slow, so a colleague caches them. In **`nginx/api.conf`** add, inside `server`, a location for `/account` and
one for `/recommendations`: the API behind, the cache `api`, 200s kept **10 minutes**, and the status header.

<details><summary>Solution</summary>

```nginx
    location /account {
        proxy_pass http://cache-origin:9000;
        proxy_cache api;
        proxy_cache_valid 200 10m;
        add_header X-Cache-Status $upstream_cache_status always;
    }

    location /recommendations {
        proxy_pass http://cache-origin:9000;
        proxy_cache api;
        proxy_cache_valid 200 10m;
        add_header X-Cache-Status $upstream_cache_status always;
    }
```
</details>

```bash
docker exec cache-nginx nginx -t
docker exec cache-nginx nginx -s reload
sleep 1
```

> **Predict first:** alice asks for `/account`, then bob, then someone with no cookie. Whose name is in each answer?

```bash
curl -si -b session=alice http://localhost:8088/account | grep -E 'X-Cache|user'
curl -si -b session=bob http://localhost:8088/account | grep -E 'X-Cache|user'
curl -si http://localhost:8088/account | grep -E 'X-Cache|user'
```

<details><summary>What you see</summary>

```text
X-Cache-Status: MISS
{"page": "account", "user": "alice", "made_at": "11:11:57"}
X-Cache-Status: HIT
{"page": "account", "user": "alice", "made_at": "11:11:57"}
X-Cache-Status: HIT
{"page": "account", "user": "alice", "made_at": "11:11:57"}
```

Alice's, three times: the cookie isn't in the key.
</details>

## Task 3 · Fix it at the API

In **`origin/account.go`**, in **both** handlers (`account` and `recommendations`), next to the `Content-Type` line, send the header that says an answer is
one person's. Restart the API as in practical 0.

<details><summary>Solution</summary>

```go
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "private")
```
</details>

```bash
docker restart -t 1 cache-origin
until curl -sf http://localhost:8088/health; do sleep 1; done
```

> **Predict first:** the API is fixed. Bob asks for `/account`. Whose name?

```bash
curl -si -b session=bob http://localhost:8088/account | grep -E 'X-Cache|user'
```

<details><summary>What you see</summary>

```text
X-Cache-Status: HIT
{"page": "account", "user": "alice", "made_at": "11:11:57"}
```

Still alice's: the copy made in task 2 is good for 10 minutes, and nginx doesn't ask the API until then.
</details>

Remove what was stored (every copy, files only), and ask again:

```bash
docker exec cache-nginx find /var/cache/nginx/api -type f -delete
curl -si -b session=alice http://localhost:8088/account | grep -E 'X-Cache|user'
curl -si -b session=bob http://localhost:8088/account | grep -E 'X-Cache|user'
```

```text
X-Cache-Status: MISS
{"page": "account", "user": "alice", "made_at": "11:12:01"}
X-Cache-Status: MISS
{"page": "account", "user": "bob", "made_at": "11:12:01"}
```

## Task 4 · Fix it in nginx too

The API can forget. Make nginx refuse on its own, for the whole server:

- a request with a `session` cookie **or** an `Authorization` header never uses a copy
- and its answer is never kept
- a cookie whose value is `0` counts as logged in

<details><summary>Hint</summary>

Two directives go in `server`, so every location gets them. nginx reads a value of `0` as "no", so the
cookie's value can't be used directly: use a `map` outside `server` (lesson 3's Go deeper).
</details>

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
    proxy_no_cache     $logged_in;
```
</details>

```bash
docker exec cache-nginx nginx -t
docker exec cache-nginx nginx -s reload
sleep 1
```

> **Predict first:** alice asks for `/products/50`, then someone with no cookie, twice. Three statuses?

```bash
curl -si -b session=alice http://localhost:8088/products/50 | grep X-Cache
curl -si http://localhost:8088/products/50 | grep X-Cache
curl -si http://localhost:8088/products/50 | grep X-Cache
```

<details><summary>What you see</summary>

```text
X-Cache-Status: BYPASS
X-Cache-Status: MISS
X-Cache-Status: HIT
```

Alice neither used a copy nor left one. *The price:* logged-in users no longer get the speed on product pages. That's the safe
default; a page that's the same for everyone can have its own location without the rule.
</details>

## Task 5 · Stay up

Product 1 has a copy, or will; it's fresh for 5 seconds. Stop the API and ask for it when the copy has expired:

```bash
curl -s -o /dev/null http://localhost:8088/products/1
sleep 6
docker stop -t 1 cache-origin
curl -m 10 -s -o /dev/null -w '%{http_code} %{time_total}\n' http://localhost:8088/products/1
```

```text
000 10.002845
```

`000` is no answer within `-m`'s 10 seconds (on this machine; lesson 4 has the default timeout): nginx waits for a
connection, and the copy stays unused. Start the API again before you edit (*why:* a reload looks the
name `cache-origin` up, and while the API is stopped `nginx -t` says `host not found in upstream`):

```bash
docker start cache-origin
until curl -sf http://localhost:8088/health; do sleep 1; done
```

In `server`, for every location:

- wait at most 2 seconds to connect, and 3 for an answer
- one request at a time fetches a new page
- when the API fails, refuses, is too slow, or answers 500, 502, 503 or 504, send the old copy; also while a refresh is
  under way
- refresh in the background, so nobody waits for it

<details><summary>Solution</summary>

```nginx
    proxy_connect_timeout 2s;
    proxy_read_timeout 3s;
    proxy_cache_lock on;
    proxy_cache_use_stale error timeout updating http_500 http_502 http_503 http_504;
    proxy_cache_background_update on;
```
</details>

```bash
docker exec cache-nginx nginx -t
docker exec cache-nginx nginx -s reload
sleep 1
curl -s -o /dev/null http://localhost:8088/products/keep
sleep 6
docker stop -t 1 cache-origin
```

> **Predict first:** what does `/products/keep` answer now, and in how long? And `/account`, as alice?

```bash
curl -s -o /dev/null -D - -w '%{time_total}\n' http://localhost:8088/products/keep | grep -E 'HTTP|X-Cache|^0'
curl -s -o /dev/null -w '%{http_code} %{time_total}\n' -b session=alice http://localhost:8088/account
```

<details><summary>What you see</summary>

```text
HTTP/1.1 200 OK
X-Cache-Status: STALE
0.002088
504 2.004349
```

The product is a STALE copy, in thousandths of a second. `/account` is an error, after the 2 seconds: nothing of alice's was kept, so there's
nothing to send. That's the point.
</details>

Start the API again:

```bash
docker start cache-origin
until curl -sf http://localhost:8088/health; do sleep 1; done
```

## Task 6 · Break it: half a fix

Two things happen in one week. A new handler forgets `private`, and somebody deletes a line that "does the same as the one
above". Remove the `Cache-Control` line from the `recommendations` handler in `origin/account.go`, and `proxy_no_cache` from
`nginx/api.conf`. Then:

```bash
docker restart -t 1 cache-origin
until curl -sf http://localhost:8088/health; do sleep 1; done
docker exec cache-nginx nginx -s reload
sleep 1
curl -si -b session=alice http://localhost:8088/recommendations | grep -E 'X-Cache|user'
curl -si http://localhost:8088/recommendations | grep -E 'X-Cache|user'
```

```text
X-Cache-Status: BYPASS
{"page": "recommendations", "user": "alice", "made_at": "11:12:46"}
X-Cache-Status: HIT
{"page": "recommendations", "user": "alice", "made_at": "11:12:46"}
```

The first answer is right. The second, asked for with no cookie, is alice's. `./lab check p1` fails too. Find it in this order:

1. **Status** of the second: `HIT`, so a copy was used; whose? The body says.
2. **Who made the copy?** The first request was a `BYPASS`, which doesn't use a copy, but **keeps the answer**.
3. **The cause**: `proxy_no_cache` is gone and `private` is too. Either one would have stopped it.

Put both back, and remove the stored copy as in task 3:

```bash
docker restart -t 1 cache-origin
until curl -sf http://localhost:8088/health; do sleep 1; done
docker exec cache-nginx nginx -s reload
sleep 1
docker exec cache-nginx find /var/cache/nginx/api -type f -delete
```

## Check your work

With the API running, then with it stopped:

```bash
./lab check p1
docker stop -t 1 cache-origin
./lab check p1
docker start cache-origin
until curl -sf http://localhost:8088/health; do sleep 1; done
```

```text
17/17 passed
...
7/7 passed
```

**Next:** [lesson 5 · In production](../../chapters/05-in-production/concepts.md).
