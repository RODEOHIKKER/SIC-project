import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import groq
import rag


class Answer(unittest.TestCase):
    def test_missing_groq_api_key_returns_clear_message(self):
        document = {"source": "rules.pdf", "page": 1, "text": "Attendance is 75%."}
        with patch.object(rag, "search", return_value=[document]):
            with patch.object(rag.st, "secrets", {}):
                result = rag.answer("What is the attendance requirement?")

        self.assertEqual(
            result,
            {
                "answer": "Groq API key is missing. Configure GROQ_API_KEY in Streamlit Secrets.",
                "sources": [],
            },
        )

    def test_groq_answer_preserves_sources(self):
        document = {"source": "rules.pdf", "page": 1, "text": "Attendance is 75%."}
        groq_response = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="The attendance requirement is 75%.")
                )
            ]
        )
        client = Mock()
        client.chat.completions.create.return_value = groq_response

        with patch.object(rag, "search", return_value=[document]):
            with patch.object(rag.st, "secrets", {"GROQ_API_KEY": "test-key"}):
                with patch.object(rag.groq, "Groq", return_value=client):
                    result = rag.answer("What is the attendance requirement?")

        self.assertEqual(
            result,
            {
                "answer": "The attendance requirement is 75%.",
                "sources": ["rules.pdf, page 1"],
            },
        )

    def test_groq_authentication_error_returns_clear_message(self):
        document = {"source": "rules.pdf", "page": 1, "text": "Attendance is 75%."}
        client = Mock()
        client.chat.completions.create.side_effect = groq.AuthenticationError(
            "Invalid API key",
            response=Mock(
                status_code=401,
                headers={},
                request=Mock(),
            ),
            body=None,
        )

        with patch.object(rag, "search", return_value=[document]):
            with patch.object(rag.st, "secrets", {"GROQ_API_KEY": "bad-key"}):
                with patch.object(rag.groq, "Groq", return_value=client):
                    result = rag.answer("What is the attendance requirement?")

        self.assertEqual(
            result,
            {
                "answer": "Groq authentication failed. Check GROQ_API_KEY.",
                "sources": [],
            },
        )


if __name__ == "__main__":
    unittest.main()
