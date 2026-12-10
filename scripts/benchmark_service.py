"""Added in this derivative: read-only local HTTP benchmark, never executes tools."""
import argparse
import json
import math
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
from settings import load_config, prepare_directories


def percentile(values, q):
    if not values:
        return None
    ordered = sorted(values)
    return round(ordered[max(0, math.ceil(q * len(ordered)) - 1)], 3)


def request(base, path, token, payload=None):
    headers = {"Authorization": "Bearer " + token}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    with urlopen(Request(base + path, data=data, headers=headers), timeout=90) as response:
        return json.load(response)


def measure(operation, valid):
    start = time.perf_counter()
    try:
        ok = bool(valid(operation()))
        error = None if ok else "unexpected_response"
    except Exception as exc:
        ok, error = False, type(exc).__name__
    return {"ok": ok, "ms": round((time.perf_counter() - start) * 1000, 3),
            "error": error}


def summarize(samples):
    durations = [sample["ms"] for sample in samples if sample["ok"]]
    return {"runs": len(samples), "valid": len(durations),
            "valid_ratio": len(durations) / len(samples),
            "p50_ms": percentile(durations, .5), "p95_ms": percentile(durations, .95),
            "samples": samples}


def message(response):
    return response["choices"][0]["message"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=20)
    args = parser.parse_args()
    if not 1 <= args.runs <= 100:
        parser.error("--runs must be between 1 and 100")
    cfg = load_config()
    prepare_directories()
    base = "http://127.0.0.1:" + str(cfg["port"])
    token = cfg["api_key"]
    prompt = (ROOT / "prompts/robot.txt").read_text(encoding="utf-8")
    tools = json.loads((ROOT / "tests/robot-tools.json").read_text(encoding="utf-8"))

    def chat(text, include_tools):
        payload = {"max_tokens": 80, "stream": False, "messages": [
            {"role": "system", "content": prompt}, {"role": "user", "content": text}]}
        if include_tools:
            payload["tools"] = tools
        return request(base, "/v1/chat/completions", token, payload)

    cases = {
        "health": (lambda: request(base, "/health", token), lambda value: isinstance(value, dict)),
        "text": (lambda: chat("你能做什么？", False), lambda value: bool(message(value).get("content"))),
        "tool": (lambda: chat("向前移动一厘米", True), lambda value: bool(message(value).get("tool_calls"))),
    }
    result = {"measurement": "local_http_response_only", "hardware_verified": False,
              "device_actions_executed": False, "cases": {}}
    for name, (operation, valid) in cases.items():
        warmup = measure(operation, valid)
        result["cases"][name] = {"warmup": warmup, **summarize([
            measure(operation, valid) for _ in range(args.runs)])}
    output = ROOT / "logs/benchmark.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
