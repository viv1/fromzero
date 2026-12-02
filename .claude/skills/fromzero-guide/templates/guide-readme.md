# <Title: "<Topic> from Zero", "<Topic>: a Quick Intro" or "<Part> in Depth">

<!-- A deep dive's front page also says, right after the hook, what the reader should already know (and links the
     sample or an intro course for it), and that lesson 1 recaps only what this part depends on. -->

<The hook, 3-5 sentences, second person, concrete, each followed by a frame of the intro animation showing it.
Start from a situation the reader has been in or will be in ("Your app keeps a sorted list of a million usernames...",
"Your service writes an event and three teams need it..."), name the pain in numbers or consequences, then the turn:
what this technology changes. No hype words; a real scenario.>

<Sentence 1: the situation.>

<iframe class="stage" src="chapters/_intro/anim-problem.html?frame=1" style="width:100%;height:180px;border:0" loading="lazy"></iframe>

<Sentence 2: the pain, in numbers.>

<iframe class="stage" src="chapters/_intro/anim-problem.html?frame=2" style="width:100%;height:180px;border:0" loading="lazy"></iframe>

<Sentence 3: the turn. A frame can cover several steps: ?frame=3-5.>

<iframe class="stage" src="chapters/_intro/anim-problem.html?frame=3-5" style="width:100%;height:180px;border:0" loading="lazy"></iframe>
<script src="chapters/_shared/embed.js"></script>

<The animation (chapters/_intro/anim-problem.html; no concepts.md there, so it isn't a lesson) is cut into steps that
match the sentences, e.g. the slow way and the better way side by side, ending on the payoff in numbers.>

<One sentence: what this course does differently (built from zero, by hand, you understand why each piece exists).>

**By the end you'll be able to:**

- <outcome 1: a thing they can do or explain, not a topic name>
- <outcome 2>
- <outcome 3>
- <outcome 4: usually "recognise and fix <the classic failure>">

## How it works

<2-3 sentences: animated lessons with Go deeper; practicals they build themselves with hint / solution / predict /
break it; the `./lab` commands (setup, check, reset). Then the one-line requirement for the lab setup (e.g. "Python 3.9+", "Docker").>

## Path

| Lesson | Practical | You'll be able to |
|---|---|---|
| [1 · <name>](chapters/01-<slug>/concepts.md) | [0 · <name>](labs/lab-00-<slug>/index.html) | <outcome> |

<details><summary>What your folder will look like</summary>

```diagram
 ~/<ws>/
 ├── lab            the lab script: ./lab setup|check|reset pN
 └── ...
```
</details>
