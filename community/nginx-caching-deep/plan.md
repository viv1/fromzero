# Plan: nginx: HTTP Caching in Depth
shape: deep dive
starting point: new to it
goal: put nginx in front of a slow API so it's fast and survives the origin going down, without ever serving one user's data to another
## Lessons
1. The same answer, computed a thousand times
2. What nginx keeps, and for how long
3. Whose answer is it?
4. When the copy goes stale, or the origin goes down
5. In production
- Size: 5 lessons, because the goal needs three mechanisms (storing answers, keeping users apart, surviving a failing origin) and the last two don't fit in one lesson
## Practicals
0. A cache in front of a slow API
1. Keep users apart, stay up
2. Capstone: a safe, fast front for an API

## Details (as approved)
- For: someone new to nginx and HTTP caching who can read simple Go. Slug nginx-caching-deep.
- Lesson 1: the slow API, the idea of keeping a copy, then only what the rest needs: what nginx does as a proxy, request and response headers, fresh and stale, hit and miss.
- Lesson 2: the path of a request through the cache, the key, the file on disk, the shared memory zone; who decides freshness (X-Accel-Expires, Cache-Control, Expires, proxy_cache_valid); every $upstream_cache_status value.
- Lesson 3: how one user's page reaches another: the cache key, Vary, Set-Cookie, Authorization, private, proxy_cache_bypass and proxy_no_cache.
- Lesson 4: many requests hitting an expired page at once (proxy_cache_lock), serving stale, background updates, revalidating with ETag and 304.
- Lesson 5: choosing lifetimes, very short caching, size limits and eviction, removing an entry, logging the cache status, finding out why a URL isn't cached, the gotchas.
- P0 (after lesson 2): a working proxy cache for a slow Go API; broken with a header that silently stops caching.
- P1 (after lesson 4): a config that can't leak a logged-in user's answer and keeps serving while the origin is stopped; leaks first, then fixed.
- P2 (capstone, after lesson 5): from an empty folder, a Go API with public, per-user and error-prone routes plus the nginx config; the checker sends concurrent load, stops the origin, and tries to read one user's data as another.
- Lab: setup D (Docker): official nginx image and a Go origin on their own network, a non-default port. `./lab setup p0` starts both containers with the slow Go API and an nginx that proxies without caching. The learner types all caching config, the changes to the API's headers, every curl, and in the capstone everything.
- Language: Go (standard library only) and nginx config. Go builds in a container (not installed on the host).
- Verified by running: every config and command, cache statuses, files on disk, how many requests reach the origin under load with and without the lock, stale serving with the origin stopped, each leak and its fix, real errors. Versions pinned: nginx 1.30.8 (stable), Go 1.27.4. Rules a run can't prove: nginx documentation, source and the HTTP RFCs (9110, 9111).
- Second reader: yes, each batch. Batches: lessons 1-2 + P0; lessons 3-5 + P1; the capstone; then the whole-course review with the final check (a session of its own). 4 sessions.

## Promises
- none open
