import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import backend
import db


class ReviewSubmissionTests(unittest.TestCase):
    def test_valid_input_reaches_ai_once_and_returns_structured_result(self):
        code = "print(10 / 0)"
        error_message = "ZeroDivisionError"
        ai_result = "Possible division-by-zero issue."
        with patch("backend.ai.review_code", return_value=ai_result) as review:
            result = backend.review_submission(code, error_message)

        self.assertEqual(result, {"success": True, "review": ai_result})
        review.assert_called_once_with(
            code,
            error_message,
            tool_handler=backend.handle_ai_tool_call,
        )

    def test_optional_question_is_passed_to_ai_review(self):
        question = "Why is this result unexpected?"
        with patch(
            "backend.ai.review_code",
            return_value="The review is complete.",
        ) as review:
            result = backend.review_submission(
                "print(1)",
                question=question,
            )

        self.assertEqual(result["review"], "The review is complete.")
        review.assert_called_once_with(
            "print(1)",
            "",
            tool_handler=backend.handle_ai_tool_call,
            question=question,
        )

    def test_question_size_is_limited_before_calling_ai(self):
        with patch("backend.ai.review_code") as review:
            with self.assertRaisesRegex(ValueError, "must not exceed 10000"):
                backend.review_submission("print(1)", question="x" * 10_001)

        review.assert_not_called()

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

        review.assert_called_once_with(
            "print('hello')",
            "",
            tool_handler=backend.handle_ai_tool_call,
        )

    def test_empty_ai_response_is_reported_as_malformed(self):
        with patch("backend.ai.review_code", return_value="  "):
            with self.assertRaises(backend.ai.AIMalformedResponseError):
                backend.review_submission("print('hello')")


class ConversationHistoryTests(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_directory.name) / "test.sqlite3"

    def tearDown(self):
        self.temp_directory.cleanup()

    def test_backend_saves_and_returns_user_assistant_exchange(self):
        result = backend.save_conversation_exchange(
            "Why does this raise NameError?",
            "A name may be used before it is defined.",
            db_path=self.db_path,
        )

        self.assertTrue(result["conversation_id"])
        self.assertEqual(
            [
                (message["role"], message["content"])
                for message in result["messages"]
            ],
            [
                ("user", "Why does this raise NameError?"),
                ("assistant", "A name may be used before it is defined."),
            ],
        )

    def test_backend_rejects_empty_exchange_without_persisting_messages(self):
        with self.assertRaisesRegex(ValueError, "User message is required"):
            backend.save_conversation_exchange(
                " ",
                "Answer",
                db_path=self.db_path,
            )

        self.assertFalse(self.db_path.exists())


class LocateErrorLineToolTests(unittest.TestCase):
    def test_valid_arguments_map_the_traceback_to_source_text(self):
        result = backend.handle_ai_tool_call(
            "locate_error_line",
            json.dumps(
                {
                    "code": "answer = 42\nprint(answer)",
                    "error_message": '  File "sample.py", line 2, in <module>',
                }
            ),
        )

        self.assertEqual(result["found"], True)
        self.assertEqual(result["line_number"], 2)
        self.assertEqual(result["source_line"], "print(answer)")

    def test_unknown_tool_and_malformed_arguments_are_rejected(self):
        self.assertFalse(
            backend.handle_ai_tool_call(
                "save_bug_report",
                "{}",
            )["success"]
        )
        self.assertFalse(
            backend.handle_ai_tool_call(
                "locate_error_line",
                "{not-json",
            )["success"]
        )
        self.assertFalse(
            backend.handle_ai_tool_call(
                "locate_error_line",
                json.dumps({"code": "print(1)", "extra": "unexpected"}),
            )["success"]
        )
