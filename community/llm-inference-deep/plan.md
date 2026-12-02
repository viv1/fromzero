# Plan: How LLM Inference Works: a Deep Dive with llama.cpp
shape: deep dive
starting point: new to it
goal: explain, with numbers measured on this Mac, what happens when a model answers: how text becomes tokens, the one-token-at-a-time loop and how sampling picks each token, why prefill and decode run at such different speeds, what the KV cache holds and how much memory it takes, and what quantization does to a model's size, speed and answers

## Lessons
1. What happens when a model answers
2. Picking each token: the loop and sampling
3. Prefill and decode, and the KV cache
4. In production: quantization and fitting a model in memory

## Practicals
0. Your llama.cpp, token by token
1. Your inference report card

## Outline details

Who it's for: can program and has used chat assistants; knows nothing about how a model produces text. Kept short
and focused.

- Lesson 1. The problem: a chat reply streams in piece by piece; why, and what is the model doing? The idea: the
  model only ever guesses the next piece of text, then the loop repeats. Then only what the rest needs: tokens and
  the tokenizer, vocabulary, weights, the model as a function from tokens to a score for every possible next token.
  Animation: prompt → tokens → one forward pass → one new token appended → loop.
- Lesson 2. Logits → probabilities (softmax); greedy, temperature, top-k, top-p, min-p; seeds; why the same prompt
  gives different answers; stop conditions (end-of-sequence token, max tokens). Animation: one step's probability
  bars reshaped by temperature / top-k / top-p, then the pick.
- P0 (after lesson 2). `./lab setup p0` downloads the pinned llama.cpp macOS arm64 release and the model into the
  practicals' folder and checks they run. Tasks: tokenize your own text and count tokens; greedy vs sampled
  generation; look at the top candidate tokens and their probabilities at each step; predict temperature 0 vs high.
  Break it: an absurd sampling setting / missing chat template.
- Lesson 3. Prefill (all prompt tokens at once, compute-bound) vs decode (one token at a time, reads all weights per
  token, memory-bandwidth-bound); the KV cache (keys and values of earlier tokens), its size formula checked against
  what llama.cpp reports; time to first token, tokens per second. Animation: one wide pass over the prompt, then
  narrow one-token steps while the cache grows.
- Lesson 4 (short). Quantization first (Q8_0, Q4_K_M: block quantization, scales; size, decode speed, answer
  quality), then the memory budget (weights + KV cache × context; KV-cache quantization, flash attention); the
  gotchas briefly (out of memory, context beyond training length, wrong chat template).
- Capstone, P1 (after lesson 4, covers lessons 3-4). From an empty folder: quantize the 16-bit model yourself
  (llama-quantize) to Q8_0 and Q4_K_M; measure size, prefill/decode speed (llama-bench), KV-cache memory at three
  context lengths, answer quality (llama-perplexity + a fixed greedy prompt); a small Python script gathers one
  table. Break it: a context too large; an extreme quantization (Q2_K).

Lab setup: L, just this Mac. llama.cpp v1.1.0 = build b12774 (the stable release's build; newest nightly at the
time: b12835), the official prebuilt macOS arm64 release, sha256 70311c47...814d, downloaded into the practicals'
folder; no Homebrew, no system install. Model: Qwen/Qwen2.5-0.5B-Instruct-GGUF, file
qwen2.5-0.5b-instruct-fp16.gguf (1,266,425,696 bytes, sha256 8e0ae260...f3fc), Apache-2.0, not gated, no login;
quantized by the learner in the capstone (Q8_0, Q4_K_M, Q2_K: about 2.9 GB on disk in all). Chosen over the 1.5B
(3.56 GB fp16, about 7.3 GB with its quantizations) to stay under the 5 GB budget on disk too, and because this
machine's connection could not fetch 3.56 GB in a session. llama-server: 127.0.0.1, port 8811 (`./lab stop`
stops it; the checker uses 8812 when yours isn't running). Workspace: ~/llm-inference-deep/ (llama/, models/). Its licence is stated on the page where it's downloaded. Language: shell,
small stdlib Python scripts only where a measurement needs one.

If llama-server is needed (token probabilities, only when no command-line tool shows them): it listens on
127.0.0.1 only, and the lab script stops it (`./lab reset`, and a clear stop step).

Verification: every command run on this Mac in `.fz/scratch/llm-inference-deep/`, outputs in `captures/`, each
practical walked from a fresh setup. Reviewer: on, every batch. Stops: after lessons 1-2 + P0; after lessons 3-4;
after the capstone and the whole-course review.

## Promises
(none open: both capstone promises are kept in Practical 1, task 1 and task 6)
