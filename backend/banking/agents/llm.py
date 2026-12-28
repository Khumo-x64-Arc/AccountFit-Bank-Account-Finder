"""Calls to Groq. Nothing a user wrote is ever put in the server log."""
import json
import logging
import re
from functools import lru_cache

import groq
from django.conf import settings

log = logging.getLogger(__name__)


class Unavailable(Exception):
    """Groq can't answer now. The message is safe to show to the user."""


class BadToolCall(Exception):
    """The model called a tool in a way Groq couldn't read."""


@lru_cache(maxsize=1)
def _client(key):
    return groq.Groq(api_key=key, timeout=20, max_retries=1)


def ready():
    return bool(settings.GROQ["key"])


def complete(model, messages, **options):
    """One reply from a model, as the SDK's message object."""
    if not ready():
        raise Unavailable("The chat isn't switched on yet.")
    if model.startswith("openai/gpt-oss"):
        options = {"reasoning_effort": "low", "include_reasoning": False, **options}
    try:
        reply = _client(settings.GROQ["key"]).chat.completions.create(
            model=model, messages=messages, **{"temperature": 0.2, "max_completion_tokens": 1500, **options})
        return reply.choices[0].message
    except groq.RateLimitError:
        log.warning("Groq rate limit reached for %s", model)
        raise Unavailable("The chat is busy. Wait a minute, then send your message again.") from None
    except groq.BadRequestError as e:
        if "tool_use_failed" in str(e.body):
            raise BadToolCall from None
        log.error("Groq refused a request to %s (400)", model)
    except groq.APIStatusError as e:
        log.error("Groq error %s for %s. 401 means a wrong GROQ_API_KEY, 404 a model that no longer exists.", e.status_code, model)
    except groq.GroqError as e:
        log.error("Groq couldn't be reached: %s", type(e).__name__)
    raise Unavailable("The chat isn't available right now. Try again in a few minutes.")


def tool(name, description, properties=None):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": properties or {}, "required": [], "additionalProperties": False}}}


def run_tools(model, messages, tools, call, rounds=4):
    """Let the model use tools until it answers. `call(name, arguments)` returns a dict. Gives (answer, tool results)."""
    messages, results, slips = list(messages), [], 0
    for turn in range(rounds + 1):
        try:
            reply = complete(model, messages, **({"tools": tools, "tool_choice": "auto"} if turn < rounds else {}))
        except BadToolCall:
            slips += 1
            if slips > 1:
                break
            continue
        if not reply.tool_calls:
            return tidy(reply.content), results
        messages.append({"role": "assistant", "content": reply.content or "", "tool_calls": [
            {"id": t.id, "type": "function", "function": {"name": t.function.name, "arguments": t.function.arguments}} for t in reply.tool_calls]})
        for t in reply.tool_calls:
            try:
                arguments = json.loads(t.function.arguments or "{}")
                assert isinstance(arguments, dict)
                result = call(t.function.name, {k: v for k, v in arguments.items() if v is not None})
            except (ValueError, TypeError, AssertionError):
                result = {"error": "Those arguments don't fit this tool. Check them and try again."}
            results.append(result)
            messages.append({"role": "tool", "tool_call_id": t.id, "name": t.function.name, "content": json.dumps(result, default=str)})
    return "", results


def tidy(text):
    """Plain text. The front end shows answers as text, never as HTML."""
    text = re.sub(r"\*\*|__|`|^#+\s*", "", text or "", flags=re.M)
    return re.sub(r"^\s*[*•]\s+", "- ", text, flags=re.M).strip()


# ---------- checking figures ----------
NUMBER = r"\d{1,3}(?:[ ,\u00a0\u202f]\d{3})+(?!\d)(?:\.\d+)?|\d+(?:\.\d+)?"


def numbers(text):
    return [float(re.sub(r"[ ,\u00a0\u202f]", "", n)) for n in re.findall(NUMBER, text)]


def unsupported(answer_numbers, source):
    """Numbers in an answer that aren't in its source. Whole numbers may be rounded."""
    known = numbers(source)
    return [n for n in answer_numbers if not any(abs(n - k) <= (0.5 if n.is_integer() else 0.005) + 1e-9 for k in known)]
