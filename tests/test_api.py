import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import api


class ReviewEndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(api.app)

    def test_valid_request_delegates_to_backend_and_returns_review(self):
        with patch(
            "api.backend.review_submission",
            return_value={"success": True, "review": "Possible issue found."},
        ) as review:
            response = self.client.post(
                "/api/review",
                json={
                    "code": "print(1 / 0)",
                    "error_message": "ZeroDivisionError",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"success": True, "review": "Possible issue found."},
        )
        review.assert_called_once_with("print(1 / 0)", "ZeroDivisionError")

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
            side_effect=RuntimeError("provider response includes sensitive data"),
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

    def test_extra_request_fields_are_rejected(self):
        with patch("api.backend.review_submission") as review:
            response = self.client.post(
                "/api/review",
                json={"code": "print('hello')", "unexpected": "value"},
            )

        self.assertEqual(response.status_code, 422)
        review.assert_not_called()


if __name__ == "__main__":
    unittest.main()
