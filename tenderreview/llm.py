"""Thin layer over the Claude API: request settings, usage and cost."""

import time
from dataclasses import dataclass, field

import anthropic

DEFAULT_MODEL = "claude-opus-5-6"
MAX_TOKENS = 16000
# The SDK waits as long as the API asks before each retry. Its default of 2 is too few
# when several quotes run at once and hit the rate limit.
MAX_RETRIES = 6

# USD per million tokens: input, cache write (5 min), cache read, output.
# Haiku has a higher rate above 100K prompt tokens; reviews stay far below that.
PRICES = {
    "claude-opus-5-6": (4.00, 5.00, 0.20, 20.00),
    "claude-sonnet-5-6": (2.00, 2.50, 0.10, 10.00),
    "claude-haiku-5-5": (0.10, 0.125, 0.01, 0.50),
}


class ReviewError(RuntimeError):
    """There is no usable review: the API failed or the model stopped early."""


class NoCredentials(ReviewError):
    """The API credentials are missing or were rejected."""


@dataclass
class Usage:
    calls: int = 0
    input_tokens: int = 0
    cache_write_tokens: int = 0
    cache_read_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    seconds: float = 0.0
    models: set = field(default_factory=set)

    def add(self, response, requested_model, seconds):
        u = response.usage
        counts = (
            u.input_tokens or 0,
            u.cache_creation_input_tokens or 0,
            u.cache_read_input_tokens or 0,
            u.output_tokens or 0,
        )
        prices = PRICES.get(response.model) or PRICES[requested_model]
        self.calls += 1
        self.input_tokens += counts[0]
        self.cache_write_tokens += counts[1]
        self.cache_read_tokens += counts[2]
        self.output_tokens += counts[3]
        self.cost_usd += sum(n * p for n, p in zip(counts, prices, strict=True)) / 1_000_000
        self.seconds += seconds
        self.models.add(response.model)

    def as_dict(self):
        return {**self.__dict__, "models": sorted(self.models)}


def connect():
    """Return a client that uses ANTHROPIC_API_KEY or the `ant auth login` profile."""
    try:
        return anthropic.Anthropic(max_retries=MAX_RETRIES)
    except anthropic.CredentialsError as e:
        raise NoCredentials("the API credentials do not work, sign in again") from e


def call(client, usage, *, model, effort, system, messages, tools=None, schema=None):
    """Send one request. Resend once if the output did not match the schema."""
    if model not in PRICES:
        raise ReviewError(f"unknown model '{model}', add its price to PRICES first")
    output_config = {"effort": effort}
    if schema:
        output_config["format"] = {"type": "json_schema", "schema": schema}
    request = {
        "model": model,
        "max_tokens": MAX_TOKENS,
        "system": system,
        "messages": messages,
        "output_config": output_config,
        "cache_control": {"type": "ephemeral"},
    }
    if tools:
        request["tools"] = tools
    create = client.messages.create
    if not model.startswith("claude-haiku"):
        # If a safety classifier declines, another model answers in the same call.
        request |= {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
        create = client.beta.messages.create

    for _ in range(2):
        started = time.monotonic()
        try:
            response = create(**request)
        except (anthropic.AuthenticationError, anthropic.CredentialsError) as e:
            raise NoCredentials("the API credentials do not work, sign in again") from e
        except TypeError as e:
            # The SDK reports missing credentials as a TypeError when it builds the request.
            if "authentication method" not in str(e):
                raise
            raise NoCredentials("no API credentials found, see the README") from e
        except anthropic.APIStatusError as e:
            raise ReviewError(f"API error {e.status_code}: {e.message}") from e
        except anthropic.APIConnectionError as e:
            raise ReviewError("could not reach the API") from e
        usage.add(response, model, time.monotonic() - started)
        if response.stop_reason != "schema_enforcement_failed":
            break
    if response.stop_reason not in ("end_turn", "tool_use"):
        raise ReviewError(f"model stopped early: {response.stop_reason}")
    return response
