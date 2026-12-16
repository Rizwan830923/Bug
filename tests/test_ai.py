import os
import unittest
from unittest.mock import patch

import ai


class GeminiConnectionTests(unittest.TestCase):
    def test_missing_api_key_fails_safely(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}), patch(
            "ai.OpenAI"
        ) as client:
            with self.assertRaisesRegex(
                RuntimeError, "GEMINI_API_KEY is not configured"
            ):
                ai.check_gemini_connection()

        client.assert_not_called()

    def test_invalid_api_key_fails_without_exposing_provider_error(self):
        class FakeAuthenticationError(Exception):
            pass

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "ai.OpenAI"
        ) as client_factory, patch("ai.AuthenticationError", FakeAuthenticationError):
            client = client_factory.return_value
            client.chat.completions.create.side_effect = FakeAuthenticationError(
                "provider details and test-key"
            )

            with self.assertRaisesRegex(
                RuntimeError, "Gemini authentication failed"
            ) as error:
                ai.check_gemini_connection()

        self.assertNotIn("provider details", str(error.exception))
        self.assertNotIn("test-key", str(error.exception))

    def test_successful_response_uses_mocked_gemini_client(self):
        with patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "test-model"},
        ), patch("ai.OpenAI") as client_factory:
            client = client_factory.return_value
            client.chat.completions.create.return_value.choices[0].message.content = (
                "OK"
            )

            result = ai.check_gemini_connection()

        self.assertEqual(result, "OK")
        client_factory.assert_called_once_with(
            api_key="test-key",
            base_url=ai.GEMINI_BASE_URL,
        )
        messages = client.chat.completions.create.call_args.kwargs["messages"]
        self.assertEqual(
            messages,
            [
                {"role": "system", "content": ai.SYSTEM_PROMPT},
                {"role": "user", "content": "Reply with: OK"},
            ],
        )
        self.assertEqual(
            [message["role"] for message in messages].count("system"),
            1,
        )
        client.chat.completions.create.assert_called_once_with(
            model="test-model",
            messages=messages,
            max_tokens=5,
        )

    def test_code_review_sends_code_as_user_content(self):
        code = "print('hello')"
        error_message = "NameError"
        with patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "test-model"},
        ), patch("ai.OpenAI") as client_factory:
            client = client_factory.return_value
            client.chat.completions.create.return_value.choices[0].message.content = (
                "No likely issue was identified."
            )

            result = ai.review_code(code, error_message)

        self.assertEqual(result, "No likely issue was identified.")
        messages = client.chat.completions.create.call_args.kwargs["messages"]
        self.assertEqual(messages[0], {"role": "system", "content": ai.SYSTEM_PROMPT})
        self.assertEqual(messages[1]["role"], "user")
        self.assertIn(code, messages[1]["content"])
        self.assertIn(error_message, messages[1]["content"])


class TracebackLineLocatorTests(unittest.TestCase):
    def test_valid_traceback_maps_last_frame_to_source_line(self):
        code = (
            "def divide(numerator, denominator):\n"
            "    return numerator / denominator\n"
            "\n"
            "divide(1, 0)\n"
        )
        error_message = (
            "Traceback (most recent call last):\n"
            '  File "sample.py", line 4, in <module>\n'
            '  File "sample.py", line 2, in divide\n'
            "ZeroDivisionError: division by zero"
        )

        result = ai.locate_error_line(code, error_message)

        self.assertEqual(
            result,
            {
                "found": True,
                "line_number": 2,
                "source_line": "    return numerator / denominator",
                "truncated": False,
            },
        )

    def test_missing_traceback_line_returns_not_found(self):
        result = ai.locate_error_line(
            "print('hello')",
            "ZeroDivisionError: division by zero",
        )

        self.assertFalse(result["found"])
        self.assertIsNone(result["source_line"])

    def test_out_of_range_line_returns_not_found(self):
        result = ai.locate_error_line(
            "print('hello')",
            '  File "sample.py", line 20, in <module>',
        )

        self.assertFalse(result["found"])
        self.assertIsNone(result["line_number"])

    def test_returned_source_is_limited_to_one_bounded_line(self):
        long_line = "x" * (ai.MAX_SOURCE_LINE_LENGTH + 20)
        result = ai.locate_error_line(
            long_line,
            '  File "sample.py", line 1, in <module>',
        )

        self.assertEqual(len(result["source_line"]), ai.MAX_SOURCE_LINE_LENGTH)
        self.assertTrue(result["truncated"])
