# Evidence

All captures of lessons 1-2 were re-run on the Mac's GPU (Metal, the default) with the commands the pages give;
P0's walk (04-walk-p0-*) ran on the CPU in batch 1, and the outputs P0 shows from a llama-server were re-captured on
the GPU (04-gpu-p0-*.txt). Token probabilities differ from the CPU runs by at most 0.001 (01-loop-greedy.txt vs its batch 1 version).

# Front page
- 36 tokens for the typed question with its chat template: 01-chat-template-tokens.txt
- 151,936 candidates (vocabulary): 01-model-info.txt (n_vocab)
- 0.395 for ' Paris': 01-next-token.txt
- 8 tokens in the answer: 03-with-template.txt (completion_tokens: 8) = the 7 tokens of the text (00-answer-tokens.txt)
  + the end token
- 630 million weights: 01-model-info.txt (model params = 630.17 M)

# Lesson 1
- 200: example: the 200-token reply in Check yourself 1
- 5 tokens for "The capital of France is": 01-tokenize-2.txt
- 151,936 = n_vocab: 01-model-info.txt
- 630.17 M parameters, 1.17 GiB, 16 bits per weight, 24 layers, 896 numbers per token, 8192 context: 01-model-info.txt
- 2 = 16 / 8                                         bytes per weight
- 0.395, 0.096, 0.531, 0.200: 01-loop-greedy.txt / 01-next-token.txt
- 12 tokens generated: 01-loop-greedy.txt
- 7 tokens for the bare question, 36 with the template: 01-chat-template-bare-tokens.txt, 01-chat-template-tokens.txt
- 29 = 36 - 7
- 151644, 151645 (<|im_start|>, <|im_end|>): 01-chat-template-tokens.txt, 01-model-info.txt
- 15 tokens for "Schadenfreude 12345678 ☕", 8 digits one token each, ☕ two tokens: 01-tokenize-4.txt
- 3 tokens for "unbelievably": 01-tokenize-3.txt
- 1 token for "Hello": 01-tokenize-1.txt
- ☕ is 3 bytes in UTF-8 (E2 98 95): source: https://www.compart.com/en/unicode/U+2615
- "plausible, not true": the greedy text says Paris is "the largest city in Europe" (01-loop-greedy.txt steps 6-9);
  it is not (Istanbul and Moscow are larger): source: https://en.wikipedia.org/wiki/List_of_largest_cities_of_Europe
- 0.792 for ' in' at step 8: 01-loop-greedy.txt

# Lesson 2
- 2024: source: https://arxiv.org/abs/2407.01082 (the min-p paper's year)
- the 10 candidates after "Once upon a time, there was a" and their probabilities: 02-probs-raw.txt,
  02-probs-shaped-temp1.txt (identical)
- 0.344: sum of the 10 listed: 02-probs-raw.txt
- 151,926 = 151,936 - 10
- 0.326, 0.187 at temperature 0.5; 0.017 at 1.5: 02-probs-shaped-temp0.5.txt, 02-probs-shaped-temp1.5.txt
- 1.73 ≈ (0.075 / 0.057) * (0.075 / 0.057)                        temperature 0.5 squares the ratio
- 1.74 ≈ 0.326 / 0.187
- 0.172 = 0.075 + 0.057 + 0.040                       top-k 3 keeps these three
- 0.436 ≈ 0.075 / 0.172                               vs 0.437 captured (rounding of the three inputs)
- 0.437, 0.332, 0.231: 02-probs-shaped-topk3.txt
- 0.904 ≈ 0.075 / 0.083                               top-p 0.9: what the kept set adds up to
- 0.0075 = 0.1 × 0.075                                min-p 0.1: the threshold
- 0.455 ≈ 0.075 / 0.165                               min-p 0.1: what the kept tokens add up to
- 0.165, 0.083: 02-probs-shaped-minp0.1.txt, 02-probs-shaped-topp0.9.txt
- defaults temperature 0.8, top_k 40, top_p 0.95, min_p 0.05, and the order of the samplers: 02-server-defaults.txt,
  02-completion-help-sampling.txt
- seeds: temp 0 runs identical (02-seed-temp0-a.txt, 02-seed-temp0-b.txt); seed 1 twice identical
  (02-seed-t08-s1-a.txt, 02-seed-t08-s1-b.txt); seed 2 different: 02-seed-t08-s2.txt
- 30 tokens per run (-n 30): 02-seed-temp0-a.txt
- finish_reason stop / length; max_tokens 1 and 3; 2 completion tokens: 02-stop-eos.txt, 02-stop-limit.txt,
  02-stop-limit-3.txt
- softmax formula: source: https://en.wikipedia.org/wiki/Softmax_function
- top-p (nucleus sampling): source: Holtzman et al., "The Curious Case of Neural Text Degeneration",
  https://arxiv.org/abs/1904.09751
- min-p: source: Nguyen et al., "Turning Up the Heat: Min-p Sampling", https://arxiv.org/abs/2407.01082
- the samplers and their order in llama.cpp: source: tools/completion/README.md and tools/server/README.md in
  llama.cpp, https://github.com/ggml-org/llama.cpp/tree/master/tools/server

# Practical 0
- 1,266,425,696 bytes: 00-download-sizes.txt
- 1.27 ≈ 1266425696 / 1000000000                     GB
- 3.5 ≈ 1266425696 / 100000 / 3600                    hours at 100 KB/s
- 17 ≈ 16889601 / 1000000                            MB, the llama.cpp tarball: 00-download-sizes.txt
- 8811: source: tools/lab (PORT)
- 8812: source: tools/lab (PORT + 1, the check's own server)
- 2048: source: tools/lab (-c 2048)
- 5 candidates per step: source: the solution's n_probs (probs.py)
- 40 tokens, stop_type limit; 8 tokens, finish_reason stop: 03-no-template.txt, 03-with-template.txt
- --temp 5 --top-k 1 gives the greedy text: 03-topk1.txt = 03-temp0.txt

# Lesson 3
All lesson 3 runs: llama.cpp b12774 on the Mac's GPU (Metal, the default; 05-metal-devices.txt: MTL0 Apple M4 Pro),
except the CPU column of the GPU-vs-CPU table (`-dev none`, 10 threads: 05-bench-cpu.txt, 05-bench-ub1-cpu.txt).
- 487 tokens in the prompt: 05-prompt-count.txt; first tokens 'The', ' l', 'ighthouse': 05-prompt-first-tokens.txt
- first new tokens ' The', ' apprentice', ' looked', ' at': 05-first-new-tokens.txt, 05-new-tokens-split.txt
- 66 ms prefill, 0.14 ms per prompt token, 7,327 tokens a second; 5.40 ms per new token, 63 runs in 340 ms: 05-ttft.txt
  (66.47 ms / 487 tokens, 7327.05 t/s; 340.00 ms / 63 runs, 5.40 ms per token); repeats 05-ttft-1..3.txt: 65.98-66.28 ms
- 40 ≈ 5.40 / (66.47 / 487)                          decode vs prefill, per token
- 64 new tokens asked (-n 64), 63 decode runs: 05-ttft.txt; the first new token comes out of the prompt's pass (lesson 1)
- 7,901 and 185 tokens a second on the GPU (pp512 7901.40, tg128 185.31): 05-bench.txt
- 43 ≈ 7901.40 / 185.31                               animation: prefill vs decode
- 1,572 and 189 on the CPU (pp512 1571.81, tg128 189.25): 05-bench-cpu.txt; 241 with -ub 1 on the CPU: 05-bench-ub1-cpu.txt
- 5 ≈ 7901.40 / 1571.81                               GPU vs CPU prefill (5.03)
- 251 tokens a second with one token per batch (-ub 1): 05-bench-ub1.txt; 512 is llama-bench's default n_ubatch
  (05-bench-help.txt; 05-bench-ub-sweep.txt row ub 512: 7742.88)
- why prefill is fast ("tokens processed together"): 05-bench-ub1.txt, 05-bench.txt: -ub 1 drops pp512 from 7,901 to
  251; on the CPU 1,572 to 241
- 30 ≈ 7901.40 / 251                                 "thirty times slower" (31.5)
- 1,782, 5,169 and 7,743 at -ub 8, 64, 512: 05-bench-ub-sweep.txt (1781.50, 5169.36, 7742.88)
- runs differ by 1-2%: fp16 pp512 7,901 (05-bench.txt), 7,810 (06-bench-quants.txt), 7,729 (07-report-gpu.txt). 1.2% = 1 - 7810/7901, 2.2% = 1 - 7729/7901
- 183 ≈ 270.77 × 0.675710816                         GB/s implied for Q8_0 (06-bench-quants.txt, 06-sizes.txt)
- 140 ≈ 284.48 × 0.491400032                         GB/s implied for Q4_K_M
- decode limited by bandwidth: GPU and CPU decode 185 vs 189 (05-bench.txt, 05-bench-cpu.txt) while prefill differs 5x;
  the same unified memory for both: guide.toml machine; Q8_0 test below
- 1.17 GiB weights read per token: 05-bench.txt size column; 1,266,425,696 bytes: 00-download-sizes.txt
- 235 ≈ 185.31 × 1.266425696                         GB/s if every token reads the whole file
- 273 GB/s: source: Apple, MacBook Pro (14-inch, M4 Pro or M4 Max, 2024) tech specs, "273GB/s memory bandwidth" for
  M4 Pro, https://support.apple.com/en-us/121553 ; the machine: guide.toml machine (sysctl, batch 1)
- n_layer 24, n_head 14, n_head_kv 2, head size 64, n_embd_k_gqa = n_embd_v_gqa = 128: 05-model-shape.txt
- 128 = 2 × 64                                        KV heads × head size
- 7 = 14 / 2                                           query heads per KV head
- 12,288 = 2 × 24 × 128 × 2                            bytes per token: K and V × layers × 128 numbers × 2 bytes (f16)
- 12 = 12288 / 1024                                    KiB per token
- 24 = 2048 × 12288 / 1048576                          MiB at -c 2048: llama.cpp prints 24.00 MiB, 05-kv-2048.txt
- 96 = 8192 × 12288 / 1048576                          MiB at -c 8192: 05-kv-8192.txt
- 384 = 32768 × 12288 / 1048576                        MiB at -c 32768: 05-kv-32768.txt
- K and V half each (12.00 + 12.00 MiB): 05-kv-2048.txt
- 1,202 MiB model: 06-quantize-q8_0.txt "model size = 1202.09 MiB"; on the GPU llama.cpp splits it 942 (MTL0) + 259 (Host)
  in its memory breakdown (05-kv-2048.txt)
- 185, 184, 175, 171 tokens a second at 0, 512, 2048, 4096 tokens already in the cache: 05-bench-depth.txt
- 8 ≈ (185.46 - 170.97) / 185.46 × 100               percent slower at 4,096
- 0.52 ≈ 4096 / 7901.40                              seconds to re-read 4,096 tokens at pp512's speed
- 5.8 ≈ 1000 / 170.97                                ms per token at depth 4096
- the prompt-cache output shown (487 tokens in 82.688 ms, 1 in 6.619 ms, 12 in 9.119 ms): 09-server-cache-fresh.txt,
  a freshly started server (port 8811, -c 2048, GPU), with the page's cache.py (09-server-cache-script.txt, the file
  chapters/03-prefill-decode/cache.py; same requests as 05-server-cache-script.txt, prints only prompt_n and prompt_ms); the comments in cache.py were added after the run, the code is the one that ran
- the 2nd and 3rd runs compute 42 tokens first: 09-server-cache-fresh.txt, 05-server-cache-rounds.txt
- the earlier slow first 12-token requests, 85 and 91 ms, then 8.7 ms: 05-server-cache.txt (85.273), 05-server-cache-rounds.txt
  (90.813, then 8.722 and 8.793); the validation's fresh server: 10.765 then 8.448 (09-validation-server-cache.txt).
  Why: not measured, the page says so
- 184, 271, 284 tokens a second; 1.17 GiB, 638.74 MiB, 462.96 MiB: 06-bench-quants.txt (decode test, one
  llama-bench run over the three files; tg128 184.49, 270.77, 284.48)
- 53 ≈ 675710816 / 1266425696 × 100                  percent of fp16's bytes (06-sizes.txt)
- 1.47 ≈ 270.77 / 184.49
- 1.9 ≈ 1266425696 / 675710816
- "most, not all": 06-bench-quants.txt: 53% of the bytes decodes 1.47 times, not 1.9 times, faster; the page
  doesn't say what the rest of the step costs (not measured)
- GQA, 2023: source: Ainslie et al., "GQA: Training Generalized Multi-Query Transformer Models", https://arxiv.org/abs/2305.13245;
  Qwen2 uses it: Qwen2 technical report, https://arxiv.org/abs/2407.10671
- 288 = 384 - 96                                     MiB, Check yourself 2
- 20: example: the 20-page contract in Check yourself 1
- 1.27 ≈ 1266425696 / 1000000000                     GB, the file

# Lesson 4
All lesson 4 runs: llama.cpp b12774 on the Mac's GPU (Metal, the default); quantized with llama-quantize from the
fp16 file (06-quantize-*.txt).
- example block 0.12, -0.40 ..., d 0.00315, q 38, -127, 10, 86, -25, 111, -60, 3, error 0.0015: 06-example-block.txt
  (script: 06-example-block-script.txt)
- 8 weights: example: the made-up block; a real one has 32
- 127 = 2 ** 7 - 1                                    the largest 8-bit value Q8_0 uses: source: quantize_row_q8_0_ref,
  d = amax / ((1 << 7) - 1), qs = roundf(x * id); dequantize_row_q8_0: qs * d,
  https://raw.githubusercontent.com/ggml-org/llama.cpp/master/ggml/src/ggml-quants.c
- 32 weights per Q8_0 block, 256 per Q4_K block, Q6_K 210 bytes per 256 weights: source: ggml-common.h
  (one fp16 scale for Q8_0; 12 bytes of 6-bit scales and mins and 2 fp16 numbers for Q4_K) (block_q8_0, block_q4_K, block_q6_K, QK8_0, QK_K),
  https://raw.githubusercontent.com/ggml-org/llama.cpp/master/ggml/src/ggml-common.h
- 34 = 2 + 32                                         bytes per Q8_0 block
- 8.5 = 34 × 8 / 32                                   bits per weight
- 144 = 2 × 2 + 12 + 128                              bytes per Q4_K block
- 4.5 = 144 × 8 / 256
- Q4_K_M uses Q6_K for some attn_v and ffn_down tensors and the output: source: llama_tensor_get_type_impl,
  https://raw.githubusercontent.com/ggml-org/llama.cpp/master/src/llama-quant.cpp
- 8.5027 and 6.1628 bits per weight, 638.74 and 462.96 MiB, 1202.09 MiB fp16: 06-quantize-q8_0.txt, 06-quantize-q4_k_m.txt
- 145 of 291 tensors fell back: 06-quantize-q4_k_m.txt; "ncols 896 not divisible by 256 (required for type q4_K)
  -> falling back to q5_0": 06-quantize-fallback.txt
- 3.5 = 896 / 256
- 12 q4_K, 133 q5_0, 12 q6_K, 13 q8_0, 121 f32 tensors: 06-quantize-q4_k_m-types.txt
- 291 = 12 + 133 + 12 + 13 + 121
- quantizing took under a second (566 ms, 709 ms): 06-quantize-q8_0.txt, 06-quantize-q4_k_m.txt
- 1,266,425,696, 675,710,816, 491,400,032 bytes: 06-sizes.txt
- 1,266 ≈ 1266425696 / 1000000                        MB
- 676 ≈ 675710816 / 1000000
- 491 ≈ 491400032 / 1000000
- 53 ≈ 675710816 / 1266425696 × 100
- 39 ≈ 491400032 / 1266425696 × 100
- prefill 7,810, 7,630, 6,992; decode 184, 271, 284 tokens a second: 06-bench-quants.txt
- 2 ≈ (1 - 7630.36 / 7810.07) × 100                 percent, Q8_0 prefill below fp16
- 10 ≈ (1 - 6991.71 / 7810.07) × 100                percent, Q4_K_M
- prefill is arithmetic, not reading: lesson 3 (05-bench.txt vs 05-bench-cpu.txt); why quantized files prefill a little slower: not measured, the page doesn't say
- perplexity 14.18, 14.21, 14.83 over 40 chunks of 512 tokens: 06-ppl-fp16.txt, 06-ppl-q8_0.txt, 06-ppl-q4_k_m.txt
  (14.1759, 14.2080, 14.8279; the KLD runs' "Mean PPL(base)" is 14.1489: the page quotes the standalone runs, and
  the KLD runs' own ratios in brackets)
- 20,480 = 40 × 512                                   tokens scored
- 0.2 ≈ (14.2080 / 14.1759 - 1) × 100                 percent higher, Q8_0
- 4.6 ≈ (14.8279 / 14.1759 - 1) × 100                 percent higher, Q4_K_M
- 0.4 ≈ (14.207969 / 14.148869 - 1) × 100            KLD run, Q8_0
- 4.8 ≈ (14.827854 / 14.148869 - 1) × 100            KLD run, Q4_K_M
- same top token 98.5% (Q8_0), 91.2% (Q4_K_M): 06-kld-q8_0.txt, 06-kld-q4_k_m.txt ("Same top p: 98.539", "91.186")
- 11 ≈ 100 / (100 - 91.186)                         one token in eleven differs
- KLD 0.00072 and 0.029: 06-kld-q8_0.txt, 06-kld-q4_k_m.txt (Mean KLD 0.000717, 0.028848)
- 40 ≈ 0.028848 / 0.000717                            times
- WikiText-2 test set, 4.7 MB zip: 06-wikitext-size.txt (4,721,645 bytes); 4.7 ≈ 4721645 / 1000000
- WikiText-2 (Wikipedia articles): source: Merity et al., "Pointer Sentinel Mixture Models", 2016,
  https://arxiv.org/abs/1609.07843
- answers: all three identical: 06-answer-fp16.txt, 06-answer-q8_0.txt, 06-answer-q4_k_m.txt.
  All three say the sky "reflects sunlight": wrong; the cause is Rayleigh scattering: source:
  https://en.wikipedia.org/wiki/Rayleigh_scattering
- fp16 memory at -c 8192, last breakdown printed: MTL0 1350 = 942 + 96 + 311, Host 274 = 259 + 0 + 15: 05-kv-8192.txt, 06-kv-fa-8192.txt
- Q4_K_M memory at -c 8192: MTL0 781 = 373 + 96 + 311, Host 104 = 89 + 0 + 15: 06-mem-q4-8192.txt
- q8_0 cache at -c 8192: MTL0 1305 = 942 + 51 + 311, Host 274: 06-kv-q8-8192.txt
- why the last breakdown: each run prints two (two load passes); model and context are equal in both, Host compute differs: 05-kv-8192.txt
- 1,201 = 942 + 259                                   MiB of fp16 weights (GPU + Host)
- 462 = 373 + 89                                      MiB of weights, Q4_K_M
- 326 = 311 + 15                                      compute buffers
- 1,624 = 1350 + 274
- 885 = 781 + 104
- 1,579 = 1305 + 274
- 51 ≈ 96 × 8.5 / 16                                  MiB: q8_0 cache vs f16
- 25.50 MiB each for K and V: 06-kv-q8-8192.txt
- 45 = 96 - 51
- "quantized V cache requires flash_attn to be enabled", "unable to create context", exit 1: 06-kv-q8-nofa.txt
- flash attention speed: not quoted: 06-bench-fa.txt prints "state_read_data: incompatible V transposition" and
  "failed to restore kv cache" before its fa 1 rows at depth 4096
- flash attention: source: Dao et al., "FlashAttention", 2022, https://arxiv.org/abs/2205.14135
- 2022: source: the FlashAttention paper above
- 32768, 8192, 384.00 MiB: 06-mem-q4-32768.txt ("n_ctx_seq (32768) > n_ctx_train (8192) -- possible training
  context overflow")
- 12 KiB per token, 24/96/384 MiB: 05-kv-2048.txt, 05-kv-8192.txt, 05-kv-32768.txt (lesson 3)
- missing chat template: P0 task 5 (03-no-template.txt)
- 1.54 ≈ 284.48 / 184.49                              decode, Q4_K_M vs fp16 (06-bench-quants.txt)
- 0.0063 ≈ 0.8 / 127                                  Check yourself 1 (example: a block whose largest weight is 0.8)
- 31.75 = 0.2 / 0.8 × 127
- 32: example: Check yourself 1, 31.75 rounded
- 0.8, 0.2: example: Check yourself 1
- 1,000: example: the free memory in Check yourself 2
- perplexity = e ** (mean negative log-probability of each real next token): source:
  https://en.wikipedia.org/wiki/Perplexity and tools/perplexity/README.md,
  https://github.com/ggml-org/llama.cpp/blob/master/tools/perplexity/README.md
- 210 bytes per Q6_K block: source: ggml-common.h (above)
- 2016: source: Merity et al., arXiv 1609.07843 (above)
- the story shipped with lesson 3 is the measured prompt file, copied unchanged from measure-3 (checked with cmp); its count: 05-prompt-count.txt
- 145 fallbacks, all ncols 896: 133 to q5_0, 12 to q8_0: 06-quantize-fallback-count.txt
- 384 MiB cache at -c 32768 vs 462 MiB Q4_K_M weights: 06-mem-q4-32768.txt, 06-mem-q4-8192.txt (254 + 208)
- tiles, scores not stored at once: source: Dao et al., FlashAttention, https://arxiv.org/abs/2205.14135

# Practical 1 (capstone)
All P1 measurements on the Mac's GPU (Metal), run outside the sandbox with absolute paths (the captures' first lines);
the table from report.py over those outputs: 07-report-gpu.txt. The walk (lab-walker, inside the sandbox) checked the
commands, the lab script and the checker; its numbers are the CPU's and are not quoted.
- 4.7 MB WikiText-2 zip: 06-wikitext-size.txt; URL as in llama.cpp's scripts/get-wikitext-2.sh:
  https://github.com/ggml-org/llama.cpp/blob/master/scripts/get-wikitext-2.sh ; checksum in tools/lab (WIKI_SHA)
- WikiText licence CC BY-SA: source: https://huggingface.co/datasets/Salesforce/wikitext (licence metadata cc-by-sa-3.0 and gfdl; text: CC BY-SA 4.0)
- 1202.09 and 462.96 MiB, 16.0018 and 6.1628 BPW: 06-quantize-q4_k_m.txt; 638.74 MiB Q8_0: 06-quantize-q8_0.txt
- 53 ≈ 675710816 / 1266425696 × 100                  percent, Q8_0 (06-sizes.txt)
- 39 ≈ 491400032 / 1266425696 × 100                  percent, Q4_K_M
- 28 ≈ 4.5 / 16 × 100                                percent, if Q4_K_M were all Q4_K
- 512 and 128 tokens, 3 repetitions: example: the benchmark settings of lessons 3 and 4 (05-bench.txt)
- 24, 96, 384 MiB, 12 KiB per token: 05-kv-2048.txt, 05-kv-8192.txt, 05-kv-32768.txt (lesson 3)
- the cache's size doesn't depend on the weights' type: 06-mem-q4-8192.txt (Q4_K_M) and 05-kv-8192.txt (fp16) both 96.00 MiB, K (f16), V (f16)
- 40 chunks of 512 tokens, 60 tokens: example: lesson 4's settings (06-ppl-*.txt, 06-answer-*.txt)
- the table: 07-report-gpu.txt; inputs: 07-bench-jsonl.txt, 06-ppl-fp16.txt, 06-ppl-q8_0.txt, 06-ppl-q4_k_m.txt, 07-ppl-q2_k.txt, 06-answer-*.txt,
  07-answer-q2_k.txt, kv lines of 05-kv-2048.txt, 06-mem-q4-8192.txt, 06-mem-q4-32768.txt
- the prompt file gives the same fp16 answer as lesson 4's $'...' prompt: 07-answer-fp16-file.txt vs 06-answer-fp16.txt
- speeds differ a few percent between runs: 07-bench-jsonl.txt vs 06-bench-quants.txt (fp16 decode 185.70 vs 184.49)
- sizes match exactly on another run: 08-walk-p1-report-3files.txt (walk, CPU) has 1266, 676, 491 MB like 07-report-gpu.txt
- the check output: 10-walk-p1-check-after.txt (22/22, after the checker was strengthened; before: 08-walk-p1-check-after.txt, 20/20)
- 885 MiB for Q4_K_M at -c 8192: lesson 4 (06-mem-q4-8192.txt: 781 + 104)
- 1,100 MiB: example: the budget of the pick (changed from lesson 4's 1,000 so the capstone asks something new)
- Q8_0 measured at -c 8192: 908 MiB on MTL0 (500 + 96 + 311) + 152 Host = 1,060: 09-mem-q8-8192.txt (the validation got
  the same)
- 0.2% and 4.6% above fp16's perplexity: lesson 4 (06-ppl-q8_0.txt, 06-ppl-q4_k_m.txt, 06-ppl-fp16.txt)
- 2.625 = 84 × 8 / 256                               Q2_K bits per weight: block_q2_K is 16 bytes of scales + 64 of quants + 2 fp16 (d, dmin) = 84 bytes per 256 weights: source: ggml-common.h, https://raw.githubusercontent.com/ggml-org/llama.cpp/master/ggml/src/ggml-common.h
- 84 = 16 + 64 + 2 × 2
- 390.28 MiB, 5.1953 BPW, 145 of 291 fallbacks, 415,182,688 bytes: 07-quantize-q2_k.txt
- 16 ≈ (1 - 415182688 / 491400032) × 100             percent smaller than Q4_K_M
- 415 ≈ 415182688 / 1000000                          MB
- 14 ≈ (16.2309 / 14.1759 - 1) × 100                 percent higher perplexity than fp16 (07-ppl-q2_k.txt, 06-ppl-fp16.txt)
- Q2_K's answer: 07-answer-q2_k.txt
- 48 = 4194304 × 12288 / 1073741824                  GiB of cache at -c 4194304
- 45,000 MiB the GPU may use: 05-metal-devices.txt ("MTL0: Apple M4 Pro (45000 MiB, 44999 MiB free)")
- the out-of-memory error with -fit off: 07-ctx-4m-fit-off.txt (the tool's exit code was 1)
- -fit is on by default, "whether to adjust unset arguments to fit in device memory": 07-fit-help.txt
- with fit on, the same -c ran, load time 9401.76 ms: 07-ctx-4m-fit-on.txt; 104.98 ms at -c 8192: 07-ctx-8192.txt.
  What -fit changed, measured with -v: 09-ctx-4m-fit-on-v.txt ("projected to use 56254 MiB of device memory vs. 44999
  MiB of free device memory", "context size set by user to 4194304 -> no change", 19 of 25 layers on MTL0; final
  breakdown Host context 12288 MiB; load time 6155.39 ms, eval 144.31 ms; exit code 0)
- 6 to 9 seconds: 6155.39 (09-ctx-4m-fit-on-v.txt), 9401.76 (07-ctx-4m-fit-on.txt); about 150 ms: 144.31, 161.57
- 56,000 MiB: 56254 = 942 + 49152 + 6160 (09-ctx-4m-fit-on-v.txt, the first breakdown with all layers on the GPU)
- 0.012 ≈ 12288 / 1048576                            MiB per token of cache
- on the CPU it ran: 09-validation-c4194304-cpu.txt (the validation's walk, -c 4194304 -fit off -dev none: load
  5152.99 ms, exit 0)
- 8,192 tokens trained: 07-ctx-4m-fit-off.txt ("model was trained on only 8192 context tokens")
- Q2_K's fallbacks: 121 to q4_0, 24 to q5_0: 07-quantize-q2_k-fallback.txt
- 121, 24: 07-quantize-q2_k-fallback.txt
- 162 ≈ 161.57                                       ms, the one token at -c 4194304 (07-ctx-4m-fit-on.txt)
- 7 ≈ 7.25                                           ms at -c 8192 (07-ctx-8192.txt)
- 4.6% above fp16: lesson 4 (06-ppl-q4_k_m.txt, 06-ppl-fp16.txt)
- the 8-bit cache runs without -fa (default auto): 06-kv-q8-default-fa.txt (it ran: eval time 8.16 ms; -v wasn't used, so "turned on" is inferred: a quantized V cache can't run without flash attention, 06-kv-q8-nofa.txt); fa auto: 06-mem-q4-32768.txt (flash_attn = auto, flash-attention kernels loaded)
- 1,061 = 639 + 96 + 326                             MiB, Q8_0 at -c 8192, an estimate (said so on the page): weights 638.74 MiB (06-quantize-q8_0.txt), cache and buffers as fp16's (05-kv-8192.txt)
- 1,624 MiB fp16 at -c 8192: lesson 4 (05-kv-8192.txt: 1350 + 274)

# Fixes after the validation (2026-11-29)
- what depends on the machine: CPU walks give (08-walk-p1-report-3files.txt) perplexity 14.1747 / 14.2517 / 14.8644 and `no` for q4_k_m:
  08-walk-p1-report-3files.txt (the author's CPU walk) and 09-validation-report-3files-cpu.txt (the validation's);
  the GPU gives 14.1759 / 14.2080 / 14.8279 and yes (07-report-gpu.txt)
- Q4_K_M's CPU answer "...which contains all colors of the spectrum.": 09-validation-p1-quality-cpu.txt
- prefill on the CPU about twice between files (1603 / 3365 / 1873): 09-validation-report-3files-cpu.txt; Q2_K prefills
  faster than Q4_K_M on the GPU (7464 vs 7078): 07-report-gpu.txt
- memory table rounding: 1,201 + 96 + 326 = 1,623 against 1,624 = 1350 + 274 (05-kv-8192.txt); 885 = 781 + 104
  (06-mem-q4-8192.txt); 1,579 = 1305 + 274 (06-kv-q8-8192.txt)
- lesson 2: ' farmer' listed before ' very' (tied at 0.025): 02-probs-raw.txt; the sampler chain penalties, dry,
  top_n_sigma, then top_k...: 02-server-defaults.txt (top_n_sigma -1.0: off)
- animations: lesson 1 step values 39.5 / 9.6 (01-loop-greedy.txt: 0.395, 0.096), 9.1 (0.091), 21.5 (0.215); lesson 2
  top-k 43.7 (02-probs-shaped-topk3.txt: 0.437) and the order farmer, very (02-probs-shaped-*.txt)
- Practical 0's setup output without a pre-download: 09-validation-p0-setup.txt; downloads/ holds the
  llama.cpp archive: tools/lab (setup p0); ./lab reset p0: 09-validation-p0-reset-yes.txt
- ./lab reset p1 writes p0's tokens.sh and probs.py: 09-validation-p1-reset-yes.txt; tools/lab reset()
  moves COURSE_FILES (tokens.sh, probs.py, report) and the quantized files
- the one-line apply-template command works, the wrapped one gives a 400: 09-validation-p0-apply-oneline.txt,
  09-validation-p0-apply-wrapped.txt
- 488 = 487 + 1
