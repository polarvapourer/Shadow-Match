# @Author: Ibrahim Bashir
# @Date: 26 December 2026
# @Version: 1.0.0
# Reference pipeline: the version we treat as correct.

import json

# Limits and default values. The Java version must use the same ones.
MAX_PROMPT_BYTES = 4000
MAX_TOKENS_LIMIT = 1024
DEFAULTS = {"system": "", "max_tokens": 256, "temperature": 0.7, "stop": []}
LABELS = {"user": "User", "assistant": "Assistant"}


def to_json(value):
    """Turn a value into compact JSON text (no extra spaces)."""
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def validate(request):
    """Return "ok", or a short sentence saying what is wrong."""
    if not isinstance(request, dict):
        return "request must be an object"

    model = request.get("model")
    if not isinstance(model, str) or not model:
        return "model is required"

    system = request.get("system", DEFAULTS["system"])
    if not isinstance(system, str):
        return "system must be text"

    messages = request.get("messages")
    if not isinstance(messages, list) or not messages:
        return "messages must be a non-empty list"
    for message in messages:
        if not isinstance(message, dict) or message.get("role") not in ("user", "assistant"):
            return "each message needs role user or assistant"
        if not isinstance(message.get("content"), str) or not message["content"]:
            return "each message needs text content"

    # In Python, True counts as an int, so we rule it out by name.
    max_tokens = request.get("max_tokens", DEFAULTS["max_tokens"])
    if type(max_tokens) is not int or not 1 <= max_tokens <= MAX_TOKENS_LIMIT:
        return "max_tokens must be a whole number from 1 to 1024"

    temperature = request.get("temperature", DEFAULTS["temperature"])
    if type(temperature) not in (int, float) or not 0 <= temperature <= 1:
        return "temperature must be a number from 0 to 1"

    stop = request.get("stop", DEFAULTS["stop"])
    if not isinstance(stop, list) or len(stop) > 4 or not all(isinstance(s, str) and s for s in stop):
        return "stop must be a list of up to 4 non-empty texts"

    # Size is counted in bytes, so both languages count the same way.
    size = len(system.encode("utf-8"))
    size += sum(len(m["content"].encode("utf-8")) for m in messages)
    if size > MAX_PROMPT_BYTES:
        return "prompt is too large"

    return "ok"


def apply_defaults(request):
    """Fill in anything the caller left out."""
    full = {"model": request["model"], "messages": request["messages"]}
    for name, default in DEFAULTS.items():
        full[name] = request.get(name, default)
    full["temperature"] = float(full["temperature"])  # 1 becomes 1.0
    return full


def build_prompt(full):
    """Join everything into the single text the model reads."""
    lines = []
    if full["system"]:
        lines.append("System: " + full["system"])
    for message in full["messages"]:
        lines.append(LABELS[message["role"]] + ": " + message["content"])
    lines.append("Assistant:")
    return "\n".join(lines)


def build_response(full, reply):
    """Turn the model's reply into our response."""
    text = reply["text"]
    stop_reason = "max_tokens" if reply["done_reason"] == "length" else "end_turn"

    # Cut the text at the earliest stop sequence, if there is one.
    found = [text.find(s) for s in full["stop"] if s in text]
    if found:
        text = text[:min(found)]
        stop_reason = "stop_sequence"

    return {
        "model": full["model"],
        "content": [{"type": "text", "text": text}],
        "usage": {
            "input_tokens": reply["input_tokens"],
            "output_tokens": reply["output_tokens"],
        },
        "stop_reason": stop_reason,
    }


def run(request, reply):
    """Run every step and return each step's result as text, for comparing."""
    stages = {"validate": validate(request)}
    if stages["validate"] != "ok":
        return stages
    full = apply_defaults(request)
    stages["defaults"] = to_json(full)
    stages["prompt"] = build_prompt(full)
    stages["response"] = to_json(build_response(full, reply))
    return stages


# This part runs only when you start the file yourself.
if __name__ == "__main__":
    request = {"model": "demo", "messages": [{"role": "user", "content": "Say hi"}]}
    reply = {"text": "Hi!", "input_tokens": 3, "output_tokens": 2, "done_reason": "stop"}
    for stage, result in run(request, reply).items():
        print(f"--- {stage}\n{result}")
