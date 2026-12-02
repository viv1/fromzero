# 1 · The same answer, computed a thousand times

> **In one sentence:** put nginx between your users and a slow API, have it keep a copy of an answer for a while, and
> the API does the work once instead of once per request.

<iframe class="stage" src="anim-cache.html" style="width:100%;height:620px;border:0" loading="lazy"></iframe>
<script src="../_shared/embed.js"></script>

## The problem it solves

Your API builds a product page in half a second. For one person that's fine. Then 1,000 requests arrive, 20 at a
time, and the API builds the same answer 1,000 times over. On the Raspberry Pi this course was written on, that took 25.3 s (three runs:
25.27–25.31 s), and the API answered 1,000 times.

Nothing is wrong with the API: nothing keeps the answer it just gave.

## The idea: keep a copy

A **cache** is a kept copy of an answer, used again instead of computing the answer again. A baker who bakes one loaf
per customer is slow; a shelf of loaves baked this morning is fast, as long as you throw out yesterday's.

**nginx** is a program that stands in front of your API and passes requests on to it. That makes it a **reverse
proxy**: to your users it looks like the API, and to the API it looks like a user. The API behind it is the
**origin**, the place an answer comes from when there's no copy. nginx sees every answer going past, so it can keep
one.

The same 1,000 requests, with nginx keeping a copy of the answer after the first one:

| | without a cache | with a cache, after the first answer |
|---|---|---|
| time | 25.3 s | 0.27–0.31 s |
| the API built | 1,000 answers | 0 answers |

Each was run three times. Your times will differ; what to compare is the gap, and the 0. The table leaves out the one
request that filled the copy. Lesson 4 is about many requests arriving *before* there is one.

## Reading an answer's headers

An HTTP answer has two parts: **headers**, lines of `Name: value` that describe the answer, and the **body**, what
you asked for. Headers are how the API and nginx tell each other how a copy may be used. This is a real answer
through nginx, with one header nginx was told to add, `X-Cache-Status`:

```text
HTTP/1.1 200 OK
Server: nginx/1.30.8
Date: Mon, 30 Nov 2026 09:48:11 GMT
Content-Type: application/json
Content-Length: 62
Connection: keep-alive
X-Cache-Status: MISS

{"path": "/products/41", "answer": 82, "made_at": "09:48:11"}
```

`answer` is the number of answers the API had built so far: 82. Ask again, a second later:

```text
Date: Mon, 30 Nov 2026 09:48:12 GMT
...
X-Cache-Status: HIT

{"path": "/products/41", "answer": 82, "made_at": "09:48:11"}
```

Still 82, made at 09:48:11: a copy. Those two words are the ones to know:

| | Meaning |
|---|---|
| **MISS** | nginx had no usable copy, asked the origin, and (here) kept the answer |
| **HIT** | nginx had a copy and sent it; the origin was not asked |

A HIT costs the API nothing: 10 HITs in a row added no line to the API's log.
It was also faster: 0.504 s for a MISS, 0.0014–0.0034 s for a HIT.

## Fresh and stale

A copy can't be good forever: the price changes. So every copy has a lifetime. Within it the copy is **fresh** and
nginx may use it. After it the copy is **stale**, and nginx asks the origin again.

Where does the lifetime come from? From the origin, in a header on the answer, when it says so:

```http
Cache-Control: max-age=60
```

"This answer is good for 60 seconds." If the origin says nothing, nginx uses a lifetime from its own config. Lesson 2
says who wins when they disagree.

With a lifetime of 5 seconds, three requests, the third after 6 seconds:

| Request | Status | Answer number |
|---|---|---|
| first | MISS | 3093 |
| right after | HIT | 3093 |
| 6 s later | EXPIRED | 3094 |

`EXPIRED`, the third word to know, is a MISS for a copy that had gone stale: nginx asked the origin and replaced
the copy. `answer` went up by one.

## Who else keeps copies

A browser keeps its own copies, for one person. nginx keeps one for **everyone**: a **shared cache**, which is how one
person's answer can end up with another (lesson 3).

## Try it on your computer

**[Practical 0 · A cache in front of a slow API](../../labs/lab-00-a-cache-in-front/index.html)**, after lesson 2, has
you build this cache yourself, find the copy on disk, and break it with one header.

<details>
<summary><b>Go deeper: what a client can and can't ask for</b></summary>

A browser's reload button sends `Cache-Control: no-cache` or `Pragma: no-cache`, meaning "don't give me a copy without
checking". nginx's cache ignores both. A real run, asking for a URL it already had, gave `HIT` for a plain request,
for `Cache-Control: no-cache`, for `Pragma: no-cache` and for `Cache-Control: max-age=0`. A shared cache that obeyed
every reload would let one person's refresh button send work to your API.

nginx also sends no **`Age`** header on a HIT, which would say how old the copy is. The HTTP caching standard says a
cache **must** send one ([RFC 9111, section 4](https://www.rfc-editor.org/rfc/rfc9111#section-4)); nginx doesn't, so a
browser can't tell how old your copy is. The `Date` header above is nginx's own, the moment it answered.

If some clients should be able to skip the copy, your config decides which ones (lesson 3).
</details>

## Common misunderstandings

- **"The cache makes the API faster."** The API is as slow as before; it's asked less often. Anything that isn't in
  the cache still takes half a second.
- **"`MISS` means something went wrong."** The first request for anything is a MISS. A MISS on a URL you have asked
  for before is worth looking at.

## Check yourself

<details><summary>1. You ask for /products/1 three times. The answer numbers are 7, 8, 8. What were the three statuses?</summary>
Two different things fit the numbers. MISS, MISS, HIT: the second request built a new answer (8), so the first one
wasn't kept; the third used the copy of the second. Or EXPIRED in place of the second MISS, if the copy of 7 had gone
stale by then. The answer number shows when the origin worked, not why.
</details>

<details><summary>2. The page is cached with max-age=60. You change a price in the database. What do visitors see, and for how long?</summary>
The old price, for up to 60 seconds: until then nginx doesn't ask the origin. To change sooner you need a shorter
lifetime, or a way to drop the copy (lesson 5).
</details>

<details><summary>3. Your API builds a page in 2 seconds and gets 1 request a minute for it. Would a cache with a 10-second lifetime help?</summary>
Not much: each request comes after the copy of the last has expired, so each one is a MISS or EXPIRED. Caching pays
when several requests arrive within one lifetime.
</details>

**Next:** [2 · What nginx keeps, and for how long](../02-what-nginx-keeps/concepts.md).
