# @Author: Ibrahim Bashir
# @Date: 26 December 2026
# @Version: 1.0.0
# Asks the local model for one reply.

import json
import urllib.request

MODEL = "qwen2.5-coder:3b"
# 127.0.0.1 means "this computer". Nothing is sent over the internet.
URL = "http://127.0.0.1:11434/api/generate"
TIMEOUT_SECONDS = 120


def ask(prompt, max_tokens, temperature):
    """Send one prompt and return the reply in the shape our pipeline expects."""
    body = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,  # send the whole answer at once
        "options": {"num_predict": max_tokens, "temperature": temperature},
    }
    request = urllib.request.Request(
        URL, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    # An empty ProxyHandler stops any system proxy from seeing the request.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
        data = json.load(response)
    return {
        "text": data["response"],
        "input_tokens": data.get("prompt_eval_count", 0),
        "output_tokens": data.get("eval_count", 0),
        "done_reason": data.get("done_reason", "stop"),
    }


# Run with: python -m harness.ollama
if __name__ == "__main__":
    print(ask("Say hello in five words.", 30, 0.0))
