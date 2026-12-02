# Practical N · <Name>

> **Goal:** <what they will have built, and what they'll have broken and fixed>.
>
> **Time:** ~NN minutes. **Where:** <files in ~/<ws>/<app>/ on your computer; commands on <machine> (`./on <machine>`)>. Read [lesson N](../../chapters/NN-<slug>/concepts.md) first.

```bash
./lab setup pN      # <only when pN has setup: one line on what it gets you>
```
Skipped a practical, or your lab is in a state you don't trust? `./lab reset pN` starts you here with the earlier
practicals' solutions in place (P0: leave this out; a practical before reset applies: leave it out).

<optional: a "keep a second terminal watching" tip>

## Task 1 · <Build the thing>
Write `<app>/<file>.yaml` **yourself** with these requirements:
- <requirement 1: names, labels, image/version, ports>
- <requirement 2>

<details><summary>Hint</summary>
<the shape, not the answer: which fields, which earlier file to copy from>
</details>

<details><summary>Solution</summary>

```yaml
# complete working answer
```
</details>

```bash
# apply + look commands; each followed by what to notice in the output
```

## Task 2 · <Observe the mechanism>
> **Predict first:** <a concrete question with a checkable answer>

```bash
# commands that reveal the answer
```
<explain what they saw>

## Task 3 · Break it
<a deliberate, realistic failure: typo, wrong config, dead component>
Find the cause using only <tool>, in this order: 1. ... 2. ... 3. ...
<the fix; insist the file is put back in sync with the live system>

## Check your work
```bash
./lab check pN
```

<details>
<summary><b>Go deeper: <see it at the lowest level></b></summary>
<look at the real files/rules/processes behind the abstraction>
</details>

**Next:** [lesson N+1 · <name>](../../chapters/NN-<slug>/concepts.md).
