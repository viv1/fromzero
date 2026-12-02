# 4 · When the copy goes stale, or the origin goes down

> **In one sentence:** when a copy is old, let one request fetch the new one while the others get the old one, and when
> the origin fails, keep sending the old one.

<iframe class="stage" src="anim-stale.html" style="width:100%;height:640px;border:0" loading="lazy"></iframe>
<script src="../_shared/embed.js"></script>

## The problem it solves

The cache hides the API from most requests, until a popular copy expires. In that moment fifty people ask at once, nginx
has nothing fresh, and all fifty go to the API that the cache was protecting. And when the API is down, a copy that
expired a second ago is in nginx's folder, and people get an error page instead.

**A stale copy is usually better than a slow one or none.**

## Fifty at once, no copy yet

Fifty requests at the same moment, for a URL nothing has been stored for, an API that needs half a second, three runs:

| Config | Answers the API computed | Statuses |
|---|---|---|
| the cache alone | 50 | 50 MISS |
| plus `proxy_cache_lock on` | 1 | 1 MISS, 49 HIT |

`proxy_cache_lock on` lets one request go to the API; the others for the same key wait for the copy it makes. The slowest
request took 0.5 to 1.0 seconds in these runs, against about 0.6 without the lock: a waiting request looks for the copy
every half second at most ([source](https://github.com/nginx/nginx/blob/release-1.30.8/src/http/ngx_http_file_cache.c)).

## Fifty at once, an expired copy

Here the lock **doesn't help**:

| Config | Answers the API computed, for the 50 | Statuses |
|---|---|---|
| the cache alone | 50 | 50 EXPIRED |
| plus `proxy_cache_lock on` | 50 | 50 EXPIRED |
| plus `proxy_cache_use_stale updating` | 1 | 1 EXPIRED, 49 UPDATING |
| plus `proxy_cache_background_update on` as well | 1 | 1 STALE, 48 UPDATING, 1 HIT |

(Three runs each, the same counts; which are UPDATING or HIT may differ.) The lock is for a copy that doesn't exist. For one that has expired,
`proxy_cache_use_stale updating` says: while one request refreshes it, send the others the stale copy.

Who is that one? Without `background_update`, the first person after the expiry: their request waits for the API. With
it, nginx sends them the stale copy too, and refreshes on its own:

| | First request after expiry | Next, 1 s later |
|---|---|---|
| the cache alone | EXPIRED, 0.504 s | HIT |
| `updating` | EXPIRED, 0.505 s | HIT |
| `updating` + background update | STALE, 0.002 s | HIT |

(One run.) The price: that visitor gets an old answer, and if the refresh's answer can't be kept (`private`), so do all
after them (practical 2).

## The origin fails

`proxy_cache_use_stale` takes the failures for which a stale copy is fine:

| Word | Covers |
|---|---|
| `error` | the connection failed, or broke |
| `timeout` | no connection or no answer within the time allowed |
| `http_500`, `http_502`, `http_503`, `http_504` | the API answered with that code |
| `updating` | a refresh is under way (above) |

Which word you need depends on **how** it fails:

| The API | `error` only | `error timeout` |
|---|---|---|
| process dead, container alive: connection refused | 200 STALE, at once | 200 STALE, at once |
| `docker stop`: nothing answers | 504 EXPIRED, after 2 s | 200 STALE, after 2 s |
| too slow: 5 s, `proxy_read_timeout 2s` | 504 EXPIRED, after 2 s | 200 STALE, after 2 s |

The 2 seconds are timeouts this config sets (`proxy_connect_timeout 2s`, `proxy_read_timeout 2s`). Both are **60 seconds**
by default ([docs](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_connect_timeout)). With the default,
`docker stop` made one request wait 38.6 seconds here, in one run (yours may differ). Set both.

An API that answers `500` isn't an error for nginx: with `error timeout`, the 500 went to the client. With
`http_500` added, the old 200 went instead. A 404 went through as it was.

Two things stale serving can't do. A URL that was **never kept** was a 502 or 504. And the copy must still be on disk: with
`inactive=5s`, one asked for every 2 seconds stayed `STALE` for 20 s, and one left alone for 15 s was gone, so a 502.

## The whole set

```nginx
proxy_connect_timeout 2s;
proxy_read_timeout 2s;
proxy_cache_lock on;
proxy_cache_use_stale error timeout updating http_500 http_502 http_503 http_504;
proxy_cache_background_update on;
```

With `docker stop` and an expired copy, the next three requests, a second apart, were STALE, UPDATING, STALE, each in a few
thousandths of a second, in three runs (the order isn't something to match): the refresh that fails happens in the background, so nobody waits for the timeout.

A stress test: 20 requests a second for 30 seconds, while the API answered `500` from 8 s, was dead from 16 s and came back
at 24 s. All 600 requests were 200, and the API computed 20 answers (one run).

## Asking without downloading: revalidation

When a copy expires, the API may compute the same answer again. An **ETag** is the API's label for a version of an answer,
such as `"v1"`. With `proxy_cache_revalidate on`, nginx sends that label back in `If-None-Match`. If the API says
`304 Not Modified`, the copy is good for another lifetime:

```text
code=200 status=REVALIDATED time=0.003008
```

This helps only as much as the API's check is cheap. The line above is an API that compares the label before the work;
when it did the work first, REVALIDATED took 0.504 s, as slow as EXPIRED. Only sending the body is saved.

Browsers do the same to nginx: one that sends `If-None-Match: "v1"` gets a 304 from the copy, and the API isn't
asked.

## Try it on your computer

**[Practical 1 · Keep users apart, stay up](../../labs/lab-01-keep-users-apart/index.html)**: leak an account page, close
it, then stop the API and keep serving.

<details>
<summary><b>Go deeper: how long the lock waits</b></summary>

`proxy_cache_lock_timeout` (5 s by default) is how long a waiting request waits; then it goes to the API itself, and its
answer isn't kept. `proxy_cache_lock_age` (5 s by default) is how long the first one gets before another is let through
([docs](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_cache_lock_timeout)).

Ten requests at once, an API that takes 3 s, one run each:

| Setting | Answers the API computed | Time |
|---|---|---|
| timeout 1 s | 10 | about 4.0 s for all ten: 1 s waiting, 3 s working |
| age 1 s, timeout 10 s | 4 | slowest 6.0 s |

An API slower than both has the stampede back, later and for longer. Set the timeouts above the slowest answer you expect,
or make it faster.
</details>

<details>
<summary><b>Go deeper: errors that get kept, and headers for staleness</b></summary>

`proxy_cache_valid any 10s` keeps errors too. In a test an expired page was replaced by the API's 500, which was then a
**HIT**, and stayed one after the API was well again, until its own 10 seconds were over. If you use `any`, also use
`proxy_cache_use_stale http_500`, so a good stale copy wins.

The order of the lines matters: with `any 10s` before `200 2s`, a 200 asked for again after 4 s was a HIT; with `200 2s`
first, it was EXPIRED.

The API can ask for staleness itself, in `Cache-Control`. `stale-while-revalidate=30` acted as `updating`, and
`stale-if-error=60` as `error`, in a location with no `proxy_cache_use_stale` at all.
</details>

## Common misunderstandings

- **"`proxy_cache_use_stale error` covers an API that is down."** It covers a refused connection. A machine that doesn't
  answer is a `timeout`.
- **"STALE means something is broken."** With background update it's what the first request after every expiry gets.

## Check yourself

<details><summary>1. Your API is stopped for an hour. A page's copy was last asked for 20 minutes ago, and <code>inactive</code> is 10 minutes. What does a visitor get, and what would change that?</summary>
An error: the copy was removed after 10 minutes unasked for, so there is nothing stale to send. A larger inactive keeps it
longer.
</details>

<details><summary>2. A page is rebuilt every few seconds, always the same. Should you raise its lifetime, or use an ETag?</summary>
If it may be old for a while, a longer lifetime saves the request and the work. An ETag with revalidation saves the body,
and the work only if the API can check its label cheaply.
</details>

<details><summary>3. Your API returns a 500 for one user's bad input, and you use <code>use_stale http_500</code>. Is that a problem?</summary>
For a page that was kept, the visitor gets the old 200 and the error is hidden from them: look in your API's log. A URL
never kept still shows the 500.
</details>

**Next:** [Practical 1 · Keep users apart, stay up](../../labs/lab-01-keep-users-apart/index.html), then
[lesson 5 · In production](../05-in-production/concepts.md).
