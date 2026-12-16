from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import ai


class StreamlitFormTests(unittest.TestCase):
    def test_form_shows_requested_fields_and_privacy_notice(self):
        app_path = Path(__file__).parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run()

        self.assertEqual(app.title[0].value, "BUG HUNTER")
        self.assertEqual(
            {field.label for field in app.text_area},
            {
                "Python code",
                "Error message (optional)",
                "Question (optional)",
            },
        )
        self.assertIn("Submitted code is not executed", app.warning[0].value)
        self.assertEqual(app.button[0].label, "Submit")


class StreamlitReviewTests(unittest.TestCase):
    def setUp(self):
        self.app_path = Path(__file__).parents[1] / "app.py"

    def test_ai_failures_show_safe_category_messages(self):
        failures = [
            (
                ai.AIConfigurationError("private credential details"),
                "AI credentials are missing or invalid.",
            ),
            (
                ai.AIRateLimitError("private rate-limit details"),
                "The AI provider is rate limiting requests. Try again shortly.",
            ),
            (
                ai.AITimeoutError("private timeout details"),
                "The AI provider timed out. Try again.",
            ),
            (
                ai.AIMalformedResponseError("private model output"),
                "The AI provider returned an unusable response.",
            ),
        ]
        for error, message in failures:
            with self.subTest(error=type(error).__name__):
                app = AppTest.from_file(str(self.app_path)).run()
                app.text_area[0].set_value("print('hello')")
                with patch(
                    "backend.review_submission",
                    side_effect=error,
                ), patch("backend.save_conversation_exchange") as save_history:
                    app.button[0].click().run()

                self.assertEqual(app.error[0].value, message)
                save_history.assert_not_called()
                self.assertNotIn("private", app.error[0].value)

    def test_successful_review_confirms_history_only_after_save(self):
        app = AppTest.from_file(str(self.app_path)).run()
        app.text_area[0].set_value("print('hello')")
        with patch(
            "backend.review_submission",
            return_value={"success": True, "review": "The review is complete."},
        ), patch(
            "backend.save_conversation_exchange",
            return_value={
                "conversation_id": "test-conversation-id",
                "messages": [],
            },
        ) as save_history:
            app.button[0].click().run()

        self.assertIn(
            "Review completed and saved to conversation history.",
            [item.value for item in app.success],
        )
        self.assertIn(
            "Conversation ID: test-conversation-id",
            [item.value for item in app.caption],
        )
        save_history.assert_called_once_with(
            "Code review request",
            "The review is complete.",
            conversation_id=None,
        )

    def test_successful_review_is_shown_when_history_save_fails(self):
        app = AppTest.from_file(str(self.app_path)).run()
        app.text_area[0].set_value("print('hello')")
        app.text_area[2].set_value("Why is this unexpected?")
        with patch(
            "backend.review_submission",
            return_value={"success": True, "review": "The review is complete."},
        ), patch(
            "backend.save_conversation_exchange",
            side_effect=sqlite3.OperationalError("private database details"),
        ) as save_history:
            app.button[0].click().run()

        self.assertIn("The review is complete.", [item.value for item in app.markdown])
        self.assertTrue(
            any("history could not be saved" in item.value for item in app.warning)
        )
        self.assertFalse(
            any("saved to conversation history" in item.value for item in app.success)
        )
        save_history.assert_called_once_with(
            "Why is this unexpected?",
            "The review is complete.",
            conversation_id=None,
        )
