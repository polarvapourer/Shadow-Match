# @Author: Ibrahim Bashir
# @Date: 26 December 2026
# @Version: 1.0.0
# Tests for the Python pipeline. They need no model.

import json
import unittest

from harness.cases import CASES
from reference.pipeline import run

BY_NAME = {case["name"]: case for case in CASES}


def stages(name):
    # Run one saved case through the pipeline.
    return run(BY_NAME[name]["request"], BY_NAME[name]["reply"])


def response(name):
    # The response step, turned from JSON text back into a dictionary.
    return json.loads(stages(name)["response"])


class ReferenceTests(unittest.TestCase):
    def test_defaults_are_filled_in(self):
        defaults = json.loads(stages("simple")["defaults"])
        self.assertEqual(defaults["max_tokens"], 256)
        self.assertEqual(defaults["temperature"], 0.7)

    def test_newlines_are_kept(self):
        self.assertIn("colours:\nshort", stages("newlines")["prompt"])

    def test_symbols_are_written_as_they_are(self):
        self.assertIn("<yes>", stages("symbols")["response"])

    def test_both_usage_counts_are_present(self):
        self.assertEqual(response("simple")["usage"], {"input_tokens": 12, "output_tokens": 5})

    def test_stop_sequence_cuts_the_text(self):
        result = response("stop")
        self.assertEqual(result["content"][0]["text"], "1 2 3 ")
        self.assertEqual(result["stop_reason"], "stop_sequence")

    def test_length_limit_gives_max_tokens(self):
        self.assertEqual(response("cut_off")["stop_reason"], "max_tokens")

    def test_bad_requests_stop_after_validation(self):
        for name in ("too_large", "bad_max_tokens"):
            result = stages(name)
            self.assertNotEqual(result["validate"], "ok")
            self.assertEqual(list(result), ["validate"])


if __name__ == "__main__":
    unittest.main()
