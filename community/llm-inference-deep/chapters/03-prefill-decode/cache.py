# cache.py: the story three times to llama-server's /completion, with the prompt cache on
import json, os, urllib.request
url = os.environ.get("LLAMA_URL", "http://127.0.0.1:8811")
prompt = open("prompt.txt").read().strip()
# the same story with its last sentence replaced. Run the script twice and the second run's 1st request
# computes 42 tokens: the cache then holds this changed story, which shares all but its end with the original.
# On two freshly started servers on the Mac the course was written on, the first 12-token request took 85-91 ms,
# and about 9 ms after that; the cause wasn't measured. If yours is slow once, run the script again.
variant = prompt[:prompt.rindex(".", 0, len(prompt) - 1) + 1] + " Then the fog rolled in and the lamp room fell silent."
def post(p):  # 16 greedy tokens; "cache_prompt": true lets the server reuse what it has cached
    body = json.dumps({"prompt": p, "n_predict": 16, "temperature": 0, "cache_prompt": True}).encode()
    req = urllib.request.Request(url + "/completion", body, {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))["timings"]
for name, p in [("1st same prompt", prompt), ("2nd same prompt", prompt), ("3rd, last sentence changed", variant)]:
    t = post(p)
    print(name, {k: t[k] for k in ("prompt_n", "prompt_ms")})
