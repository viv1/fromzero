# Postgres: Reading EXPLAIN in Depth

Your shop's **My orders** page asks Postgres for one customer's orders: 7 rows out of 2,000,000.

<iframe class="stage" src="chapters/_intro/anim-problem.html?frame=1" style="width:100%;height:180px;border:0" loading="lazy"></iframe>

It takes 148 ms on a Raspberry Pi 4, because Postgres goes through all 16,667 pages of the table to find them.

<iframe class="stage" src="chapters/_intro/anim-problem.html?frame=2" style="width:100%;height:180px;border:0" loading="lazy"></iframe>

The SQL looks fine. The reason is in the **plan**, and `EXPLAIN` shows it to you.

<iframe class="stage" src="chapters/_intro/anim-problem.html?frame=3" style="width:100%;height:180px;border:0" loading="lazy"></iframe>

One index later, the same query touches 13 pages and takes 0.414 ms.

<iframe class="stage" src="chapters/_intro/anim-problem.html?frame=4-5" style="width:100%;height:180px;border:0" loading="lazy"></iframe>
<script src="chapters/_shared/embed.js"></script>

Reading the plan is how you find out why a query is slow. This course teaches you to read one,
on a database you set up and break yourself, with every plan and number in it taken from real runs.

**You should know** how to write a `SELECT` with `WHERE`, `JOIN`, `GROUP BY` and `ORDER BY`, and how to run a command in a terminal. You don't need to
know Postgres: lesson 1 explains the few pieces reading a plan depends on (pages, indexes, the planner).

**By the end you'll be able to:**

- take a slow query from your app's logs, run `EXPLAIN ANALYZE` on it, and say which step costs the time and why;
- tell whether an index would help, which one, and prove it with before/after numbers;
- recognise when the planner guessed the row count wrong, and fix it;
- find the slowest queries of a running database before anyone reports them.

## How it works

Each **lesson** starts from an animated, step-by-step picture (press **Play**, or step with the arrow keys), then
explains in plain words, with optional **Go deeper** sections for the internals. Each **practical** has you do it
yourself on your own Postgres: requirements, a hint, a hidden solution, a "predict first" question and a part where
you **break it** on purpose. One script, `./lab`, does the rest:

- `./lab setup pN` gets what a practical needs that isn't its topic: the Postgres container, the data, the files it
  hands out. It says one line per step (every command and its output go to `lab.log`), and keeps what you
  already have.
- `./lab check pN` tells you whether your work is right. It only reads.
- `./lab reset pN` starts you at a practical with the earlier ones' solutions in place, after a Break it gone too
  far or a month away. It asks first, removes only the container and volume that `./lab setup` made (it labels them), and never
  touches your files.

All you need is **Docker** on macOS or Linux. Postgres 19 runs in a container that `./lab setup p0` starts.

## Path

| Lesson | Practical | You'll be able to |
|---|---|---|
| [1 · Why a query is slow](chapters/01-why-slow/concepts.md) | [0 · Your Postgres](labs/lab-00-your-postgres/index.html) | see a plan, and why the same query takes 148 ms or 0.414 ms |
| [2 · Reading a plan](chapters/02-reading-a-plan/concepts.md) | [1 · Where the time goes](labs/lab-01-where-the-time-goes/index.html) | find the node that costs the time; fix it with an index |
| [3 · How rows are found](chapters/03-how-rows-are-found/concepts.md) | | tell when an index is used, and when it rightly isn't |
| [4 · Estimates and joins](chapters/04-estimates-and-joins/concepts.md) | [2 · When the planner guesses wrong](labs/lab-02-when-the-planner-guesses-wrong/index.html) | spot a bad row estimate and the plan it causes; fix statistics and memory |
| [5 · In production](chapters/05-in-production/concepts.md) | [3 · Capstone: slow-query hunt](labs/lab-03-capstone-slow-query-hunt/index.html) | find and fix the slowest queries of a running app |

<details><summary>What your folder will look like</summary>

```diagram
 ~/pg-explain/
 ├── lab              the lab script: setup, check, reset (from Practical 0)
 ├── report.md        your capstone report (Practical 3)
 └── sql/             mounted in the container at /sql
     ├── shop.sql     creates and fills customers and orders
     ├── cities.sql   adds a city to every customer (Practical 2)
     └── app/         the app's three queries (Practical 3)
```
</details>
