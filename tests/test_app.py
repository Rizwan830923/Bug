from pathlib import Path
import unittest

from streamlit.testing.v1 import AppTest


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
