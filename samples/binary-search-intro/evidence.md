# Evidence

Where each number and claim that the captures don't show as written comes from.

# Front page
- 1,000,000 numbers, 30.5 ms, 6.3 µs: 01-timing.txt (30.499 ms for `-1 in a`, 6.342 µs for search; best of 7)
- 20 looks for a million: 01-rounds-table.txt (worst rounds for 1000000)
- one `- 1` too many skips the last number: 02-bug-hi-len-minus-1.txt (search([1, 3, 5], 5) -> -1)
- one `+ 1` missing never stops: 02-bug-lo-mid.txt (exit 124 after timeout 5)
- about ten lines: example: the solution in Practical 0 has 10 lines of code without the docstring

# Lesson 1
- 30.5 ms, 6.3 µs: 01-timing.txt
- 4,800 ≈ 30.499 / 0.006342       the capture prints 4809x
- 0 to 99, 50, 25: 01-guess-game.txt
- 38 = 37 + 1                     a scan reading 0, 1, ..., 37 reads 38 numbers
- 6 looks: 01-guess-game.txt (result: index 37 after 6 rounds)
- 1,024 = 2 × 2 × 2 × 2 × 2 × 2 × 2 × 2 × 2 × 2
- 3.9: source: the lab script's minimum Python version, tools/lab setup_p0 (sys.version_info < (3, 9))
- 10: source: the exponent in 2¹⁰ = 1,024 (log₂ 1,024 = 10 by definition)
- table rows 10/4, 1,000/10, 1,000,000/20, 1,000,000,000/30: 01-rounds-table.txt (binary worst rounds; the 1e9 row's scan count is n, computed, not scanned)
- about 10 more looks per ×1,000: 01-rounds-table.txt (worst rounds 10 for 1000, 20 for 1000000, 30 for 1000000000)
- unsorted list found three of seven: 01-unsorted.txt (1, 5, 7 found; 8, 3, 9, 2 missed); sorted: all seven found
- 19.93: source: log₂ 1,000,000 = ln 1,000,000 / ln 2 = 13.8155 / 0.6931 (python3 -c "import math; print(math.log2(10**6))" prints 19.931568569324174)
- 19 rounded down, + 1 = 20: floor(19.93) + 1 = 20; matches the worst rounds in 01-rounds-table.txt
- worst = floor(log2 n) + 1 on every row: 01-rounds-table.txt (columns 3 and 4 equal on every row)
- missing value larger than everything took one round fewer on every row, 19 for a million: 01-rounds-table.txt (column 2)
- billion row in 30 rounds on range(1_000_000_000): 01-rounds-table.txt (the measurer used range(n) as the list)
- Check yourself 1, 2 million, one more look: 00-walk-p0-rounds-2m.txt (42 reads for 2,000,000 against 40 for 1,000,000 in 00-walk-p0-rounds-last-neg.txt: one more round of 2 reads)
- 31: example: Check yourself 3's made-up colleague
- 29 halvings for a billion: source: floor(log₂ 1,000,000,000) = floor(29.897) = 29; 30 worst rounds in 01-rounds-table.txt

# Lesson 2
- `[lo, hi)`, mid inside the window: 02-midpoint.txt
- trace of 24 in the 10-number list, ending lo == hi == 6: 02-trace.txt
- 6 is where 24 would go: a[5] = 23 < 24 < 38 = a[6] (02-trace.txt)
- `hi = len(a) - 1` misses the last: 02-bug-hi-len-minus-1.txt
- `lo = mid` never returns: 02-bug-lo-mid.txt; trace: 02-bug-lo-mid-trace.txt
- `while lo <= hi` IndexError: 02-bug-le-len.txt
- after at most n rounds it's empty: source: the argument in the same paragraph (mid is inside the window and leaves it every round)
- 1 = 5 - 4
- 4: example: Check yourself 1's made-up window lo = 4, hi = 5; mid = (4 + 5) // 2 = 4
- Check yourself 3, `hi = mid - 1`: 02-bug-hi-mid-minus-1.txt (search([1, 3, 5], 3) -> 1; search([1, 3, 5], 1) -> -1)
- Java's Arrays.binarySearch overflow, for years; fix lo + (hi - lo) / 2: source: Joshua Bloch, https://research.google/blog/extra-extra-read-all-about-it-nearly-all-binary-searches-and-mergesorts-are-broken/ ("The version of binary search that I wrote for the JDK contained the same bug", "after lying in wait for nine years or so", "int mid = low + ((high - low) / 2);")

# Practical 0
- 10-second limit: source: tools/lab TIME_LIMIT = 10
- 13/13 checks: 00-walk-p0-check-final.txt
- 40 and 20 reads, 20 and 19 rounds, 18 rounds going right: 00-reads-per-round.txt (x=-1: 20 rounds, 40 reads; x=999999: 19 rounds, 20 reads; 20 reads = 18 one-read rounds + 2 on the last)
- 18 = 19 - 1
- 2 reads a round for -1: 40 = 2 × 20 (00-reads-per-round.txt)
- 42 = 40 + 2
- 0 to 5 items: source: tools/lab small_cases (lists of range(6) lengths)
- task 4 trace of search([10, 20], 10): example: worked by hand, lo = 0, hi = 2, mid = (0 + 2) // 2 = 1, hi = 1 - 1 = 0
- task 5 trace of search([10], 15): example: worked by hand, lo = 0, hi = 1, mid = (0 + 1) // 2 = 0
- ~30 minutes: example: an estimate

# Lesson 3
- the list [2, 8, 8, 8, 12, 16, 23, 38, 56, 72], 8s at positions 1, 2, 3: 03-variants.txt (first 1, last 3, count 3 for x = 8)
- search returns 2, the middle copy, in 2 rounds: 03-search-dups.txt
- lower_bound(a, 8) = 1 in 4 rounds, final window lo = hi = 1: 03-lower-trace.txt
- upper_bound(a, 8) = 4 in 4 rounds: 03-upper-trace.txt
- 3 = 4 - 1
- last 8 at 3 = upper 4 - 1: 03-variants.txt (last 3)
- 10 would go at 4: 03-variants.txt (x = 10: lower 4, insert 4, count 0); a[3] = 8 < 10 < 12 = a[4]
- 24 in lesson 2's list: lower bound 6, bisect_left 6: 03-lower-24.txt; insort puts it at 6: 03-insort.txt
- the lower-bound trace of 24 has the same 4 rounds and moves as lesson 2's search trace: 03-lower-24.txt vs 02-trace.txt (no a[mid] equals 24, so the equal branch never runs)
- `<` swapped for `<=` returns 4 (upper bound's answer) and first -1; `<=` swapped for `<` returns 1 and last -1: 03-bug-le.txt
- 10,000 random lists, 120,000 queries, 0 mismatches against bisect: 03-vs-bisect.txt; buggy versions 80,120 mismatches each
- 120,000 = 10,000 × 12
- 12 values of x per list: source: vs_bisect.py loops over range(-1, 11) (the measurer's script, 03-vs-bisect.txt)
- lower_bound takes 19 or 20 rounds on a million; search 10 to 20, 1 for the value at mid: 03-rounds.txt
- 1,009 queries: 03-rounds.txt
- key= added in Python 3.10: source: https://docs.python.org/3.13/library/bisect.html ("Changed in version 3.10: Added the key parameter.")
- key not applied to x: source: same page ("the key function is not applied to the x value")
- insort is O(n): source: same page, Performance Notes ("The insort() functions are O(n) because the logarithmic search step is dominated by the linear time insertion step.")
- bisect_left partition: source: same page ("all(elem < x for elem in a[lo : ip]) ... all(elem >= x for elem in a[ip : hi])")
- events example, bisect_left 12 -> 1, bisect_right 12 -> 3, bisect_left 20 -> 3: 03-bisect-key-use.txt
- signatures with key=None: 03-bisect-key.txt
- bisect functions are in C: 03-bisect-builtin.txt (<built-in function bisect_left>, module _bisect)
- the docs build "is x there?" on bisect_left: source: https://docs.python.org/3.13/library/bisect.html#searching-sorted-lists (index(): "i = bisect_left(a, x)", "if i != len(a) and a[i] == x: return i")
- Check yourself 1, lower and upper bound of 13 are both 5: 03-thirteen.txt
- Check yourself 3, `hi = mid - 1`: 03-bug-hi-minus-1.txt (8 -> 1 as correct; 16 -> 4 instead of 5)
- `bisect` is `bisect_right`, `insort` is `insort_right`; insort puts a new equal key after, insort_left before: 03-insort-ties.txt

# Practical 1
- 100,000 times between 08:00:00 and 17:59:59, fixed seed: source: tools/lab, make_events (seed 2026, 28800 + int(36000 × random) seconds); 04-walk-p1-look.txt
- ~40 minutes: example: an estimate
- 179 events from 09:00:00 to 09:00:59: 04-walk-p1-count-minute.txt
- about a tenth: 10,000 = 100,000 / 10 (ten hours, 08:00 to 18:00); 10,099 measured: 04-walk-p1-count-hour.txt
- 17 reads at most per search on 100,000: source: lesson 1's worst case floor(log2 n) + 1, floor(16.61) + 1 = 17
- 4 events at 12:00:00: 04-walk-p1-count-noon.txt; with `<=` in lower_bound 0, and the hour 10,098 = 10,099 - 1 (one event at exactly 09:00:00: 04-walk-p1-grep-0900.txt): 04-walk-p1-break1-run.txt
- 10/14 passed and the first FAIL lower_bound([10], 10) returned 1: 04-walk-p1-break1-check.txt
- 100,000 events for 08:00:00 to 9:59:59 without the format check: 04-walk-p1-break2-run.txt
- the checker's lists: every list of 0-5 items from 10, 20, 30; 2,000 random lists of up to 60 numbers from 0 to 9: source: tools/lab, worker_p1 (combinations_with_replacement((10, 20, 30), n) for n in range(6); 2000 lists, randrange(61) long, randrange(10) values)
- 23/23 passed: 04-walk-p1-check-final.txt
- 38.5 ms read, 51.1 us searches, 18.5 ms scan: 04-load-vs-search.txt
- 360 ≈ 18.5 / 0.0511
- 2.08 = 38.5 / 18.5
