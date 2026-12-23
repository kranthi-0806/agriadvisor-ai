
import os
from pathlib import Path

import requests
from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")


class OpenRouterClient:

    def __init__(self):

        self.api_key = os.getenv("OPENROUTER_API_KEY")
        self.model = os.getenv("LLM_MODEL", "openrouter/free")

        if not self.api_key:
            raise ValueError(
                "OPENROUTER_API_KEY is missing. Check backend/.env"
            )

        self.api_url = "https://openrouter.ai/api/v1/chat/completions"

    def generate_answer(self, system_prompt: str, user_prompt: str) -> str:

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            "temperature": 0.2
        }

        try:

            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=120
            )

            response.raise_for_status()

            result = response.json()

            # Check whether OpenRouter returned an API error.
            if "error" in result:

                raise RuntimeError(
                    f"OpenRouter returned an error: {result['error']}"
                )

            choices = result.get("choices", [])

            if not choices:

                raise RuntimeError(
                    f"OpenRouter returned no choices. "
                    f"Response keys: {list(result.keys())}"
                )

            choice = choices[0]

            message = choice.get("message") or {}

            answer = message.get("content")

            # Handle text returned as content blocks.
            if isinstance(answer, list):

                answer = "\n".join(
                    block.get("text", "")
                    for block in answer
                    if isinstance(block, dict)
                )

            if isinstance(answer, str) and answer.strip():

                return answer.strip()

            # Provide diagnostic information without exposing API keys.
            finish_reason = choice.get("finish_reason")

            message_keys = list(message.keys())

            usage = result.get("usage", {})

            raise RuntimeError(
                "OpenRouter returned an empty answer.\n"
                f"Model: {result.get('model', self.model)}\n"
                f"Finish reason: {finish_reason}\n"
                f"Message keys: {message_keys}\n"
                f"Usage: {usage}\n"
                f"Response ID: {result.get('id')}"
            )

        except requests.exceptions.Timeout as error:

            raise RuntimeError(
                "OpenRouter request timed out. Try again."
            ) from error

        except requests.exceptions.HTTPError as error:

            error_detail = response.text[:1500]

            raise RuntimeError(
                f"OpenRouter API error: {error_detail}"
            ) from error

        except requests.exceptions.RequestException as error:

            raise RuntimeError(
                f"OpenRouter connection error: {error}"
            ) from error

        except (KeyError, IndexError, TypeError, ValueError) as error:

            if isinstance(error, ValueError):
                raise

            raise RuntimeError(
                f"Unexpected response format from OpenRouter: {error}"
            ) from error
