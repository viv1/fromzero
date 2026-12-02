# 5 · In production

> **In one sentence:** pick lifetimes by how wrong an answer may be, log what the cache did with every request, and know
> how to remove a copy and find out why a URL has none.

<iframe class="stage" src="anim-production.html" style="width:100%;height:640px;border:0" loading="lazy"></iframe>
<script src="../_shared/embed.js"></script>

## The problem it solves

The cache works on your computer. Now it runs for weeks: someone fixes a price and the old one stays on the page, the
disk fills, a deploy quietly stops half the caching. You need a lifetime you can defend, a way to see what happens, and
a way to act.

## Choosing a lifetime

The question isn't "how long is the answer true?" but **"how long may it be wrong?"** That is the lifetime, plus the time lesson 4
lets a stale copy out after it.

| Answer | May be wrong for | Lifetime |
|---|---|---|
| a logo with a version in its name | never changes | a year |
| a product page | minutes | 1 to 5 minutes |
| a list of latest orders | a second or two | 1 second |
| a bank balance | not at all | don't keep it |

Let the API send it, as `Cache-Control: max-age`, because it knows; nginx's `proxy_cache_valid` is for answers that say
nothing.

## Even one second helps

A copy that lives one second is **microcaching**. One URL, 100 requests a second for 10 seconds, an API that needs half
a second, three runs of each:

| nginx's cache | Answers the API computed, of 1,000 requests |
|---|---|
| off | 1,000 |
| on, 1 second | 204 |
| on, 1 second, with lesson 4's lock, updating and background update | 5 |

Each number was the same in all three runs. Compare the order of the three, not the exact values, on your machine. In the
second row every request that came while the new answer was being built went to the API too; lesson 4's settings let
one go.

The median request took about half a second with the cache off and about 2 ms with it on, in all three runs.

**A one-second copy lives longer than one second.** nginx compares whole seconds
([source](https://github.com/nginx/nginx/blob/release-1.30.8/src/http/ngx_http_file_cache.c)), so a copy made early in
a second lives nearly two, and one made late a bit over one.

## Limits: disk and memory

`max_size` is enforced by the cache manager, afterwards, not at each write. With `max_size=1m`, 40 answers of 100 KB were
stored in a row. All 40 files (about 4.2 MB) were on disk at first, and 10 were left 3 to 6 seconds later, in three
runs. Leave free disk above `max_size`.

The copies removed were the ones **least recently asked for**: numbers 1 to 30 went, 31 to 40 stayed. When numbers 1 to 5
were asked for again after every 5 new ones, those five stayed too.

The memory zone has a limit of its own. With `keys_zone=tiny:32k` and 2,000 URLs, 191 files were left in one run; the first
URL was a MISS, the last a HIT, and the error log had **no line about it**. A zone that is too small looks like a cache that forgets.

## Seeing it: the log

Put the status in the access log, and how long the API took:

```nginx
log_format cache '$request_method $uri status=$status cache=$upstream_cache_status '
                 'time=$request_time origin=$upstream_response_time';
access_log /var/log/nginx/cache.log cache;
```

```text
GET /micro/p status=200 cache=MISS time=0.052 origin=0.051
GET /micro/p status=200 cache=HIT time=0.000 origin=-
...
GET /micro/p status=200 cache=EXPIRED time=0.052 origin=0.053
...
POST /micro/p status=200 cache=- time=0.052 origin=0.051
```

`origin=-` means the API wasn't asked. Counting the statuses gives the **hit ratio**: of these 8 requests, 4 were HIT.

```bash
docker exec <nginx container> cat /var/log/nginx/cache.log | awk '{split($4,a,"="); c[a[2]]++; n++} END {for (k in c) printf "%-8s %d (%.0f%%)\n", (k==""?"-":k), c[k], 100*c[k]/n; print "total", n}'
```

Watch it **per URL pattern**: an overall ratio hides the page that stopped caching.

## Removing a copy early

nginx's open-source version has no purge command. Trying it:

```text
nginx: [emerg] unknown directive "proxy_cache_purge" in /etc/nginx/nginx.conf:2
```

(It's in the commercial version.) Three ways that work:

| Way | Good for |
|---|---|
| ask with a header that only you know, under `proxy_cache_bypass $http_x_refresh` | one URL whose answer nginx may keep: the answer **replaces** the copy (in a test, the next HIT had the new answer's number) |
| delete the file, named by the MD5 of its key (lesson 2) | one URL, when you can reach the disk |
| a version in the key: `"v2\|$host$request_uri"`, then reload | everything at once: the old copies aren't found and go when `inactive` says |

The first works because a bypassed answer is kept. After a leak it doesn't: the fixed answer is `private`, so it replaces
nothing and the old copy stays (in a test, the next visitor got alice's). Delete the file. Anyone who learns the header can make your API work, so keep it
secret, or allow only your addresses.

## Why isn't this URL cached?

Work down this list, from the outside in:

1. **Is there a status header?** None: this location has no `proxy_cache`, or it has an `add_header` of its own, which
   removes every one set above it (in a test, `X-Cache-Status` disappeared from a location that added `X-Mine`).
2. **What did the API send?** `curl -si`. `Cache-Control: no-cache`, `Set-Cookie`, a 404: each was MISS, MISS.
3. **Is the key the same each time?** Look at the `KEY` line in the files. `utm_source=a`, `utm_source=b` and none gave
   three copies of one page.
4. **Is there a rule against it?** `proxy_no_cache`, a POST (`cache=-` in the log), or `proxy_buffering off` (in a test, MISS
   every time and no file).
5. **Is it kept, then dropped?** `inactive`, `max_size` or the zone's size.

## Try it on your computer

[The capstone](../../labs/lab-02-capstone/index.html) (practical 2) has you build all of it from an empty folder.

<details>
<summary><b>Go deeper: choosing what is in the key</b></summary>

Leaving `utm_source` out saves copies: with the key `"$host$uri|$arg_page"`, `page=1&utm_source=b` was a HIT with the answer
of `utm_source=a`. It's also a way to serve the wrong page. In the same test `page=1&sort=price` and `page=1&sort=name` got
**one answer**, because `sort` isn't in that key either.

List what the API reads, and put every one in. When you don't know the list, use the whole `$request_uri`.
</details>

<details>
<summary><b>Go deeper: compressed answers</b></summary>

An API that compresses sends `Vary: Accept-Encoding`, and browsers spell that header in different ways. `gzip`,
`gzip, deflate, br`, `gzip, deflate` and none gave four copies of one answer.

`proxy_set_header Accept-Encoding ""` makes the API answer uncompressed, but it **didn't** merge the copies in a test: still
four. The variant is chosen from what the *client* sent. Where the answer really is the same, have the API send no
`Vary`, and let nginx compress: with `gzip on` and an API that sends no `Vary`, the same four spellings shared one copy.
</details>

## Common misunderstandings

- **"A short lifetime is safe."** It's shorter, not safe: a personal answer kept for one second can reach someone else,
  and with a background update also after it ended (practical 2).
- **"`max_size` is a hard limit."** It's a target the manager works towards.

## Check yourself

<details><summary>1. Your hit ratio is 90%, and the API is at its limit. Where do you look first?</summary>
At the log per URL, and at who makes the MISS and EXPIRED requests: a few expensive URLs, or many requests at once when
one expires. Lock and background update (lesson 4) reduce the second.
</details>

<details><summary>2. A wrong price is in the cache for 10 minutes. You fix it in the database. How do you get it out, and what would have made that unnecessary?</summary>
Refresh that URL with the secret header, or delete its file. A shorter lifetime means a wrong price is wrong for less time.
</details>

<details><summary>3. After a deploy, <code>X-Cache-Status</code> is missing from one location, though it still caches. What changed?</summary>
That location now has an add_header of its own, so the ones set above no longer apply. Repeat the status header there.
</details>

**Next:** [practical 2 · Capstone: a safe, fast front for an API](../../labs/lab-02-capstone/index.html).
