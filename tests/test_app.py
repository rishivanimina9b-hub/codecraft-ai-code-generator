import json
import os
import unittest
from unittest.mock import patch

import app as codegen


class InputValidationTests(unittest.TestCase):
    def test_strips_and_returns_valid_input(self):
        result = codegen.validate_generation_input({
            "task": "  Print hello world  ",
            "language": "python",
        })
        self.assertEqual(result, {
            "task": "Print hello world",
            "language": "python",
            "difficulty": "beginner",
        })

    def test_rejects_missing_or_short_task(self):
        for task in ("", "tiny"):
            with self.subTest(task=task), self.assertRaises(ValueError):
                codegen.validate_generation_input({"task": task, "language": "python"})

    def test_rejects_oversized_task_and_unknown_options(self):
        cases = [
            {"task": "x" * 2001, "language": "python"},
            {"task": "A sufficiently detailed task", "language": "brainfuck"},
            {
                "task": "A sufficiently detailed task",
                "language": "python",
                "difficulty": "expert",
            },
        ]
        for payload in cases:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                codegen.validate_generation_input(payload)


class ModelBehaviorTests(unittest.TestCase):
    def test_parses_valid_model_output(self):
        result = codegen.parse_model_content(
            '{"code":"print(1)","explanation":"Prints one."}'
        )
        self.assertEqual(result, {"code": "print(1)", "explanation": "Prints one."})

    def test_rejects_unexpected_or_incomplete_model_output(self):
        for content in ("not json", '{"code":"print(1)"}', ""):
            with self.subTest(content=content), self.assertRaises(codegen.ModelRequestError):
                codegen.parse_model_content(content)

    @patch.dict(os.environ, {
        "CODEGEN_API_KEY": "test-key",
        "CODEGEN_MODEL": "test-model",
        "CODEGEN_API_BASE_URL": "https://example.test/v1",
    })
    @patch("app.urllib.request.urlopen")
    def test_sends_openai_compatible_request_and_reads_result(self, mock_urlopen):
        response_body = json.dumps({
            "choices": [{
                "message": {
                    "content": json.dumps({
                        "code": "print('hello')",
                        "explanation": "Prints a greeting.",
                    })
                }
            }]
        }).encode("utf-8")
        mock_response = unittest.mock.MagicMock()
        mock_response.__enter__.return_value.read.return_value = response_body
        mock_urlopen.return_value = mock_response

        result = codegen.request_generated_code(
            {"task": "Print a greeting", "language": "python", "difficulty": "beginner"},
            "test-key",
            "test-model",
            "https://example.test/v1/chat/completions",
        )

        self.assertEqual(result["code"], "print('hello')")
        sent_request = mock_urlopen.call_args.args[0]
        self.assertEqual(sent_request.full_url, "https://example.test/v1/chat/completions")
        self.assertEqual(sent_request.get_header("Authorization"), "Bearer test-key")
        sent_body = json.loads(sent_request.data)
        self.assertEqual(sent_body["model"], "test-model")
        self.assertIn("Python", sent_body["messages"][1]["content"])

    @patch("app.urllib.request.urlopen")
    def test_local_ollama_request_omits_authentication_header(self, mock_urlopen):
        response_body = json.dumps({
            "choices": [{
                "message": {
                    "content": json.dumps({
                        "code": "print('local')",
                        "explanation": "Runs locally.",
                    })
                }
            }]
        }).encode("utf-8")
        mock_response = unittest.mock.MagicMock()
        mock_response.__enter__.return_value.read.return_value = response_body
        mock_urlopen.return_value = mock_response

        codegen.request_generated_code(
            {"task": "Print a local greeting", "language": "python", "difficulty": "beginner"},
            "",
            "qwen2.5-coder:3b",
            "http://localhost:11434/v1/chat/completions",
        )

        sent_request = mock_urlopen.call_args.args[0]
        self.assertIsNone(sent_request.get_header("Authorization"))

    @patch.dict(os.environ, {}, clear=True)
    def test_missing_configuration_is_actionable(self):
        with self.assertRaisesRegex(codegen.ConfigurationError, "CODEGEN_MODEL"):
            codegen.get_model_configuration()

    @patch.dict(os.environ, {
        "CODEGEN_MODEL": "qwen2.5-coder:3b",
        "CODEGEN_API_BASE_URL": "http://localhost:11434/v1",
    }, clear=True)
    def test_local_ollama_configuration_does_not_require_api_key(self):
        self.assertEqual(
            codegen.get_model_configuration(),
            ("", "qwen2.5-coder:3b", "http://localhost:11434/v1/chat/completions"),
        )

    @patch.dict(os.environ, {
        "CODEGEN_API_KEY": "hosted-key",
        "CODEGEN_MODEL": "qwen2.5-coder:3b",
        "CODEGEN_API_BASE_URL": "http://localhost:11434/v1",
    })
    def test_local_ollama_does_not_receive_a_hosted_api_key(self):
        self.assertEqual(
            codegen.get_model_configuration()[0],
            "",
        )

    @patch.dict(os.environ, {
        "CODEGEN_MODEL": "hosted-model",
        "CODEGEN_API_BASE_URL": "https://example.test/v1",
    }, clear=True)
    def test_hosted_model_still_requires_api_key(self):
        with self.assertRaisesRegex(codegen.ConfigurationError, "CODEGEN_API_KEY"):
            codegen.get_model_configuration()


class ApiRouteTests(unittest.TestCase):
    def setUp(self):
        codegen.app.config["TESTING"] = True
        self.client = codegen.app.test_client()

    def test_returns_validation_errors_as_json(self):
        response = self.client.post("/api/generate", json={
            "task": "short",
            "language": "python",
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    @patch("app.get_model_configuration", side_effect=codegen.ConfigurationError("Configure the API key."))
    def test_surfaces_unconfigured_model_message(self, _mock_configuration):
        response = self.client.post("/api/generate", json={
            "task": "Create a greeting function",
            "language": "python",
        })
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json()["error"], "Configure the API key.")


if __name__ == "__main__":
    unittest.main()
