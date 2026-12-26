import unittest
from unittest.mock import patch

import rag


class Answer(unittest.TestCase):
    def test_ollama_connection_error_returns_unavailable_message(self):
        document = {"source": "rules.pdf", "page": 1, "text": "Attendance is 75%."}
        with patch.object(rag, "search", return_value=[document]):
            with patch.object(rag.ollama, "chat", side_effect=ConnectionError):
                result = rag.answer("What is the attendance requirement?")

        self.assertEqual(
            result,
            {
                "answer": "Ollama is unavailable. Start Ollama and try again.",
                "sources": [],
            },
        )


if __name__ == "__main__":
    unittest.main()
