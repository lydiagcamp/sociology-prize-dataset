"""Step 8e: send articles to a language model through OpenRouter, one article per call, and save every answer.

Each call sends one promptbook version (code/promptbook/v1.md, ...) followed by the full text of one article.
The complete answer is saved, never edited:
    data/08_methods/llm/<promptbook>/<model>/run_<n>/<Key>.json
with the settings, the fingerprints of the promptbook and the text, the cost and the time. Running the same command
again only sends what is still missing.

Sometimes the model gets stuck while reasoning and runs out of space before it answers. The same request is then sent
again, up to 3 times in all. The answers that were not valid are kept in an invalid/ folder, so that they can be counted.

Safeguards
    - a promptbook that differs from its frozen fingerprint is refused, and so is a changed text
    - the held-out articles are refused without --final (they are used once, with the final promptbook)
    - it stops starting new calls once --max-cost dollars are spent (default 1)
    - one fixed host per model, no switching to another, and only hosts that do not keep the data for training

Usage
    python3 code/build/08e_run_model.py --prompt v1 --model gemma --sample pilot --dry-run   (free: only counts)
    python3 code/build/08e_run_model.py --prompt v1 --model gemma --sample pilot
The OpenRouter key is asked for (hidden), or read from OPENROUTER_API_KEY. It is never saved.
"""

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from getpass import getpass
from pathlib import Path
from threading import Lock

import requests

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/08_methods"
PROMPTS = ROOT / "code/promptbook"
OUT = DATA / "llm"
URL = "https://openrouter.ai/api/v1/chat/completions"

# Price in dollars per million tokens (input, output), checked on 2026-12-27; only used by --dry-run.
# The GPT models don't accept a temperature.
MODELS = {
    "gemma": {"model": "google/gemma-4-31b-it", "host": "parasail/fp8", "price": (0.15, 0.40),
              "settings": {"temperature": 0, "seed": 1}},
    "luna": {"model": "openai/gpt-5.6-luna", "host": "openai", "price": (0.20, 1.20), "settings": {"seed": 1}},
    "terra": {"model": "openai/gpt-5.6-terra", "host": "openai", "price": (2.00, 12.00), "settings": {"seed": 1}},
}
COMMON = {"max_tokens": 16000, "reasoning": {"effort": "medium"}}
ATTEMPTS = 3  # times an article is sent when the answer is not valid
GUESSED_OUTPUT = 2000  # tokens per answer, for --dry-run

METHOD = ("label", "other_name", "other_kind", "quote")
KINDS, BASES = ["quantitative", "qualitative", "unsure", ""], ["stated", "design", "both", ""]


def promptbook_labels(version):
    """The method labels a promptbook defines: the lines "- label: ..." of its METHODS section."""
    text = (PROMPTS / f"{version}.md").read_text(encoding="utf-8")
    return re.findall(r"^- ([a-z_]+):", re.split(r"\n(?:CAUSAL CLAIM|ANSWER)\n", text.split("\nMETHODS\n")[1])[0], re.M)


def asks_causal(prompt):
    """Promptbooks v1 to v3 ask whether the authors claim causality; from v4 on they ask for only_theory instead."""
    return "\nCAUSAL CLAIM\n" in prompt


def schema(labels, causal):
    """The format every answer must follow."""
    def strict(properties):
        return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}
    text = {"type": "string"}
    method = strict({"label": {"type": "string", "enum": labels}, "other_name": text,
                     "other_kind": {"type": "string", "enum": KINDS}, "quote": text})
    yes_no = {"type": "integer", "enum": [0, 1]}
    extra = ({"causal_claim": yes_no, "causal_basis": {"type": "string", "enum": BASES}, "causal_quote": text}
             if causal else {"only_theory": yes_no})
    return strict({"methods": {"type": "array", "items": method}, **extra, "note": text})


class Stop(Exception):
    """A problem that would make every other call fail too."""


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def fingerprints(path):
    return {name: h for h, name in (line.split(maxsplit=1) for line in path.read_text().splitlines())}


def problem(answer, labels, causal):
    """What is wrong with an answer, or "" when it follows the promptbook's format."""
    if not isinstance(answer, dict) or set(answer) != set(schema(labels, causal)["required"]):
        return "wrong fields"
    if not isinstance(answer["methods"], list):
        return "methods is not a list"
    for m in answer["methods"]:
        if not isinstance(m, dict) or set(m) != set(METHOD):
            return "wrong method fields"
        if m["label"] not in labels or m["other_kind"] not in KINDS:
            return "unknown label"
    if causal and (answer["causal_claim"] not in (0, 1) or answer["causal_basis"] not in BASES):
        return "unknown causal code"
    if not causal and answer["only_theory"] not in (0, 1):
        return "unknown only_theory code"
    return ""


def request_body(spec, prompt, text, labels):
    return {"model": spec["model"],
            "messages": [{"role": "user", "content": f"{prompt}\n\nKEY PAPER\n<<<\n{text}\n>>>"}],
            "response_format": {"type": "json_schema",
                                "json_schema": {"name": "methods", "strict": True, "schema": schema(labels, asks_causal(prompt))}},
            "provider": {"order": [spec["host"]], "allow_fallbacks": False, "require_parameters": True,
                         "data_collection": "deny"},
            **COMMON, **spec["settings"]}


def call(body, key, tries=5):
    """Send one request; wait and try again when the service is busy."""
    for attempt in range(tries):
        try:
            r = requests.post(URL, json=body, headers={"Authorization": f"Bearer {key}"}, timeout=600)
            data = r.json()
        except (requests.RequestException, ValueError) as e:
            data, code = {}, type(e).__name__
        else:
            code = data["error"].get("code", r.status_code) if "error" in data else r.status_code
            if code == 200:
                return data
            if code in (400, 401, 402, 403, 404):
                raise Stop(f"OpenRouter refused the call ({code}): {data.get('error', {}).get('message', '')}")
        if attempt < tries - 1:
            time.sleep(2 ** (attempt + 1))
    raise RuntimeError(f"no answer after {tries} tries ({code})")


def cost_of(data):
    """Dollars for one answer. With a provider's own key linked to the OpenRouter account ("byok"), OpenRouter reports
    0 and the provider bills the owner of that key, so the provider's price is counted too."""
    usage = data.get("usage") or {}
    linked = (usage.get("cost_details") or {}).get("upstream_inference_cost") if usage.get("is_byok") else 0
    return (usage.get("cost") or 0) + (linked or 0)


def chosen_keys(sample):
    with open(DATA / "coding_samples.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    if sample == "pilot":
        return [r["Key"] for r in rows if r["Role"] == "pilot"]
    if sample == "pool":  # the development articles that are not in the pilot
        return [r["Key"] for r in rows if r["Role"] == "pool"]
    if sample == "uncoded":  # the pool without the articles chosen in earlier rounds
        done = {k for p in DATA.glob("round_*_selection.csv") for k in chosen_keys(p.name.removesuffix("_selection.csv"))}
        return [r["Key"] for r in rows if r["Role"] == "pool" and r["Key"] not in done]
    if sample == "development":
        return [r["Key"] for r in rows if r["Sample"] == "development"]
    if sample == "held_out":
        return [r["Key"] for r in rows if r["Role"] == "code"]
    if sample == "held_out_30":  # numbers 7 to 36; only once the hand codes are finished and frozen
        codes = (DATA / "held_out_30_codes.csv").read_bytes()
        if fingerprints(DATA / "hand_codes_SHA256SUMS.txt").get("held_out_30_codes.csv") != hashlib.sha256(codes).hexdigest():
            sys.exit("The hand codes of the held-out articles are not frozen or were changed after they were frozen.")
        return [r["Key"] for r in csv.DictReader(codes.decode("utf-8").splitlines())]
    if sample.startswith("round_"):  # the articles of one round of active sampling
        with open(DATA / f"{sample}_selection.csv", newline="") as f:
            return [r["Key"] for r in csv.DictReader(f)]
    with open(DATA / "text_check.csv", newline="") as f:
        return [r["Key"] for r in csv.DictReader(f)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True, help="promptbook version, for example v1")
    ap.add_argument("--model", required=True, choices=MODELS)
    ap.add_argument("--sample", required=True, choices=["pilot", "pool", "uncoded", "round_1", "round_2", "round_3", "development", "held_out", "held_out_30",
                                                              "all"])
    ap.add_argument("--run", default="1", help="number of the repeat, to measure stability")
    ap.add_argument("--temperature", type=float, help="instead of the usual one, to find uncertain articles; "
                                                      "saved as run_t<temperature>")
    ap.add_argument("--max-cost", type=float, default=1.0, help="dollars")
    ap.add_argument("--workers", type=int, default=4, help="calls at the same time")
    ap.add_argument("--final", action="store_true", help="needed for held_out, held_out_30 and all")
    ap.add_argument("--dry-run", action="store_true", help="count and estimate the cost, send nothing")
    a = ap.parse_args()

    if a.sample in ("held_out", "held_out_30", "all") and not (a.final or a.dry_run):
        sys.exit("This sample contains held-out articles. Add --final only once the promptbook and model are final.")
    prompt = (PROMPTS / f"{a.prompt}.md").read_text(encoding="utf-8")
    if fingerprints(PROMPTS / "SHA256SUMS.txt").get(f"{a.prompt}.md") != sha(prompt):
        sys.exit(f"{a.prompt}.md is not frozen or was changed after it was frozen. Make a new version instead.")

    spec, labels = MODELS[a.model], promptbook_labels(a.prompt)
    if a.temperature is not None:
        if "temperature" not in spec["settings"]:
            sys.exit(f"{a.model} does not accept a temperature.")
        spec = {**spec, "settings": {**spec["settings"], "temperature": a.temperature}}
        a.run = f"t{a.temperature:g}"
    folder = OUT / a.prompt / a.model / f"run_{a.run}"
    known = fingerprints(DATA / "text_SHA256SUMS.txt")
    todo = []
    for key in chosen_keys(a.sample):
        if (folder / f"{key}.json").exists():
            continue
        text = (DATA / f"text/{key}.txt").read_text(encoding="utf-8")
        if known[f"text/{key}.txt"] != sha(text):
            sys.exit(f"The text of {key} differs from its fingerprint.")
        todo.append((key, text))

    tokens = sum(len(prompt) + len(t) for _, t in todo) / 4
    estimate = (tokens * spec["price"][0] + len(todo) * GUESSED_OUTPUT * spec["price"][1]) / 1e6
    print(f"{len(todo)} articles to send to {spec['model']}, about {tokens:,.0f} tokens, roughly ${estimate:.2f}")
    if a.dry_run or not todo:
        return
    api_key = os.environ.get("OPENROUTER_API_KEY") or getpass("OpenRouter key (hidden): ")
    folder.mkdir(parents=True, exist_ok=True)
    state, lock = {"cost": 0.0, "ok": 0, "bad": 0, "stop": ""}, Lock()

    def attempt(key, text):
        """Send one article once and save the answer. Returns what is wrong with it, "" if valid, None if stopped."""
        with lock:
            if not state["stop"] and state["cost"] >= a.max_cost:
                state["stop"] = f"the limit of ${a.max_cost:.2f} was reached"
            if state["stop"]:
                return None
        body = request_body(spec, prompt, text, labels)
        try:
            data = call(body, api_key)
        except Stop as e:
            with lock:
                state["stop"] = str(e)
            return None
        except RuntimeError as e:
            return str(e)
        try:
            wrong = problem(json.loads(data["choices"][0]["message"]["content"]), labels, asks_causal(prompt))
        except (KeyError, IndexError, TypeError, ValueError):
            wrong = "no complete answer"
        record = {"key": key, "promptbook": a.prompt, "promptbook_sha256": sha(prompt), "text_sha256": sha(text),
                  "sent_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "request": {k: v for k, v in body.items() if k != "messages"}, "response": data}
        with lock:
            state["cost"] += cost_of(data)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
        path = folder / "invalid" / f"{key}.{stamp}.json" if wrong else folder / f"{key}.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        return wrong

    def work(item):
        for n in range(1, ATTEMPTS + 1):
            wrong = attempt(*item)
            if wrong is None:
                return
            if not wrong:
                with lock:
                    state["ok"] += 1
                return
            print(f"{item[0]}: {wrong} (try {n} of {ATTEMPTS})")
        with lock:
            state["bad"] += 1

    with ThreadPoolExecutor(a.workers) as pool:
        list(pool.map(work, todo))
    print(f"{state['ok']} saved, {state['bad']} failed, ${state['cost']:.4f} spent")
    if state["stop"]:
        sys.exit(f"Stopped early: {state['stop']}")


if __name__ == "__main__":
    main()
