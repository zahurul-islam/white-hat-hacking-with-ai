"""A small client for language models with the common chat interface.

Choose a model with one setting:
    LLM=ollama       free, runs on your own computer (the default)
    LLM=openrouter   free models on the internet, needs a free key
    LLM=deepseek     DeepSeek V4.1 Flash, needs a key and costs a little
Then test the connection:  python3 -m wha.llm
"""
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

# name: (address, model, variable that holds the key, extra settings)
CHOICES = {
    "ollama": ("http://127.0.0.1:11434/v1", "qwen3.5:4b", None,
               {"reasoning_effort": "none"}),
    "openrouter": ("https://openrouter.ai/api/v1", "openrouter/free",
                   "OPENROUTER_API_KEY", {}),
    "deepseek": ("https://api.deepseek.com", "deepseek-flash",
                 "DEEPSEEK_API_KEY", {"thinking": {"type": "disabled"}}),
}
HELP = {
    400: "the server did not accept a setting; see LLM_EXTRA",
    401: "the key is missing or wrong",
    402: "the account has no credit left",
    404: "the server does not know this model; see LLM_MODEL",
    429: "too many requests; wait, or use another model",
}
LOCAL = ("127.0.0.1", "localhost", "::1")
used = {"calls": 0, "input": 0, "output": 0}


class ModelError(Exception):
    """The model could not answer. The text says what to do."""


class BadReply(ModelError):
    """The server answered, but the answer cannot be used."""


def settings():
    """Read the choice from the environment. The key stays there."""
    name = os.environ.get("LLM", "ollama")
    if name not in CHOICES:
        raise ModelError(f"LLM={name}: choose from {', '.join(CHOICES)}")
    url, model, variable, extra = CHOICES[name]
    if "LLM_URL" in os.environ:       # your own server
        url, variable, extra = os.environ["LLM_URL"], "LLM_KEY", {}
    key = os.environ.get(variable, "") if variable else ""
    if variable not in (None, "LLM_KEY") and not key:
        raise ModelError(f"LLM={name} needs a key in {variable}")
    local = urlsplit(url).hostname in LOCAL
    if key and not local and not url.startswith("https://"):
        raise ModelError("a key is only sent over https")
    extra = {**extra, **json.loads(os.environ.get("LLM_EXTRA", "{}"))}
    return url.rstrip("/"), os.environ.get("LLM_MODEL", model), key, extra


def send(url, body, key, tries=4):
    """Post the request. Wait and try again if the server is busy."""
    request = urllib.request.Request(
        url + "/chat/completions", json.dumps(body).encode(),
        {"Content-Type": "application/json"})
    if key:                     # and never pass it on to another address
        request.add_unredirected_header("Authorization", f"Bearer {key}")
    connect = urllib.request.urlopen
    if urlsplit(url).hostname in LOCAL:     # no proxy on the way
        connect = urllib.request.build_opener(
            urllib.request.ProxyHandler({})).open
    for turn in range(1, tries + 1):
        try:
            with connect(request, timeout=300) as answer:
                return json.load(answer)
        except ValueError:
            raise BadReply("the answer is not JSON") from None
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and turn < tries:
                time.sleep(3 * 2 ** turn)
                continue
            raise ModelError(
                f"HTTP {e.code}: {HELP.get(e.code, e.reason)}") from None
        except (OSError, http.client.HTTPException) as e:
            why = getattr(e, "reason", e)
            raise ModelError(
                f"no answer from {url} ({why}); is it running?") from None


def chat(messages, tools=None, **more):
    """Send the messages and return the model's reply as a dict."""
    url, model, key, extra = settings()
    body = {"model": model, "messages": messages, "max_tokens": 700,
            "temperature": 0.7, **extra, **more}
    if tools:
        body["tools"] = tools
    answer = send(url, body, key)
    try:
        reply = {**answer["choices"][0]["message"]}
    except (KeyError, IndexError, TypeError):
        raise BadReply(
            f"no reply in the answer: {str(answer)[:200]}") from None
    for call in reply.get("tool_calls") or []:
        try:
            call["function"]["name"], call["function"]["arguments"]
        except (KeyError, TypeError):
            raise BadReply("a tool call without name or arguments"
                           ) from None
    count = answer.get("usage") or {}
    used["calls"] += 1
    used["input"] += count.get("prompt_tokens") or 0
    used["output"] += count.get("completion_tokens") or 0
    return reply


def ask(prompt, system="You are a helpful assistant.", **more):
    """One question, one answer, as plain text."""
    reply = chat([{"role": "system", "content": system},
                  {"role": "user", "content": prompt}], **more)
    return reply.get("content") or ""


def tool(name, description, **fields):
    """Describe one tool in the form the model expects."""
    kinds = {field: {"type": kind} for field, kind in fields.items()}
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": kinds,
                       "required": list(fields)}}}


def main():
    """Test the connection, and test whether the model can use tools."""
    try:
        url, model, _, _ = settings()
        print("server:", url)
        print("model: ", model)
        print("answer:", ask("Reply with one word: ready")[:60].strip())
        clock = tool("get_time", "Get the time in a city", city="string")
        reply = chat([{"role": "user", "content":
                       "What time is it in Paris? Use the tool."}], [clock])
    except ModelError as problem:
        print("PROBLEM:", problem)
        return 1
    good = bool(reply.get("tool_calls"))
    print("tools: ", "yes" if good else "NO: choose another model")
    print("used:  ", used)
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
