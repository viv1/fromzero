# Plan: Binary Search: a Quick Intro
shape: quick intro
starting point: new to it
goal: write a correct binary search from scratch, including its variants (first and last occurrence of a value, the insertion point), and explain why each boundary choice is right

## Lessons
1. Why halving beats looking everywhere
2. The window and its promise
3. First, last, and where it would go

## Practicals
0. Your binary search
1. Capstone: range counts from an empty folder

## Details
- Slug: binary-search-intro
- Who it's for: someone who writes a little Python and has never written a binary search, or wrote one that
  sometimes looped forever or was off by one.
- Lesson 1: a sorted list of a million names; checking one by one takes up to a million looks, halving about 20;
  guess-the-number; why sorted is required; where log2 comes from (step counts measured here). Go deeper: the exact
  worst case floor(log2 n) + 1, lists that don't fit in memory (range). The `mid` overflow bug in fixed-width
  languages is lesson 2's Go deeper, next to the midpoint.
- Lesson 2: the window `[lo, hi)` and its invariant; why `lo < hi`, why `hi = mid`, why the loop ends; three classic
  bugs (endless loop, missed last element, index out of range). Animation: the window shrinking on a real list.
- Lesson 3: one loop, lower bound ("first index whose value is >= x"); first occurrence = lower bound if a[i] == x;
  last = upper bound - 1; insertion point = lower bound. Why `<` vs `<=` and each returned boundary is right.
  Go deeper: `bisect_left` / `bisect_right`, `key=`.
- P0 (after lesson 2): `search(a, x)` in their own `bsearch.py`, index or -1; empty, one element, absent, both
  ends; predict-then-count steps on a million; break it: `hi = mid - 1` with `[lo, hi)`, the checker catches the
  missed element or kills the endless loop with its time limit.
- P1 capstone (after lesson 3): from an empty folder, `lower_bound`, `upper_bound`, `first`, `last`, `insert_at`,
  then a tool: given a sorted file of timestamps, "how many events between A and B?" with two searches.
  `./lab check p1` compares against `bisect` on thousands of random lists full of duplicates. Break it: swap one `<`
  for `<=`.
- Lab setup: L, just this computer; Python 3.13.5 here; standard library only. The learner makes the workspace folder
  (P0 task 1) and writes every program; `./lab setup p1` writes the one data file, ranges/events.txt (100,000 sorted
  times, fixed seed). `./lab check pN` imports and runs their code in a subprocess with
  a time limit. `./lab reset pN` starts a practical over.
- Verified by running: every command and solution in both practicals, the real output of each break it, step counts
  for 10 to 1,000,000 items, the bisect comparisons, the lab script on correct and broken solutions.
- Second reader: yes (course-reviewer at each checkpoint).
- Batches: 1) lessons 1-2 + P0; 2) lesson 3; 3) the capstone + the whole-course review.

## Promises
(none open: P1 kept the last three)
