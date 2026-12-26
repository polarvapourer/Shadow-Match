# @Author: Ibrahim Bashir
# @Date: 26 December 2026
# @Version: 1.0.0
# Tests for the comparing code. They need no model and no Java.

import unittest
from collections import Counter

from harness.shadow import compare


class HarnessTests(unittest.TestCase):
    def test_same_results_give_no_fingerprint(self):
        stages = {"validate": "ok", "prompt": "User: hi"}
        self.assertIsNone(compare(stages, dict(stages)))

    def test_fingerprint_has_position_and_lengths_but_no_text(self):
        expected = {"validate": "ok", "prompt": "secret\nwords"}
        actual = {"validate": "ok", "prompt": "secretwords"}
        self.assertEqual(compare(expected, actual), ("prompt", "text", 6, 12, 11))

    def test_json_field_is_named(self):
        expected = {"response": '{"usage":1,"model":"a"}'}
        actual = {"response": '{"usage":2,"model":"a"}'}
        self.assertEqual(compare(expected, actual)[1], "usage")

    def test_same_value_written_differently(self):
        expected = {"defaults": '{"system":"<"}'}
        actual = {"defaults": '{"system":"\\u003c"}'}
        self.assertEqual(compare(expected, actual)[1], "(writing style)")

    def test_identical_fingerprints_are_grouped(self):
        one = compare({"prompt": "a\nb"}, {"prompt": "ab"})
        two = compare({"prompt": "c\nd"}, {"prompt": "cd"})
        self.assertEqual(Counter([one, two])[one], 2)


if __name__ == "__main__":
    unittest.main()
