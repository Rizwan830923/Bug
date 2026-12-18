import json
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import ai
import backend


class GeminiConnectionTests(unittest.TestCase):
    def test_missing_api_key_fails_safely(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}), patch(
            "ai.OpenAI"
        ) as client:
            with self.assertRaisesRegex(
                ai.AIConfigurationError, "credentials are missing or invalid"
            ):
                ai.check_gemini_connection()

        client.assert_not_called()

    def test_default_model_is_used_when_no_model_is_configured(self):
        with patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": ""},
        ), patch("ai.st.secrets", {}), patch("ai.OpenAI") as client_factory:
            client = client_factory.return_value
            client.chat.completions.create.return_value.choices[0].message.content = (
                "OK"
            )

            ai.check_gemini_connection()

        request = client.chat.completions.create.call_args.kwargs
        self.assertEqual(request["model"], ai.DEFAULT_MODEL)

    def test_streamlit_secrets_configure_key_and_model_when_env_is_empty(self):
        with patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "", "GEMINI_MODEL": ""},
        ), patch(
            "ai.st.secrets",
            {
                "GEMINI_API_KEY": "test-streamlit-secret",
                "GEMINI_MODEL": "test-model",
            },
        ), patch("ai.OpenAI") as client_factory:
            client = client_factory.return_value
            client.chat.completions.create.return_value.choices[0].message.content = (
                "OK"
            )

            result = ai.check_gemini_connection()

        self.assertEqual(result, "OK")
        client_factory.assert_called_once_with(
            api_key="test-streamlit-secret",
            base_url=ai.GEMINI_BASE_URL,
        )
        request = client.chat.completions.create.call_args.kwargs
        self.assertEqual(request["model"], "test-model")
        self.assertEqual(request["max_tokens"], 5)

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
                ai.AIConfigurationError, "credentials are missing or invalid"
            ) as error:
                ai.check_gemini_connection()

        self.assertNotIn("provider details", str(error.exception))
        self.assertNotIn("test-key", str(error.exception))

    def test_rate_limit_is_classified_without_exposing_provider_details(self):
        class FakeRateLimitError(Exception):
            pass

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "ai.OpenAI"
        ) as client_factory, patch("ai.RateLimitError", FakeRateLimitError):
            client = client_factory.return_value
            client.chat.completions.create.side_effect = FakeRateLimitError(
                "provider quota details"
            )

            with self.assertRaises(ai.AIRateLimitError) as error:
                ai.check_gemini_connection()

        self.assertNotIn("provider quota details", str(error.exception))

    def test_timeout_is_classified_without_exposing_provider_details(self):
        class FakeTimeoutError(Exception):
            pass

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "ai.OpenAI"
        ) as client_factory, patch("ai.APITimeoutError", FakeTimeoutError):
            client = client_factory.return_value
            client.chat.completions.create.side_effect = FakeTimeoutError(
                "private timeout details"
            )

            with self.assertRaises(ai.AITimeoutError) as error:
                ai.check_gemini_connection()

        self.assertNotIn("private timeout details", str(error.exception))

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

    def test_code_review_includes_an_optional_question(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "ai.OpenAI"
        ) as client_factory:
            client = client_factory.return_value
            client.chat.completions.create.return_value.choices[0].message.content = (
                "The code review is complete."
            )

            result = ai.review_code(
                "print('hello')",
                question="Why is this output unexpected?",
            )

        self.assertEqual(result, "The code review is complete.")
        prompt = client.chat.completions.create.call_args.kwargs["messages"][1][
            "content"
        ]
        self.assertIn("Why is this output unexpected?", prompt)


class MalformedAIResponseTests(unittest.TestCase):
    def test_completion_without_choices_is_rejected(self):
        response = SimpleNamespace(choices=[])
        with patch("ai._request_completion", return_value=response):
            with self.assertRaises(ai.AIMalformedResponseError):
                ai.review_code("print('hello')")

    def test_empty_model_text_is_rejected(self):
        response = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="  ", tool_calls=None)
                )
            ]
        )
        with patch("ai._request_completion", return_value=response):
            with self.assertRaises(ai.AIMalformedResponseError):
                ai.review_code("print('hello')")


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


class TracebackToolFlowTests(unittest.TestCase):
    @staticmethod
    def completion(content=None, tool_calls=None):
        message = SimpleNamespace(content=content, tool_calls=tool_calls)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    @staticmethod
    def tool_call(code, error_message):
        function = SimpleNamespace(
            name="locate_error_line",
            arguments=json.dumps(
                {"code": code, "error_message": error_message}
            ),
        )
        return SimpleNamespace(id="call-locate-1", function=function)

    def test_model_can_return_without_calling_the_available_tool(self):
        with patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "test-model"},
        ), patch("ai.OpenAI") as client_factory:
            client = client_factory.return_value
            client.chat.completions.create.return_value = self.completion(
                content="No likely issue was identified."
            )

            result = backend.review_submission("print('hello')")

        self.assertEqual(
            result,
            {"success": True, "review": "No likely issue was identified."},
        )
        request = client.chat.completions.create.call_args.kwargs
        self.assertEqual(request["tools"], [ai.LOCATE_ERROR_LINE_TOOL])
        self.assertEqual(request["tool_choice"], "auto")
        client.chat.completions.create.assert_called_once()

    def test_tool_result_is_returned_for_a_matching_line(self):
        code = "first = 1\nprint(first)"
        error_message = '  File "sample.py", line 2, in <module>'
        call = self.tool_call(code, error_message)
        with patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "test-model"},
        ), patch("ai.OpenAI") as client_factory:
            client = client_factory.return_value
            client.chat.completions.create.side_effect = [
                self.completion(tool_calls=[call]),
                self.completion(
                    content="The traceback points to line 2: `print(first)`."
                ),
            ]

            result = backend.review_submission(code, error_message)

        self.assertEqual(
            result["review"],
            "The traceback points to line 2: `print(first)`.",
        )
        requests = client.chat.completions.create.call_args_list
        self.assertEqual(len(requests), 2)
        self.assertEqual(requests[0].kwargs["tools"], [ai.LOCATE_ERROR_LINE_TOOL])
        self.assertNotIn("tools", requests[1].kwargs)
        tool_message = requests[1].kwargs["messages"][-1]
        self.assertEqual(tool_message["role"], "tool")
        self.assertEqual(
            json.loads(tool_message["content"]),
            {
                "found": True,
                "line_number": 2,
                "source_line": "print(first)",
                "truncated": False,
            },
        )

    def test_tool_not_found_result_is_returned_for_final_response(self):
        code = "print('hello')"
        error_message = '  File "sample.py", line 20, in <module>'
        call = self.tool_call(code, error_message)
        with patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "test-model"},
        ), patch("ai.OpenAI") as client_factory:
            client = client_factory.return_value
            client.chat.completions.create.side_effect = [
                self.completion(tool_calls=[call]),
                self.completion(
                    content="No matching source line was found in the submitted code."
                ),
            ]

            result = backend.review_submission(code, error_message)

        self.assertIn("No matching source line was found", result["review"])
        requests = client.chat.completions.create.call_args_list
        tool_result = json.loads(requests[1].kwargs["messages"][-1]["content"])
        self.assertFalse(tool_result["found"])
