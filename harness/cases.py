# @Author: Ibrahim Bashir
# @Date: 26 December 2026
# @Version: 1.0.0
# Test cases. Every request and reply here is invented.

from reference.pipeline import run


def make_case(name, content, reply_text, done_reason="stop", **extra):
    """Build one case: a request, plus a saved reply so no model is needed."""
    request = {"model": "demo", "messages": [{"role": "user", "content": content}]}
    request.update(extra)  # adds system, max_tokens, stop and so on
    reply = {"text": reply_text, "input_tokens": 12, "output_tokens": 5,
             "done_reason": done_reason}
    return {"name": name, "request": request, "reply": reply}


CASES = [
    make_case("simple", "Say hello", "Hello!"),
    make_case("newlines", "List two colours:\nshort, please", "Red\nBlue",
              system="You are brief.\nNo extras."),
    make_case("symbols", "Is 1 < 2 & 3 > 2?", "<yes> it's \"true\" = fine"),
    make_case("stop", "Count to five", "1 2 3 4 5", stop=["4"]),
    make_case("cut_off", "Tell a story", "Once upon a", done_reason="length",
              max_tokens=3, temperature=1),
    make_case("too_large", "x" * 4050, "unused"),
    make_case("bad_max_tokens", "Hi", "unused", max_tokens=0),
]


# Run with: python -m harness.cases
if __name__ == "__main__":
    for case in CASES:
        print(case["name"], "->", run(case["request"], case["reply"])["validate"])
