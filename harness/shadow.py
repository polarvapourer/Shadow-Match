# @Author: Ibrahim Bashir
# @Date: 26 December 2026
# @Version: 1.0.0
# Runs every case through Python and Java and reports where they differ.

import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

from harness.cases import CASES
from harness.ollama import TIMEOUT_SECONDS, ask
from reference import pipeline

JAR_NAME = "candidate-1.0.0.jar"
STAGES = ["validate", "defaults", "prompt", "response"]


def find_jar():
    # Look next to the .exe first, then in Maven's output folder.
    if getattr(sys, "frozen", False):  # True inside the .exe
        here = Path(sys.executable).parent
    else:
        here = Path(__file__).resolve().parents[1]
    for jar in (here / JAR_NAME, here / "candidate" / "target" / JAR_NAME):
        if jar.is_file():
            return jar
    sys.exit("Cannot find " + JAR_NAME + ". Build it with Maven first.")


def run_java(jar, request, reply):
    # Send one request and reply to Java and get its step results back.
    if not os.environ.get("JAVA_HOME"):
        sys.exit("Set JAVA_HOME to your JDK folder first.")
    java = str(Path(os.environ["JAVA_HOME"]) / "bin" / "java")
    # A list of arguments, with no shell: nothing in the data can run a command.
    done = subprocess.run(
        [java, "-jar", str(jar)],
        input=json.dumps({"request": request, "reply": reply}).encode("utf-8"),
        capture_output=True, timeout=TIMEOUT_SECONDS)
    if done.returncode != 0:
        # Java's error text could quote the request, so we do not print it.
        sys.exit(f"Java stopped with exit code {done.returncode}.")
    return json.loads(done.stdout)


def first_difference(a, b):
    # Position of the first byte that differs between two byte strings.
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return min(len(a), len(b))


def find_field(stage, expected, actual):
    # Name the part that differs. Only our own field names, never values.
    if stage not in ("defaults", "response"):
        return "text"
    try:
        a, b = json.loads(expected), json.loads(actual)
    except json.JSONDecodeError:
        return "(not JSON)"
    for key in a:
        if key not in b or a[key] != b[key]:
            return key
    return "(writing style)"  # same values, written differently


def compare(expected, actual):
    # Return a fingerprint for the first step that differs, or None.
    for stage in STAGES:
        a, b = expected.get(stage, ""), actual.get(stage, "")
        if a != b:
            a_bytes, b_bytes = a.encode("utf-8"), b.encode("utf-8")
            return (stage, find_field(stage, a, b), first_difference(a_bytes, b_bytes),
                    len(a_bytes), len(b_bytes))
    return None


def main():
    live = "--live" in sys.argv[1:]
    jar = find_jar()
    fingerprints = Counter()
    names = {}

    for case in CASES:
        request, reply = case["request"], case["reply"]
        # Call the model once, and give that one reply to both versions.
        if live and pipeline.validate(request) == "ok":
            full = pipeline.apply_defaults(request)
            try:
                reply = ask(pipeline.build_prompt(full), full["max_tokens"], full["temperature"])
            except OSError as error:  # covers "not running" and timeouts
                sys.exit(f"Ollama call failed: {type(error).__name__}. Is Ollama running?")

        found = compare(pipeline.run(request, reply), run_java(jar, request, reply))
        print(f"{case['name']}: {'match' if found is None else 'DIFFERENT'}")
        if found:
            fingerprints[found] += 1
            names.setdefault(found, []).append(case["name"])

    print(f"\n{len(CASES) - sum(fingerprints.values())} of {len(CASES)} cases match.")
    for found, count in fingerprints.most_common():
        stage, field, position, expected_len, actual_len = found
        print(f"{count}x stage={stage} field={field} first_diff_byte={position} "
              f"reference_len={expected_len} candidate_len={actual_len} "
              f"cases={','.join(names[found])}")
    sys.exit(1 if fingerprints else 0)


# Run with: python -m harness.shadow   (add --live to use the model)
if __name__ == "__main__":
    main()
