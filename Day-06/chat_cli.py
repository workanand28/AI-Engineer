"""A streaming Gemini chat CLI.

Set GEMINI_API_KEY in the environment or in a .env file beside this script,
then run ``python chat_cli.py``.
"""

from __future__ import annotations

import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote

SYSTEM_PROMPT = (
    "You are a patient Python tutor. Explain concepts clearly, use small "
    "examples, and encourage the learner without being condescending."
)
DEFAULT_MODEL = "gemini-3.5-flash"
API_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
REQUEST_TIMEOUT_SECONDS = 30
MAX_ATTEMPTS = 3
INITIAL_RETRY_DELAY_SECONDS = 1.0
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
SAVE_FILE = Path("chat_history.json")


class GeminiAPIError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        super().__init__(f"Gemini API error {status_code}: {detail}")


class GeminiRequestError(Exception):
    pass


def load_dotenv(path: Path) -> None:
    """Load simple KEY=VALUE entries without replacing environment variables."""
    if not path.is_file():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


def api_error_detail(body: str) -> str:
    try:
        error = json.loads(body).get("error", {})
        return str(error.get("message", body))
    except (AttributeError, json.JSONDecodeError):
        return body or "No error details returned."


def stream_reply(
    api_key: str, messages: list[dict[str, str]], model: str
) -> tuple[str, dict[str, int] | None]:
    """Stream a Gemini reply, retrying transient failures with exponential backoff."""
    url = f"{API_BASE_URL}/{quote(model, safe='')}:streamGenerateContent?alt=sse"
    contents = [
        {
            "role": "model" if message["role"] == "assistant" else message["role"],
            "parts": [{"text": message["content"]}],
        }
        for message in messages
        if message["role"] != "system"
    ]
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.2},
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )

    for attempt in range(MAX_ATTEMPTS):
        response_parts: list[str] = []
        usage: dict[str, int] | None = None
        try:
            with urllib.request.urlopen(
                request, timeout=REQUEST_TIMEOUT_SECONDS
            ) as response:
                for raw_line in response:
                    line = raw_line.decode("utf-8").strip()
                    if not line.startswith("data:"):
                        continue

                    event_data = line[5:].strip()
                    if not event_data or event_data == "[DONE]":
                        continue
                    chunk = json.loads(event_data)
                    for candidate in chunk.get("candidates", []):
                        for part in candidate.get("content", {}).get("parts", []):
                            text = part.get("text", "")
                            if text:
                                print(text, end="", flush=True)
                                response_parts.append(text)

                    metadata = chunk.get("usageMetadata")
                    if metadata:
                        usage = {
                            "prompt_tokens": metadata.get("promptTokenCount", 0),
                            "completion_tokens": metadata.get(
                                "candidatesTokenCount", 0
                            ),
                            "total_tokens": metadata.get("totalTokenCount", 0),
                        }

            print()
            return "".join(response_parts), usage
        except urllib.error.HTTPError as error:
            detail = api_error_detail(
                error.read().decode("utf-8", errors="replace")
            )
            if error.code not in RETRYABLE_STATUS_CODES:
                raise GeminiAPIError(error.code, detail) from None
            if attempt == MAX_ATTEMPTS - 1:
                raise GeminiAPIError(error.code, detail) from None
            delay = INITIAL_RETRY_DELAY_SECONDS * (2**attempt)
            print(f"\nTemporary API failure; retrying in {delay:g}s...")
            time.sleep(delay)
        except (urllib.error.URLError, TimeoutError, socket.timeout) as error:
            if attempt == MAX_ATTEMPTS - 1:
                raise GeminiRequestError(f"Gemini request failed: {error}") from None
            delay = INITIAL_RETRY_DELAY_SECONDS * (2**attempt)
            if response_parts:
                print(
                    "\n[Stream interrupted; the partial reply above is discarded.]"
                )
            print(f"\nTemporary connection failure; retrying in {delay:g}s...")
            time.sleep(delay)

    raise RuntimeError("Retry loop ended unexpectedly.")


def save_chat(
    messages: list[dict[str, str]], token_totals: dict[str, int], model: str
) -> Path:
    """Save conversation history and known token usage to JSON."""
    payload = {"model": model, "messages": messages, "usage": token_totals}
    SAVE_FILE.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return SAVE_FILE.resolve()


def print_usage(token_totals: dict[str, int], usage_responses: int) -> None:
    if usage_responses == 0:
        print("No API token-usage data received yet.")
        return
    print(
        "Known token usage: "
        f"{token_totals['prompt_tokens']} prompt + "
        f"{token_totals['completion_tokens']} completion = "
        f"{token_totals['total_tokens']} total "
        f"(reported for {usage_responses} successful request(s))."
    )


def main() -> int:
    load_dotenv(Path(__file__).with_name(".env"))
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print(
            "Missing GEMINI_API_KEY. Set it in the environment or in a .env "
            "file beside chat_cli.py.",
            file=sys.stderr,
        )
        return 1

    model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL).strip()
    if not model:
        print("GEMINI_MODEL cannot be empty.", file=sys.stderr)
        return 1

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    token_totals = {
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
    }
    usage_responses = 0

    print("Streaming Python tutor. Commands: /reset, /save, /usage, /quit")
    try:
        while True:
            try:
                user_input = input("\nYou: ").strip()
            except EOFError:
                print()
                break

            if not user_input:
                continue
            if user_input in ("/quit", "/exit"):
                break
            if user_input == "/reset":
                messages[:] = [{"role": "system", "content": SYSTEM_PROMPT}]
                print("Conversation history reset; token totals are unchanged.")
                continue
            if user_input == "/save":
                try:
                    print(
                        f"Saved chat to {save_chat(messages, token_totals, model)}"
                    )
                except OSError as error:
                    print(f"Could not save chat: {error}", file=sys.stderr)
                continue
            if user_input == "/usage":
                print_usage(token_totals, usage_responses)
                continue

            pending_messages = messages + [{"role": "user", "content": user_input}]
            print("Tutor: ", end="", flush=True)
            try:
                reply, usage = stream_reply(api_key, pending_messages, model)
            except GeminiAPIError as error:
                print(f"\n{error}", file=sys.stderr)
                if error.status_code in (400, 401, 403):
                    print("Check GEMINI_API_KEY and its API permissions.", file=sys.stderr)
                elif error.status_code == 404:
                    print("Check GEMINI_MODEL.", file=sys.stderr)
                continue
            except GeminiRequestError as error:
                print(f"\n{error}", file=sys.stderr)
                continue

            messages = pending_messages + [{"role": "assistant", "content": reply}]
            if usage is not None:
                for name, count in usage.items():
                    token_totals[name] += count
                usage_responses += 1
            else:
                print("Token usage was not returned by the API.")
    except KeyboardInterrupt:
        print("\nExiting.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
