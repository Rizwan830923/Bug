import unittest

import backend


class LocalRetrievalTests(unittest.TestCase):
    def test_matching_python_error_returns_its_source(self):
        passages = backend.retrieve_relevant_passages("ZeroDivisionError")

        self.assertTrue(passages)
        self.assertEqual(passages[0]["source"], "python_errors.md")
        self.assertIn("ZeroDivisionError", passages[0]["excerpt"])

    def test_no_match_returns_no_sources(self):
        self.assertEqual(
            backend.retrieve_relevant_passages("quasar nebula"),
            [],
        )

    def test_results_are_deterministic_and_never_exceed_three(self):
        query = "Python error message code type index value debugging"

        first_result = backend.retrieve_relevant_passages(query)
        second_result = backend.retrieve_relevant_passages(query)

        self.assertEqual(first_result, second_result)
        self.assertLessEqual(len(first_result), 3)

    def test_chunking_uses_srs_size_and_overlap_defaults(self):
        text = "".join(str(index % 10) for index in range(1_200))
        chunks = backend.chunk_text(text)

        self.assertTrue(all(len(chunk) <= 500 for chunk in chunks))
        self.assertEqual(chunks[0][-75:], chunks[1][:75])
