import unittest
from unittest.mock import patch

import backend


class ReviewSubmissionTests(unittest.TestCase):
    def test_valid_input_reaches_ai_once_and_returns_structured_result(self):
        code = "print(10 / 0)"
        error_message = "ZeroDivisionError"
        ai_result = "Possible division-by-zero issue."
        with patch("backend.ai.review_code", return_value=ai_result) as review:
            result = backend.review_submission(code, error_message)

        self.assertEqual(result, {"success": True, "review": ai_result})
        review.assert_called_once_with(code, error_message)

    def test_missing_code_is_rejected_without_calling_ai(self):
        with patch("backend.ai.review_code") as review:
            with self.assertRaisesRegex(ValueError, "Python code is required"):
                backend.review_submission("  ")

        review.assert_not_called()

    def test_code_limit_accepts_10000_characters_and_rejects_more(self):
        with patch("backend.ai.review_code", return_value="Review complete.") as review:
            result = backend.review_submission("x" * 10_000)

        self.assertTrue(result["success"])
        review.assert_called_once()

        with patch("backend.ai.review_code") as review:
            with self.assertRaisesRegex(ValueError, "must not exceed 10000"):
                backend.review_submission("x" * 10_001)

        review.assert_not_called()

    def test_non_text_error_message_is_rejected(self):
        with patch("backend.ai.review_code") as review:
            with self.assertRaisesRegex(ValueError, "Error message must be text"):
                backend.review_submission("print('hello')", None)

        review.assert_not_called()

    def test_ai_failure_is_not_returned_as_a_successful_review(self):
        with patch(
            "backend.ai.review_code",
            side_effect=RuntimeError("AI service unavailable"),
        ) as review:
            with self.assertRaisesRegex(RuntimeError, "AI service unavailable"):
                backend.review_submission("print('hello')")

        review.assert_called_once_with("print('hello')", "")
