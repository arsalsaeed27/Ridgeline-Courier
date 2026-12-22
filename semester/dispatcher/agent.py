"""The semester LLM dispatcher: a ReAct loop on Groq's tool calling (Task 4 part 3).

Loop per request: Thought (the model's reasoning or text) -> Action (ONE tool call) -> Observation (the tool's
dict) -> ... until the model answers in text or 8 tool calls are used. Every step is written to a trace file
in semester/report/llm_traces/semester/.

Model: the OEL's configured model (oel/config.py, llm_model). Key: GROQ_API_KEY from .env, read by python-dotenv;
the key is never printed, logged or written to a trace.
Errors are reported separately: rate limits (retried with backoff, then counted), model errors (the model wrote
a malformed tool call), and other API failures. A wrong answer is a request whose tool sequence is wrong.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from oel.config import load_config
from oel.stamp import stamp
from semester.dispatcher import tools

ROOT = Path(__file__).resolve().parents[2]
TRACE_DIR = ROOT / "semester" / "report" / "llm_traces" / "semester"
REQUESTS = ROOT / "semester" / "dispatcher" / "requests.md"
MAX_TOOL_CALLS = 8
MAX_RETRIES = 3

TOOL_SCHEMAS = [
    {"type": "function", "function": {"name": "plan_route", "description": "Plan an OEL route from start to goal. Returns a route_id.",
      "parameters": {"type": "object", "properties": {"start": {"type": "array", "items": {"type": "integer"}},
                     "goal": {"type": "array", "items": {"type": "integer"}}}, "required": ["start", "goal"]}}},
    {"type": "function", "function": {"name": "simulate", "description": "Planned cost and cell count of a route_id from plan_route.",
      "parameters": {"type": "object", "properties": {"route": {"type": "string"}}, "required": ["route"]}}},
    {"type": "function", "function": {"name": "reschedule", "description": "Reschedule parcels by id with the CSP (frozen rules).",
      "parameters": {"type": "object", "properties": {"pool": {"type": "array", "items": {"type": "integer"}}}, "required": ["pool"]}}},
    {"type": "function", "function": {"name": "query_risk", "description": "P(delay) and road factor for a time slot 0-7.",
      "parameters": {"type": "object", "properties": {"slot": {"type": "integer"}}, "required": ["slot"]}}},
]


class RateLimit(Exception):
    """The API kept returning rate-limit errors after the retries."""


class ModelError(Exception):
    """The model produced a malformed tool call (not a rate limit)."""


class ApiError(Exception):
    """Another API failure that retrying cannot fix."""


def system_prompt():
    """The system prompt: the tools, the stop cells, the slot range. No key, no secrets."""
    cfg = load_config()
    stops = "\n".join(f"  stop {i}: {list(s)}" for i, s in enumerate(cfg.stops))
    return ("You are the dispatcher of a delivery control tower. Use the tools to answer. "
            "Call one tool at a time. When you have the answer, reply in plain text.\n"
            f"Depot: {list(cfg.start)}\nStops:\n{stops}\n"
            "Time slots are 0 to 7. Parcel ids are 0 to 42. Use the exact cells above; never invent coordinates.")


def client():
    """The Groq client, built once with the key from .env (never printed)."""
    import groq
    from dotenv import load_dotenv
    load_dotenv()
    return groq.Groq(timeout=60), groq


def chat(cl, groq, messages):
    """One model call with retries on rate limits and connection errors (2, 4, 8 s)."""
    transient = (groq.APIConnectionError, groq.APITimeoutError, groq.RateLimitError, groq.InternalServerError)
    for attempt in range(MAX_RETRIES + 1):
        try:
            return cl.chat.completions.create(model=load_config().llm_model, messages=messages,
                                              tools=TOOL_SCHEMAS, tool_choice="auto", temperature=0.0)
        except transient as err:
            if attempt == MAX_RETRIES:
                if isinstance(err, groq.RateLimitError):
                    raise RateLimit(str(err)[:300]) from None
                raise ApiError(f"{type(err).__name__}: {str(err)[:300]}") from None
            time.sleep(2 ** (attempt + 1))
        except groq.BadRequestError as err:
            raise ModelError(str(err)[:300]) from None
        except groq.APIStatusError as err:
            raise ApiError(f"{type(err).__name__}: {str(err)[:300]}") from None


def run_request(text, req_id, cl, groq):
    """One request. Returns a dict: tools (in order), answer, steps, status, trace path."""
    tools.ROUTES.clear()
    messages = [{"role": "system", "content": system_prompt()}, {"role": "user", "content": text}]
    trace = [f"# Request {req_id}", "", stamp(), "", f"Request: {text}", ""]
    called, status, answer, steps = [], "ok", "", 0
    try:
        while True:
            resp = chat(cl, groq, messages)
            msg = resp.choices[0].message
            thought = (getattr(msg, "reasoning", None) or msg.content or "").strip()
            calls = msg.tool_calls or []
            if not calls:
                answer = (msg.content or "").strip()
                trace += [f"## Final answer", "", answer, ""]
                break
            if steps >= MAX_TOOL_CALLS:
                status = "step_limit"
                trace += ["## Step limit reached", ""]
                break
            call = calls[0]                                   # ONE tool call per step
            steps += 1
            name, args = call.function.name, call.function.arguments
            observation = tools.call(name, args)
            called.append(name)
            trace += [f"## Step {steps}", "", f"Thought: {thought or '(none)'}", "",
                      f"Action: {name}({args})", "", f"Observation: {json.dumps(observation, default=str)}", ""]
            messages.append({"role": "assistant", "content": msg.content or "", "tool_calls": [
                {"id": call.id, "type": "function", "function": {"name": name, "arguments": args}}]})
            messages.append({"role": "tool", "tool_call_id": call.id, "name": name,
                             "content": json.dumps(observation, default=str)})
    except RateLimit as err:
        status, answer = "rate_limit", f"(rate limit: {err})"
        trace += [f"## Rate-limit error: {err}", ""]
    except ModelError as err:
        status, answer = "model_error", f"(model error: {err})"
        trace += [f"## Model error (malformed tool call): {err}", ""]
    except ApiError as err:
        status, answer = "api_error", f"(API error: {err})"
        trace += [f"## API error: {err}", ""]
    TRACE_DIR.mkdir(parents=True, exist_ok=True)
    path = TRACE_DIR / f"{req_id}.md"
    path.write_text("\n".join(trace) + "\n" + stamp() + "\n", encoding="utf-8")
    return {"id": req_id, "request": text, "tools": called, "answer": answer, "steps": steps,
            "status": status, "trace": str(path.relative_to(ROOT))}


def load_requests():
    """The 10 requests from requests.md: rows '| id | request | expected tool calls |'."""
    rows = []
    for line in REQUESTS.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\|\s*(R\d+[a-z]?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$", line)
        if m:
            rows.append({"id": m.group(1), "request": m.group(2), "expected": [t.strip() for t in m.group(3).split(",")]})
    return rows


def main(only=None):
    cl, groq = client()
    results = []
    for req in load_requests():
        if only and req["id"] not in only:
            continue
        r = run_request(req["request"], req["id"], cl, groq)
        r["expected"] = req["expected"]
        r["passed"] = r["status"] == "ok" and r["tools"] == req["expected"]
        results.append(r)
        print(f"{r['id']} | {r['request']}")
        print(f"   tools: {r['tools']} | expected: {r['expected']} | steps {r['steps']} | status {r['status']}")
        print(f"   answer: {r['answer'][:300]}")
        print(f"   {'PASS' if r['passed'] else 'FAIL'} | trace {r['trace']}")
    passed = sum(1 for r in results if r["passed"])
    rate = sum(1 for r in results if r["status"] == "rate_limit")
    model = sum(1 for r in results if r["status"] == "model_error")
    other = sum(1 for r in results if r["status"] == "api_error")
    wrong = sum(1 for r in results if r["status"] == "ok" and not r["passed"])
    print(f"\npassed {passed} of {len(results)}")
    print(f"rate-limit errors: {rate}; model errors: {model}; other API errors: {other}; wrong answers: {wrong}")
    return results


if __name__ == "__main__":
    import sys
    main(only=set(sys.argv[1:]) or None)
