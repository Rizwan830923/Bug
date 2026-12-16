import sqlite3
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

import ai
import api


class ReviewEndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(api.app)

    def test_valid_request_delegates_to_backend_and_returns_review(self):
        question = "Why could division fail?"
        with patch(
            "api.backend.review_submission",
            return_value={"success": True, "review": "Possible issue found."},
        ) as review, patch(
            "api.backend.save_conversation_exchange",
            return_value={
                "conversation_id": "test-conversation-id",
                "messages": [],
            },
        ) as save_history:
            response = self.client.post(
                "/api/review",
                json={
                    "code": "print(1 / 0)",
                    "error_message": "ZeroDivisionError",
                    "question": question,
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"success": True, "review": "Possible issue found."},
        )
        review.assert_called_once_with(
            "print(1 / 0)",
            "ZeroDivisionError",
            question=question,
        )
        save_history.assert_called_once_with(question, "Possible issue found.")
        self.assertEqual(
            response.headers["X-Conversation-ID"],
            "test-conversation-id",
        )

    def test_invalid_request_returns_client_error_without_backend_call(self):
        with patch("api.backend.review_submission") as review:
            response = self.client.post("/api/review", json={})

        self.assertEqual(response.status_code, 422)
        review.assert_not_called()

    def test_backend_validation_error_returns_client_error(self):
        with patch(
            "api.backend.review_submission",
            side_effect=ValueError("Python code is required."),
        ):
            response = self.client.post("/api/review", json={"code": " "})

        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"], "Python code is required.")

    def test_ai_failure_returns_generic_service_error(self):
        with patch(
            "api.backend.review_submission",
            side_effect=ai.AIServiceError(
                "provider response includes sensitive data"
            ),
        ):
            response = self.client.post(
                "/api/review",
                json={"code": "print('hello')"},
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {"detail": "AI review is temporarily unavailable."},
        )
        self.assertNotIn("sensitive data", response.text)

    def test_ai_failures_map_to_safe_statuses(self):
        failures = [
            (
                ai.AIRateLimitError("private rate-limit details"),
                429,
                "The AI provider is rate limiting requests. Try again shortly.",
            ),
            (
                ai.AIConfigurationError("private credential details"),
                503,
                "AI credentials are missing or invalid.",
            ),
            (
                ai.AITimeoutError("private timeout details"),
                503,
                "The AI provider timed out. Try again.",
            ),
            (
                ai.AIMalformedResponseError("private model output"),
                503,
                "The AI provider returned an unusable response.",
            ),
        ]
        for error, status, message in failures:
            with self.subTest(error=type(error).__name__), patch(
                "api.backend.review_submission",
                side_effect=error,
            ):
                response = self.client.post(
                    "/api/review",
                    json={"code": "print('hello')"},
                )

            self.assertEqual(response.status_code, status)
            self.assertEqual(response.json(), {"detail": message})
            self.assertNotIn("private", response.text)

    def test_history_save_failure_is_not_reported_as_success(self):
        with patch(
            "api.backend.review_submission",
            return_value={"success": True, "review": "Review is complete."},
        ), patch(
            "api.backend.save_conversation_exchange",
            side_effect=sqlite3.OperationalError("private database details"),
        ):
            response = self.client.post(
                "/api/review",
                json={"code": "print('hello')"},
            )

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.json(),
            {
                "detail": (
                    "Review completed, but conversation history could not be saved."
                )
            },
        )
        self.assertNotIn("private database details", response.text)

    def test_extra_request_fields_are_rejected(self):
        with patch("api.backend.review_submission") as review:
            response = self.client.post(
                "/api/review",
                json={"code": "print('hello')", "unexpected": "value"},
            )

        self.assertEqual(response.status_code, 422)
        review.assert_not_called()


class HealthAndHistoryEndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(api.app)

    def test_health_returns_only_the_documented_public_fields(self):
        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"status": "ok", "service": "bug-hunter-api"},
        )

    def test_history_returns_backend_messages_in_order(self):
        conversation_id = str(uuid4())
        messages = [
            {
                "id": 1,
                "conversation_id": conversation_id,
                "role": "user",
                "content": "Question",
                "created_at": "2026-01-01T00:00:00+00:00",
            },
            {
                "id": 2,
                "conversation_id": conversation_id,
                "role": "assistant",
                "content": "Answer",
                "created_at": "2026-01-01T00:00:01+00:00",
            },
        ]
        with patch("backend.db.initialize_database"), patch(
            "backend.db.load_messages", return_value=messages
        ) as load:
            response = self.client.get(f"/api/history/{conversation_id}")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"success": True, "messages": messages},
        )
        load.assert_called_once_with(conversation_id)

    def test_history_returns_an_empty_list_when_no_messages_exist(self):
        conversation_id = str(uuid4())
        with patch("backend.db.initialize_database"), patch(
            "backend.db.load_messages", return_value=[]
        ):
            response = self.client.get(f"/api/history/{conversation_id}")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"success": True, "messages": []})

    def test_malformed_conversation_id_returns_client_error(self):
        with patch("backend.db.initialize_database") as initialize, patch(
            "backend.db.load_messages"
        ) as load:
            response = self.client.get("/api/history/not-a-uuid")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"], "Invalid conversation ID.")
        initialize.assert_not_called()
        load.assert_not_called()

    def test_storage_failure_returns_generic_server_error(self):
        conversation_id = str(uuid4())
        with patch("backend.db.initialize_database"), patch(
            "backend.db.load_messages",
            side_effect=sqlite3.OperationalError("private database details"),
        ):
            response = self.client.get(f"/api/history/{conversation_id}")

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.json(),
            {"detail": "Conversation history is unavailable."},
        )
        self.assertNotIn("private database details", response.text)

    def test_filesystem_failure_returns_generic_server_error(self):
        conversation_id = str(uuid4())
        with patch(
            "backend.db.initialize_database",
            side_effect=OSError("private filesystem details"),
        ):
            response = self.client.get(f"/api/history/{conversation_id}")

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.json(),
            {"detail": "Conversation history is unavailable."},
        )
        self.assertNotIn("private filesystem details", response.text)


if __name__ == "__main__":
    unittest.main()
