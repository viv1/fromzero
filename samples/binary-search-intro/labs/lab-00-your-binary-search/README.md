# Practical 0 · Your binary search

> **Goal:** a folder for this course with its lab script, your own `search(a, x)` using the window `[lo, hi)`, a
> small tool that counts how many elements it reads on a million numbers, and two bugs you cause on purpose and
> watch the checker catch.
>
> **Time:** ~30 minutes. **Where:** your own computer: files in `~/binary-search-intro/`, commands in a terminal
> in that folder. Needs Python 3.9 or newer and `curl`. Read [lesson 1](../../chapters/01-why-halving/concepts.md)
> and [lesson 2](../../chapters/02-the-window/concepts.md) first.

## Task 1 · Get the lab

Make the folder everything in this course goes into, and download the course's lab script into it:

```bash
mkdir -p ~/binary-search-intro
cd ~/binary-search-intro
curl -fo lab http://localhost:8800/binary-search-intro/tools/lab
chmod +x lab
./lab setup p0
```

It prints:

```text
  ✓ Python 3.13.5 (3.9 or newer)
  ✓ nothing to download: you write every file of this course yourself

ready for p0. Next: write bsearch.py (task 2), then ./lab check p0
```

Your Python version may differ; anything from 3.9 up is fine.

<details><summary>What setup did</summary>

Only checked your Python: this course has no given files and no containers. `./lab` alone lists what it can do:

| Command | What it does |
|---|---|
| `./lab check p0` | imports your `bsearch.py` and calls `search` **in a separate process with a 10-second limit**, so an endless loop is reported instead of freezing your terminal; it only reads your files |
| `./lab reset p0` | asks first, then moves your `bsearch.py` and `rounds.py` into a new folder `before-reset-<date>/`; nothing is deleted |
| `./lab update` | replaces the lab script with the newest copy from the book |

Every command `setup`, `reset` and `update` run goes to `lab.log` in the folder.
</details>

## Task 2 · Write search

Create **`~/binary-search-intro/bsearch.py`** yourself, with one function:

- name `search(a, x)`; `a` is a **sorted** list (smallest first), possibly empty
- returns an index `i` with `a[i] == x`, or `-1` if `x` isn't in `a`
- uses the window `[lo, hi)` from lesson 2: `lo` is in it, `hi` is not
- doesn't **slice** the list (`a[lo:hi]` copies it: as much work as a scan) and doesn't use the `bisect` module

<details><summary>Hint</summary>

Start with the whole list as the window: `lo = 0`, `hi = len(a)`. Loop while the window isn't empty. Each round:
`mid` from `lo` and `hi`; if `a[mid]` is too small, `lo` moves past `mid`; if it's too big, `hi` moves **to**
`mid` (hi isn't in the window, so that already leaves `mid` out). After the loop: not found.
</details>

<details><summary>Solution</summary>

```python
# ~/binary-search-intro/bsearch.py

def search(a, x):
    """Index of x in the sorted list a, or -1 if x isn't there."""
    lo, hi = 0, len(a)              # the window [lo, hi): lo is in it, hi is not
    while lo < hi:                  # the window isn't empty
        mid = (lo + hi) // 2        # lo <= mid < hi: always inside the window
        if a[mid] < x:
            lo = mid + 1            # x can only be right of mid
        elif a[mid] > x:
            hi = mid                # x can only be left of mid; mid leaves, since hi is not in the window
        else:
            return mid
    return -1                       # the window is empty: x isn't in a
```
</details>

Try the edges: an empty list, one element found and not found, the first and last of three, and a gap:

```bash
python3 -c "from bsearch import search; print(search([], 5), search([7], 7), search([7], 3), search([1, 3, 5], 1), search([1, 3, 5], 5), search([1, 3, 5], 4))"
```

You should see:

```text
-1 0 -1 0 2 -1
```

## Task 3 · Count the looks

Lesson 1 said at most 20 rounds for a million numbers. Measure it on your own code. Create
**`~/binary-search-intro/rounds.py`**:

- run as `python3 rounds.py N X`: searches for `X` in the sorted numbers `0, 1, ..., N-1` with your `search`
- prints one line ending with **how many times `search` read an element** (`a[i]`)
- counts with a subclass of `list` whose `__getitem__` adds one to a counter, then reads the element as usual

<details><summary>Hint</summary>

`class Peek(list):` with a class attribute `looks = 0` and a `__getitem__(self, i)` that increments `Peek.looks`
and returns `super().__getitem__(i)`. `Peek(range(n))` makes the list. `sys.argv[1]` and `sys.argv[2]` are the
arguments, as strings: `int()` them.
</details>

<details><summary>Solution</summary>

```python
# ~/binary-search-intro/rounds.py
import sys

from bsearch import search


class Peek(list):
    """A list that counts how many times an element is read."""
    looks = 0

    def __getitem__(self, i):
        Peek.looks += 1
        return super().__getitem__(i)


n, x = int(sys.argv[1]), int(sys.argv[2])
a = Peek(range(n))                  # the sorted numbers 0, 1, ..., n-1
r = search(a, x)
print(f"n={n:,} x={x}: result {r}, looked at {Peek.looks} elements")
```
</details>

> **Predict first:** a million numbers take at most 20 rounds. How many reads does `rounds.py` report for `-1`
> (smaller than all of them)? And for `999999`, the last number?

```bash
python3 rounds.py 1000000 -1
python3 rounds.py 1000000 999999
```

<details><summary>What you see</summary>

```text
n=1,000,000 x=-1: result -1, looked at 40 elements
n=1,000,000 x=999999: result 999999, looked at 20 elements
```

40, then 20. Look at the `if`: for `-1`, `a[mid] < x` is false in every one of the 20 rounds, so the `elif`
reads `a[mid]` a second time: 2 reads a round. `999999` is found in 19 rounds: in each of the first 18,
`a[mid] < x` is true and one read is enough; the last round reads twice before reaching `else`. To always read
once, store it first: `v = a[mid]`, then compare `v`.
</details>

Now double the list:

```bash
python3 rounds.py 2000000 -1
```

```text
n=2,000,000 x=-1: result -1, looked at 42 elements
```

Twice the numbers, one more round (two more reads).

## Task 4 · Break it: one too many

In `bsearch.py`, change `hi = mid` to `hi = mid - 1`: a bug on purpose. Lesson 2's Check yourself 3 predicted
what happens:

```bash
python3 -c "from bsearch import search; print(search([1, 3, 5], 1), search([1, 3, 5], 3), search([1, 3, 5], 5))"
```

With the bug in place, it prints:

```text
-1 1 2
```

No error, but `1` is reported missing (correct code prints `0 1 2`). Now run the checker: with the bug still in, it
should fail, and it finds the failing input for you:

```bash
./lab check p0
```

```text
checking p0
  PASS Python 3.13.5 (3.9 or newer)
  PASS bsearch.py is next to lab
  PASS bsearch.py defines search()
  FAIL right on every list of 0-5 items, for x below, at, between and above the elements
       wrong for a=[10, 20], x=10: returned -1, expected 0
  FAIL right on big lists, found and not found, first and last element
       a list of 17 numbers, x=11: returned -1
  PASS with copies of x, returns the index of one of them (3)
  PASS 1,000,000 items: at most 19 different positions read (halving allows 20)
  PASS never slices the list (a[lo:hi] copies it: as much work as a scan)
  PASS doesn't use the bisect module (write it yourself here)
  PASS rounds.py is next to bsearch.py
  PASS python3 rounds.py 1000000 -1 prints a count of reads, at most 2 per round: 38
  PASS python3 rounds.py 1000000 999999 prints a count of reads, at most 2 per round: 20
  PASS rounds.py counts every read search makes (-1 and 999999)

11/13 passed
```

Two FAILs, both from the bug; the read counts differ a little from task 3's because the bug changes the path.

Now find why, in this order:

1. **Take the smallest failing input** the checker gave: `search([10, 20], 10)`.
2. **Trace it by hand:** `lo = 0, hi = 2, mid = 1`; `a[1] = 20 > 10`, so `hi = mid - 1 = 0`. The window `[0, 0)`
   is empty, but `10` is at position 0.
3. **Check the line against the promise:** `hi` is not in the window, so `hi = mid` already removes `mid`.
   `mid - 1` throws out position 0 too, where `x` still could be.

Put `hi = mid` back.

## Task 5 · Break it: never stops

Change `lo = mid + 1` to `lo = mid`, and run the checker:

```bash
./lab check p0
```

After 10 seconds, among its lines (it ends with `7/8 passed`: the checks after the stuck call never ran):

```text
  FAIL a call never returned within 10 s: an endless loop?
       last call: search([10], 15)
```

The checker stopped the process and shows the call it was stuck in. Trace it: `lo = 0, hi = 1, mid = 0`;
`a[0] = 10 < 15`, so `lo = mid = 0`. Nothing changed, so the next round is the same round. `lo = mid` breaks the
rule that every round removes `mid` from the window, and with `//` rounding down, `mid == lo` happens whenever the
window has one element (or two).

Put `lo = mid + 1` back.

## Check your work

```bash
./lab check p0
```

```text
13/13 passed
```

<details>
<summary><b>Go deeper: why the checker tries every list of 0 to 5 items</b></summary>

Off-by-one bugs live at the edges: an empty list (the loop must not run), one element (`mid == lo`), two (where
rounding down matters), and `x` below the first or above the last. The checker searches every sorted list of 0 to
5 items for values below, at, between and above its elements, so the failing case it reports is small enough to
trace by hand, as in task 4. Big random lists then catch what's left.
</details>

**Next:** [lesson 3 · First, last, and where it would go](../../chapters/03-first-last-insert/concepts.md).
