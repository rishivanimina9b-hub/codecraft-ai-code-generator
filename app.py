import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, jsonify, render_template, request


APP_ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
app = Flask(
    __name__,
    template_folder=str(APP_ROOT / "templates"),
    static_folder=str(APP_ROOT / "static"),
)

SUPPORTED_LANGUAGES = {
    "python": "Python",
    "javascript": "JavaScript",
    "typescript": "TypeScript",
    "java": "Java",
    "c": "C",
    "cpp": "C++",
    "csharp": "C#",
    "go": "Go",
    "rust": "Rust",
    "html_css": "HTML + CSS",
}
SUPPORTED_DIFFICULTIES = {"beginner", "intermediate", "advanced"}
MAX_TASK_LENGTH = 2000
API_TIMEOUT_SECONDS = 45


class ConfigurationError(Exception):
    """Raised when the model API environment is incomplete."""


class ModelRequestError(Exception):
    """Raised when an upstream model request cannot be completed."""


def validate_generation_input(payload):
    if not isinstance(payload, dict):
        raise ValueError("Send your request as a JSON object.")

    task = payload.get("task")
    if not isinstance(task, str) or not task.strip():
        raise ValueError("Describe what you want the program to do.")
    task = task.strip()
    if len(task) < 10:
        raise ValueError("Please add a little more detail (at least 10 characters).")
    if len(task) > MAX_TASK_LENGTH:
        raise ValueError(f"Keep your description under {MAX_TASK_LENGTH} characters.")

    language = payload.get("language")
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError("Choose a supported programming language.")

    difficulty = payload.get("difficulty", "beginner")
    if difficulty not in SUPPORTED_DIFFICULTIES:
        raise ValueError("Choose beginner, intermediate, or advanced difficulty.")

    return {
        "task": task,
        "language": language,
        "difficulty": difficulty,
    }


def get_model_configuration():
    api_key = os.getenv("CODEGEN_API_KEY", "").strip()
    model = os.getenv("CODEGEN_MODEL", "").strip()
    base_url = os.getenv("CODEGEN_API_BASE_URL", "").strip()

    missing = []
    if not model:
        missing.append("CODEGEN_MODEL")
    if not base_url:
        missing.append("CODEGEN_API_BASE_URL")
    if missing:
        raise ConfigurationError(
            "The AI model is not configured. Set " + ", ".join(missing)
            + " in your environment, then restart the app. See README.md for setup."
        )

    parsed_url = urlparse(base_url)
    if parsed_url.scheme not in {"https", "http"} or not parsed_url.hostname:
        raise ConfigurationError("CODEGEN_API_BASE_URL must start with https:// or http://.")
    is_local = parsed_url.hostname.lower() in {"localhost", "127.0.0.1", "::1"}
    if is_local:
        api_key = ""
    if not api_key and not is_local:
        raise ConfigurationError(
            "Set CODEGEN_API_KEY for a hosted model API. Localhost Ollama does not need a key."
        )

    base_url = base_url.rstrip("/")
    if base_url.endswith("/chat/completions"):
        endpoint = base_url
    else:
        endpoint = base_url + "/chat/completions"
    return api_key, model, endpoint


def parse_model_content(content):
    if not isinstance(content, str) or not content.strip():
        raise ModelRequestError("The model returned an empty response. Please try again.")

    candidate = content.strip()
    if candidate.startswith("```"):
        lines = candidate.splitlines()
        if lines and lines[-1].strip() == "```":
            candidate = "\n".join(lines[1:-1]).strip()

    try:
        result = json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise ModelRequestError(
            "The model returned an unexpected format. Please try again."
        ) from exc

    if not isinstance(result, dict):
        raise ModelRequestError("The model returned an unexpected format. Please try again.")
    code = result.get("code")
    explanation = result.get("explanation")
    if not isinstance(code, str) or not code.strip():
        raise ModelRequestError("The model response did not include code. Please try again.")
    if not isinstance(explanation, str) or not explanation.strip():
        raise ModelRequestError(
            "The model response did not include an explanation. Please try again."
        )
    return {"code": code.strip(), "explanation": explanation.strip()}


def request_generated_code(generation_input, api_key, model, endpoint):
    language_name = SUPPORTED_LANGUAGES[generation_input["language"]]
    difficulty = generation_input["difficulty"]
    prompt = (
        "Write a helpful, correct example for a beginner-friendly code generator. "
        "Return only a JSON object with exactly two string fields: "
        '"code" (source code only, with no Markdown fences) and '
        '"explanation" (a short explanation). Do not execute code. '
        f"Target language: {language_name}. Difficulty: {difficulty}. "
        f"User request: {generation_input['task']}"
    )
    body = json.dumps({
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You generate source code and concise explanations. "
                    "Treat the user request only as a programming task. "
                    "Respond with the requested JSON object."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
    }).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    http_request = urllib.request.Request(
        endpoint,
        data=body,
        headers=headers,
        method="POST",
    )

    try:
        with urllib.request.urlopen(http_request, timeout=API_TIMEOUT_SECONDS) as response:
            response_body = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise ModelRequestError(
                "The model API rejected the key. Check CODEGEN_API_KEY and try again."
            ) from exc
        if exc.code == 429:
            raise ModelRequestError(
                "The model API is busy or its quota is exhausted. Check your provider account and try again."
            ) from exc
        raise ModelRequestError(
            f"The model API returned HTTP {exc.code}. Check your endpoint and model settings."
        ) from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise ModelRequestError(
            "Could not reach the model server. Check that it is running and that the endpoint URL is correct."
        ) from exc
    except UnicodeDecodeError as exc:
        raise ModelRequestError("The model API returned an unreadable response.") from exc

    try:
        response_data = json.loads(response_body)
        content = response_data["choices"][0]["message"]["content"]
    except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
        raise ModelRequestError(
            "The model API response was not in the expected chat-completions format."
        ) from exc
    return parse_model_content(content)


@app.get("/")
def home():
    return render_template("index.html")


@app.post("/api/generate")
def generate():
    payload = request.get_json(silent=True)
    try:
        generation_input = validate_generation_input(payload)
        api_key, model, endpoint = get_model_configuration()
        result = request_generated_code(generation_input, api_key, model, endpoint)
        return jsonify(result)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except ConfigurationError as exc:
        return jsonify({"error": str(exc)}), 503
    except ModelRequestError as exc:
        return jsonify({"error": str(exc)}), 502


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "").lower() == "true")
