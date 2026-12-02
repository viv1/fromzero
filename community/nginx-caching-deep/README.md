# nginx: HTTP Caching in Depth

Your API needs half a second to build one product page, and it's the same page for everyone.

<iframe class="stage" src="chapters/_intro/anim-problem.html?frame=1" style="width:100%;height:180px;border:0" loading="lazy"></iframe>

Then 1,000 people ask for it, 20 at a time. The API builds the same answer **1,000 times**, which takes 25 seconds
from the first request to the last answer.

<iframe class="stage" src="chapters/_intro/anim-problem.html?frame=2" style="width:100%;height:180px;border:0" loading="lazy"></iframe>

Put nginx in front, have it keep the first answer, and the same 1,000 requests take 0.3 seconds. The API builds
**nothing more**.

<iframe class="stage" src="chapters/_intro/anim-problem.html?frame=3-4" style="width:100%;height:180px;border:0" loading="lazy"></iframe>

Keep the wrong answer, though, and one user's account page goes out to the next person who asks. A cache that is fast
but not careful is worse than none.

<iframe class="stage" src="chapters/_intro/anim-problem.html?frame=5" style="width:100%;height:180px;border:0" loading="lazy"></iframe>
<script src="chapters/_shared/embed.js"></script>

This course has you put nginx in front of a slow API, then decide what it may keep, for how long, for whom, and what
happens when the API is down, checking each answer in the response headers and in nginx's own files.

**You should already** be able to read a little Go and use a terminal. Nginx and HTTP caching start from zero: lesson 1
explains only what they need (what nginx does in front of an API, what headers are).

**By the end you'll be able to:**

- say, from its headers, whether an answer came from nginx's cache or from your API, and why;
- decide how long nginx keeps an answer, and where it lives on disk;
- keep one user's answers from reaching another, and prove it;
- keep serving while the API is slow, overloaded or down.

## How it works

Each **lesson** opens with the problem, then an animated, step-by-step picture (press **Play**, or step with the
arrow keys), then the mechanism in plain words, with optional **Go deeper** sections at production depth. Each
**practical** has you write nginx config and small changes to a Go API yourself in `~/nginx-caching/`: requirements, a
hint, a hidden solution, a "predict first" question and a part where you **break it** on purpose. One script, `./lab`,
does the plumbing:

- `./lab setup p0` starts two containers on their own network: a slow API in Go, and nginx 1.30.8 passing requests to
  it without caching. It prints one line per step (every command goes to `lab.log`) and keeps the files you already have.
- `./lab check pN` tells you whether your work is right. It sends requests and reads, and changes none of your files;
  the capstone's also breaks and restarts your API.
- `./lab reset pN` starts you at a practical with new containers. It asks first, and moves your files into a new
  folder (for the capstone, you start from an empty one).
- `./lab update` fetches the newest script, with the next practical's checks.

You need **Docker**. Go isn't needed on your computer: the API compiles in a container.

## Path

| Lesson | Practical | You'll be able to |
|---|---|---|
| [1 · The same answer, computed a thousand times](chapters/01-the-same-answer/concepts.md) | | say what a cache in front of an API does, and read hit, miss, fresh and stale |
| [2 · What nginx keeps, and for how long](chapters/02-what-nginx-keeps/concepts.md) | [0 · A cache in front of a slow API](labs/lab-00-a-cache-in-front/index.html) | find a copy on disk, predict how long it lives, spot the header that stops caching |
| [3 · Whose answer is it?](chapters/03-whose-answer/concepts.md) | | say how one user's answer reaches another, and which fix belongs where |
| [4 · When the copy goes stale, or the origin goes down](chapters/04-stale-or-down/concepts.md) | [1 · Keep users apart, stay up](labs/lab-01-keep-users-apart/index.html) | close a leak in both places, and serve a stale copy when the API is slow or down |
| [5 · In production](chapters/05-in-production/concepts.md) | [2 · Capstone: a safe, fast front for an API](labs/lab-02-capstone/index.html) | choose lifetimes, read the log, find out why a page isn't cached |
