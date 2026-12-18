from contextlib import contextmanager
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
        self.assertEqual(app.button[0].label, "Detect Bug")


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
        spinner_messages = []

        @contextmanager
        def capture_spinner(message):
            spinner_messages.append(message)
            yield

        with patch(
            "streamlit.spinner",
            side_effect=capture_spinner,
        ), patch(
            "backend.review_submission",
            return_value={"success": True, "review": "The review is complete."},
        ), patch(
            "backend.retrieve_relevant_passages",
            return_value=[
                {
                    "source": "debugging_checklist.md",
                    "excerpt": "Check the relevant call sites.",
                    "score": 2,
                }
            ],
        ), patch(
            "backend.save_conversation_exchange",
            return_value={
                "conversation_id": "test-conversation-id",
                "messages": [],
            },
        ) as save_history, patch(
            "backend.load_conversation_history",
            return_value={
                "success": True,
                "messages": [
                    {
                        "id": 1,
                        "conversation_id": "test-conversation-id",
                        "role": "user",
                        "content": "Code review request",
                        "created_at": "2026-01-01T00:00:00+00:00",
                    },
                    {
                        "id": 2,
                        "conversation_id": "test-conversation-id",
                        "role": "assistant",
                        "content": "The review is complete.",
                        "created_at": "2026-01-01T00:00:01+00:00",
                    },
                ],
            },
        ) as load_history:
            app = AppTest.from_file(str(self.app_path)).run()
            app.text_area[0].set_value("print('hello')")
            app.button[0].click().run()

        self.assertIn(
            "Likely cause and correction",
            [item.value for item in app.subheader],
        )
        self.assertIn("Verification", [item.value for item in app.subheader])
        self.assertIn("Sources", [item.value for item in app.subheader])
        self.assertIn(
            "Current conversation history",
            [item.value for item in app.subheader],
        )
        self.assertIn(
            "Check the relevant call sites.",
            [item.value for item in app.markdown],
        )
        self.assertIn("Code review request", [item.value for item in app.markdown])
        self.assertEqual(
            spinner_messages,
            ["Reviewing code...", "Saving conversation history..."],
        )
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
        load_history.assert_called_once_with("test-conversation-id")

    def test_successful_review_is_shown_when_history_save_fails(self):
        app = AppTest.from_file(str(self.app_path)).run()
        app.text_area[0].set_value("print('hello')")
        app.text_area[2].set_value("Why is this unexpected?")
        with patch(
            "backend.review_submission",
            return_value={"success": True, "review": "The review is complete."},
        ), patch(
            "backend.retrieve_relevant_passages",
            return_value=[],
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
