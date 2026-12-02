# Front page
- 25 = 1,000 / 20 × 0.5
- 0.3 s: 10-load-cache-1.txt
- nothing more built: 10-load-cache-1.txt
- half a second: 10-nocache-1.txt

# Lesson 1
- 25.27 and 25.31: 10-load-nocache-1.txt, -2, -3
- 0.27 and 0.31: 10-load-cache-1.txt, -2, -3
- 10 HITs, no new log line: 10-hit-origin.txt
- client no-cache is ignored: 10-hit-headers.txt (HIT for all four); no Age header in the HIT: 10-hit-headers.txt; RFC 9111 section 4
- 3093, 3094: 10-expiry.txt
- Check yourself 1 numbers 7, 8, 8: example: made-up
- Check yourself 2, 3 numbers (60, 2, 10): example: made-up

# Lesson 2
- 80,000 = 8,000 × 10        arithmetic; 8,000 keys per 1 MB: source: nginx documentation, proxy_cache_path
- 60 seconds for the cache loader: source: release-1.30.8 src/os/unix/ngx_process_cycle.c (60000 ms); also 20-restart-delete.txt
- 2 s and 30 s precedence: 20-precedence.txt
- set of stopping headers: 20-precedence.txt cases h1-h5, j, k1-k3, l, m
- X-Accel-Expires: 30 with private is kept: 20-precedence.txt i1, i2
- X-Accel-Expires not sent on: 20-client-headers.txt
- inactive wins over freshness, so a copy fresh for an hour goes after 10 minutes: source: proxy_cache_path, https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_cache_path
- 6 s and 7 s, inactive=3s: 20-inactive-idle.txt (one run; the manager works in passes: proxy_cache_path's manager_sleep parameter)
- statuses: 20-statuses.txt; POST and HEAD: 20-key.txt; code rules: 20-cache-codes.txt
- shared copy between locations: 20-key-location-prefix.txt
- first request after a restart is a HIT, loader not yet run; deleted file: MISS, no log line: 20-restart-delete.txt
- proxy_cache_valid default codes 200, 301, 302: source: nginx documentation

# Practical 0
- 8088: example: the port ./lab setup publishes (CACHE_PORT in tools/lab)
- 100: example: the max_size=100m chosen for the lab
- 301: source: proxy_cache_valid, https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_cache_valid
- 40 minutes: example: estimate

# Lesson 3
- 60: example: proxy_cache_valid 200 60s in tools/measure/nginx/l3/api.conf
- 30: 40-xaccel.txt, 40-auth.txt (max-age=30)
- leak, auth, host: 40-leak.txt, 40-auth.txt, 40-host.txt; private: 40-private.txt (0 files)
- X-Accel-Expires and proxy_ignore_headers beat private: 40-xaccel.txt, 40-igncc.txt
- bypass alone replaces the copy: 40-bypassonly.txt; no_cache alone uses the copy: 40-nocacheonly.txt; both: 40-both.txt
- session=0 kept and given to a visitor: 40-zero.txt
- key per person, collision without a separator (session 23 and 3): 40-userkey.txt, 40-nosep.txt
- Vary: 40-vary.txt, 40-varycookie.txt, 40-ignvary.txt
- 128: source: NGX_HTTP_CACHE_VARY_LEN, https://github.com/nginx/nginx/blob/release-1.30.8/src/http/ngx_http_cache.h (checked in ngx_http_upstream.c)
- 103 and 220 characters: 40-varylong.txt (lengths of the Vary values)
- a fix doesn't remove a copy: 40-stale.txt
- Set-Cookie ignored and hidden: 40-setcookie.txt
- Authorization rule: source: RFC 9111 section 3.5
- map closes session=0; a location's own proxy_cache_bypass/proxy_no_cache replace the server's: 40-map.txt
- nginx -t and reload fail while the origin is stopped: 40-stopped-reload.txt

# Lesson 5
- 1,000 and 204 and 5 answers of 1,000 requests, three runs each: 60-micro-1.txt, -2, -3
- 2 thousandths: 60-micro-1.txt medians 1.4 to 2.2 ms with the cache on; 502.9 to 505.3 ms off
- 1 to 5 minutes, a year, 1 second, 10 minutes: example: lifetimes chosen for illustration
- 90: example: made-up hit ratio
- nginx compares whole seconds: source: ngx_http_file_cache.c lines 656-658 (c->valid_sec < ngx_time()), https://github.com/nginx/nginx/blob/release-1.30.8/src/http/ngx_http_file_cache.c
- max_size: 40 files, about 4.2 MB (4,220 to 4,224 KB) first, 10 left 3 to 6 s later: 60-small-1.txt, -2, -3 (run 1 has 10 at t=3; runs 2 and 3 have 40 at t=4, 10 at t=6)
- 30 = 40 - 10
- 100 KB: example: the size=100000 asked for by tools/measure/scripts/l5-small.sh (60-small-1.txt: 4,224 KB for 40 files)
- 60-lru.txt: 1-5 kept; 60-tiny.txt: 191 files, 2,000 URLs
- the log and the 8 requests: 60-log.txt; purge: 60-purge-oss.txt; refresh: 60-refresh.txt; versioned key: 60-v1key.txt
- why list: 60-ownhdr.txt, 60-why-nocache.txt, 60-why-cookie.txt, 60-why-404.txt, 60-query.txt, 60-nobuf.txt
- encodings: 60-encoding-plain.txt, 60-encoding-noenc.txt; gzip on, one copy: 60-order-gzip.txt (four spellings, 1 file)
- proxy_no_cache and POST rows: 40-nocacheonly.txt, 60-log.txt; proxy_buffering off: 60-nobuf.txt

# Lesson 4
- fifty at once, no copy: 50-stampede-new-1.txt, -2, -3 (50 and 1 answers; slowest /lock/ 1.02 s in run 1)
- 0.5 to 1.0 s: 50-stampede-new-1.txt, -2, -3 (slowest 0.54-1.02 s with the lock); about 0.6 without: 50-stampede-new-1.txt (577.4 ms)
- fifty at once, expired: 50-stampede-expired-1.txt, -2, -3 (logged 51 and 2 include the copy's own answer)
- 50 = 51 - 1
- first request after expiry: 50-firstuser.txt (one run); 0.002 s: 50-firstuser.txt
- dead, stopped, slow: 50-refused.txt; 50-originstopped-1.txt, -2, -3; 50-slow-1.txt, -2, -3
- 60 seconds default: source: proxy_connect_timeout and proxy_read_timeout, https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_connect_timeout
- 38.6 s: 50-default.txt (one run)
- 500, 503, 404: 50-http500.txt; inactive: 50-inactive.txt (5 s, 2 s, 20 s, 15 s)
- STALE, UPDATING, STALE at once: 50-all-stopped-1.txt, -2, -3
- 600 requests, 20 answers: 50-all.txt
- 30 s and 20 a second, 8 s, 16 s, 24 s: 50-all.txt
- 0.504 s REVALIDATED: 50-reval.txt (0.503572); If-None-Match and 304: 50-reval.txt
- 5 s defaults of the lock: source: proxy_cache_lock_timeout and proxy_cache_lock_age, https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_cache_lock_timeout
- 4.0 s and 6.0 s, 10 and 4 answers: 50-locktimeout.txt
- any keeps a 500: 50-anyplain.txt (the capture's /any5/ label has the two proxy_cache_valid lines the other way round; the config has any first)
- order of proxy_cache_valid lines: 60-order-gzip.txt (config tools/measure/nginx/l4-l5-extra)
- waiting requests look every 500 ms at most: source: ngx_http_file_cache.c lines 459 and 538
- stale-while-revalidate, stale-if-error: 50-staleheaders.txt

# Practical 1
- 8088, 10m, 50 minutes: example: the port setup publishes, the lifetime and time chosen for the lab
- 5 seconds: example: practical 0 leaves the API sending max-age=5
- 2 and 3 seconds: example: the timeouts the solution sets
- 10 seconds (curl -m 10): example: a limit chosen for the curl

# Practical 2
- 8089: example: the port chosen for the capstone
- 300 ms, 90 minutes, 10 MB, 100 MB, an hour, 1 second: example: the port, delay, time and limits chosen for the capstone
- 10 seconds more (/tmp/slow), 2 and 3 seconds: example: the delay and timeouts the solution sets
- 5 seconds: example: the limit the checker allows
- 13 STALE in a row, whose name: 80-p2-e1-1.txt, 80-p2-e1-2.txt, 80-p2-e1-3.txt (requests 3 to 15, at 12 s to 60 s)
- 48 = 60 - 12
- API asked on each STALE (its counter goes up by 2 a request pair, one of them the probe's, and by 1 while HIT): 80-p2-e1-1.txt
- without background update: 80-p2-e2-1.txt, 80-p2-e2-2.txt, 80-p2-e2-3.txt (EXPIRED, nobody); refresh header: 80-p2-e5-1.txt; after the delete: 80-p2-e4-1.txt
- 10 seconds: example: the lifetime in the colleague's location
- 30 and 5 seconds: example: waits chosen for the page
- lessons 3, 4 and 5 after the whole-course review: a leaked copy outlives its 10 s as STALE, and refreshing doesn't remove it: 80-p2-e1-1.txt, 80-p2-e1-2.txt, 80-p2-e1-3.txt; 80-p2-e5-1.txt (the next visitor got alice's); without background update it's EXPIRED: 80-p2-e2-1.txt
- 8.0 s with the default, 4.0 s with a lock timeout of 1 s, 10 requests, all 504, three runs each: 83-p2-lock-hang-A-1.txt, -A-2, -A-3 (slowest 8.039, 8.020, 8.017); 83-p2-lock-hang-B-1.txt, -B-2, -B-3 (4.015, 4.017, 4.025)
- 5 s default lock timeout: source: https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_cache_lock_timeout
- one to two minutes to compile the first time: 90-final-p0-setup.txt (82 s, one run; illustrative)
- 38.7 s: 92-final-p2-check.txt (one run, illustrative)
