# 3 · Whose answer is it?

> **In one sentence:** nginx gives a copy to everyone whose request has the same key, and neither a cookie nor a
> password is in the key, so an answer about one person must be kept out of the cache or kept apart in it.

<iframe class="stage" src="anim-whose.html" style="width:100%;height:640px;border:0" loading="lazy"></iframe>
<script src="../_shared/embed.js"></script>

## The problem it solves

Alice opens `/account`. nginx keeps the answer, as it would a product page. Bob opens `/account`, and reads Alice's.
Nothing failed and nothing was logged: to nginx it was the same request twice.

## How it leaks

The API knows who is asking from a **cookie** (here `session=alice`), a header the browser sends with every request.
The cache in front keeps a 200 for 60 seconds, and the API sends no caching headers. A request as alice, then the
same one as bob (`curl -b session=bob`):

```text
X-Cache-Status: MISS

{"user": "alice", "host": "cache-origin:9000", "lang": "", "answer": 53, "made_at": "10:39:42"}
...
X-Cache-Status: HIT

{"user": "alice", "host": "cache-origin:9000", "lang": "", "answer": 53, "made_at": "10:39:42"}
```

Someone with no cookie got Alice's answer too. Both requests have one key, the address and path. A leak always has this
shape: **the API used something to build the answer that isn't in the key.**

| The API reads | Two requests, in a test | Second one got |
|---|---|---|
| a session cookie | alice, then bob | alice's answer |
| `Authorization: Bearer ...` | alice, then bob, then no header | alice's answer, twice |
| `Host`, passed on with `proxy_set_header` | `a.example`, then `b.example` | `a.example`'s answer |

The second row surprises people: HTTP's rules say a shared cache must not reuse an answer to a request with
`Authorization` unless the answer allows it, with `public`, `s-maxage` or `must-revalidate`
([RFC 9111, 3.5](https://www.rfc-editor.org/rfc/rfc9111#section-3.5)). nginx kept it, with no headers from the API and
with `max-age=30`. You have to say it yourself.

## Fix 1: the API says "private"

`Cache-Control: private` means: one person's, not for a shared cache. With it, alice, bob and a visitor without a cookie
each got their own answer, a MISS every time, and no file was written. It's the best fix, because the API knows which
answers are personal, and it protects every cache between the API and the browser.

It depends on every personal route remembering it, and two nginx settings defeat it:

| Setting | What happened with `private` |
|---|---|
| `X-Accel-Expires: 30` from the API | kept: bob got alice's answer |
| `proxy_ignore_headers Cache-Control` | kept: bob got alice's answer |

## Fix 2: nginx refuses when someone is logged in

Two directives, and they do different things. Each takes values; a rule applies when **at least one isn't empty and
isn't `0`** ([docs](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_cache_bypass)):

```nginx
proxy_cache_bypass $cookie_session $http_authorization;
proxy_no_cache     $cookie_session $http_authorization;
```

`$cookie_session` is the value of the cookie named `session`; `$http_authorization` is the request header `Authorization`
(`$http_` and the name in lower case, `-` written `_`). Either is empty when the request doesn't have it.

| Directive | Says | Alone, in a test |
|---|---|---|
| `proxy_cache_bypass` | don't **use** a copy for this request | alice: `BYPASS`, and her answer **replaced the copy**: the next visitor got it |
| `proxy_no_cache` | don't **keep** the answer to this request | alice's answer wasn't kept, but she was given the visitors' copy |
| both | neither | everyone got their own; visitors kept their HITs |

**Write both, always.** Bypass alone is worse than nothing, because it looks like a fix: alice sees the right page.

The `0` rule is a trap. With both directives and the cookie `session=0`, the answer **was** kept and went to the next
visitor: nginx took `0` to mean "no session". Don't let a session id be `0`, or use a `map` (Go deeper).

## Fix 3: one copy per person

If personal pages are slow and asked for often, put the person in the key:

```nginx
proxy_cache_key "$host$request_uri|$cookie_session";
```

Alice, bob and the visitor each got their own copy, and alice's second request was a HIT. Keep the separator `|`.
Without it, `$host$request_uri$cookie_session` made **two requests one key**: `/nosep/9871` with session 23, and
`/nosep/98712` with session 3, both became:

```text
KEY: localhost/nosep/987123
```

and the second person got session 23's answer. A copy per person also fills the disk, so the API should say how long it's
good, and it helps only someone who asks again. For most personal pages, not keeping them is simpler.

## Vary: the API names the header

`Vary: Accept-Language` says: this answer depends on that request header. nginx then keeps a copy for each value, under
one key. Asked for in English, German, English and German, the statuses were MISS, MISS, HIT, HIT, each with its own
language.

The value is compared as text: `en` and `en-US,en;q=0.9` got separate copies, though a person may see no difference.
`Vary: Cookie` does keep users apart, but every extra cookie makes a new copy: `session=alice; theme=dark` was a MISS
when `session=alice` had a copy. Use Vary for a header with few values, not for identity.

## A fix doesn't remove what's kept

After a leak, adding `proxy_no_cache` and reloading changed nothing for the copy already stored: bob still got alice's
answer. A rule about *keeping* says nothing about *using*. The copy goes on being served, and with lesson 4's background
update even after it expires (practical 2), so a leak needs the rule **and** the removal of what's stored (lesson 5).

## Try it on your computer

Practical 1 follows lesson 4: you leak an account page, then close it in both places.

<details>
<summary><b>Go deeper: ignoring Set-Cookie</b></summary>

Lesson 2: an answer with `Set-Cookie` isn't kept. `proxy_ignore_headers Set-Cookie` keeps it anyway. In a test where the API
sent `Set-Cookie: session=alice`, alice's request was a MISS and bob's a HIT with:

```text
Set-Cookie: session=alice
X-Cache-Status: HIT
```

Bob's browser now has alice's session. He isn't reading one of her pages, he **is** alice until he logs out.

Adding `proxy_hide_header Set-Cookie` stopped the header going out, to the first visitor as well, so nobody can log in
there; the file on disk still held it, and the body still came from alice's request. Ignore `Set-Cookie` only where the
answer is the same for everyone **and** the cookie doesn't matter (a tracker on a public page); better, don't send it.
</details>

<details>
<summary><b>Go deeper: a map for "logged in" (and the limits of Vary)</b></summary>

One variable, used in every location, also solves the `0`:

```nginx
map "$cookie_session$http_authorization" $logged_in {
    ""      "";
    default yes;
}
```

Then `proxy_cache_bypass $logged_in;` and `proxy_no_cache $logged_in;`. A `map` goes outside `server`. Anything at all in
the cookie or header makes the value `yes`.

A location that has its own `proxy_cache_bypass` doesn't add to the server's: it replaces it. The same holds for
`proxy_no_cache`.

**Vary's limits.** The source gives a `Vary` value 128 characters at most
([cache.h](https://github.com/nginx/nginx/blob/release-1.30.8/src/http/ngx_http_cache.h)). In a test, a value of 103
characters was kept; one of 220 made every request a MISS. `Vary: *` is never kept. And
`proxy_ignore_headers Vary` gave a German visitor the English answer.
</details>

## Common misunderstandings

- **"nginx never caches a request with a cookie."** It ignores the cookie a browser *sends*. Only a `Set-Cookie` in the
  answer stops it.
- **"`BYPASS` means it wasn't kept."** It means the copy wasn't used. The answer is kept unless `proxy_no_cache` says no.
- **"HTTPS keeps users apart."** It protects the trip. nginx decrypts the request, and the cache is behind that.

## Check yourself

<details><summary>1. One nginx serves <code>shop-a.example</code> and <code>shop-b.example</code> from the same origin, with <code>proxy_set_header Host $host</code> and the default key. A customer of shop B sees shop A's page. Why, and what is the fix?</summary>
The default key has the address in proxy_pass, not the Host the visitor asked for, so <code>/</code> is one key for both
shops. Put <code>$host</code> in proxy_cache_key.
</details>

<details><summary>2. A colleague adds <code>proxy_cache_bypass $cookie_session</code> to fix a leak, tests it as two logged-in users, and both see their own page. What do they deploy next, and what do they check?</summary>
proxy_no_cache with the same value. Then the case they didn't test: ask as a logged-in user, then with no cookie. Without
proxy_no_cache the visitor gets the last logged-in user's answer.
</details>

<details><summary>3. Your API sends <code>Vary: User-Agent</code> on every page. Caching "works" and almost everything is a MISS. Why?</summary>
Each spelling of User-Agent is a separate copy, and there are very many. Send Vary only if the answer really differs, and
then on a header with few values.
</details>

**Next:** [lesson 4 · When the copy goes stale, or the origin goes down](../04-stale-or-down/concepts.md).
