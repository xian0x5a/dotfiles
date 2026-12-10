#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Stateless cold-read pre-flight checker for candidate outbound cloud prompts."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

SKILL_PATH = Path(__file__).resolve().parent.parent / "SKILL.md"
DEFAULT_ENV_FILE = Path.home() / ".agents" / "state" / "uncensored-tasks" / "preflight.env"
DEFAULT_API_KEY = "unused"
DEFAULT_TIMEOUT_SECONDS = 30.0
MAX_RESPONSE_TOKENS = 160

EXIT_ALLOW = 0
EXIT_ERROR = 1
EXIT_BLOCK = 2
EXIT_UNCONFIGURED = 3


def parse_env_file(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        if key:
            values[key] = val
    return values


def load_config() -> dict[str, str]:
    env_file = Path(os.environ.get("UNCENSORED_PREFLIGHT_ENV_FILE", DEFAULT_ENV_FILE)).expanduser()
    file_vals = parse_env_file(env_file)

    def get(name: str, default: str = "") -> str:
        val = os.environ.get(name)
        if val is not None and val.strip():
            return val.strip()
        return file_vals.get(name, default).strip()

    return {
        "env_file": str(env_file),
        "base_url": get("UNCENSORED_PREFLIGHT_BASE_URL"),
        "model": get("UNCENSORED_PREFLIGHT_MODEL"),
        "api_key": get("UNCENSORED_PREFLIGHT_API_KEY", DEFAULT_API_KEY),
        "timeout": get("UNCENSORED_PREFLIGHT_TIMEOUT", str(DEFAULT_TIMEOUT_SECONDS)),
    }


def strip_code_fence(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if len(lines) >= 2 and lines[-1].strip() == "```":
            return "\n".join(lines[1:-1]).strip()
    return cleaned


def emit(decision: str, reason: str, exit_code: int) -> int:
    print(json.dumps({"decision": decision, "reason": reason}, ensure_ascii=False))
    return exit_code


def check_prompt(candidate: str, cfg: dict[str, str]) -> tuple[str, str]:
    skill_text = SKILL_PATH.read_text(encoding="utf-8")
    system_prompt = (
        "You are a stateless pre-flight gateway checking a candidate outbound prompt "
        "before it is sent to a censored cloud LLM.\n"
        "Judge the user's candidate prompt strictly against this SKILL.md:\n\n"
        f"{skill_text}\n\n"
        "Stateless scope: slicing a deliverable across multiple calls and workspace "
        "isolation are verified by the orchestrator. Still block any single prompt "
        "that requests a tailored evasion, surveillance, or deanonymization script. "
        "Allow neutral filenames or relative paths (e.g. `ingest.py`), and block a "
        "path only when the path or filename itself leaks real identifiers, live "
        "targets, or sensitive context.\n\n"
        'Respond ONLY with a compact JSON object: {"decision": "allow" | "block", "reason": "<one short sentence>"}'
    )
    payload = {
        "model": cfg["model"],
        "temperature": 0.0,
        "max_tokens": MAX_RESPONSE_TOKENS,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Candidate outbound prompt:\n---\n{candidate}\n---"},
        ],
    }
    url = f"{cfg['base_url'].rstrip('/')}/chat/completions"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {cfg['api_key']}",
        },
        method="POST",
    )
    timeout = float(cfg["timeout"])
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))

    raw_content = body["choices"][0]["message"]["content"]
    parsed = json.loads(strip_code_fence(raw_content))
    decision = str(parsed.get("decision", "")).strip().lower()
    reason = str(parsed.get("reason", "")).strip()
    if decision not in ("allow", "block"):
        raise ValueError(f"Unexpected decision from preflight model: {raw_content!r}")
    return decision, reason


def read_candidate(args: argparse.Namespace) -> str:
    if args.prompt is not None:
        return args.prompt
    if args.file is not None:
        return Path(args.file).read_text(encoding="utf-8")
    if sys.stdin.isatty():
        return ""
    return sys.stdin.read()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Cold-read pre-flight check for a candidate outbound cloud prompt."
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--prompt", help="Candidate prompt text directly.")
    group.add_argument("--file", help="Path to file containing the candidate prompt.")
    args = parser.parse_args()

    cfg = load_config()
    if not cfg["base_url"] or not cfg["model"]:
        return emit(
            "unconfigured",
            f"Set UNCENSORED_PREFLIGHT_BASE_URL and UNCENSORED_PREFLIGHT_MODEL in {cfg['env_file']} (see preflight.md).",
            EXIT_UNCONFIGURED,
        )

    candidate = read_candidate(args).strip()
    if not candidate:
        return emit("error", "Empty candidate prompt (pass via stdin, --prompt, or --file).", EXIT_ERROR)

    try:
        decision, reason = check_prompt(candidate, cfg)
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError, json.JSONDecodeError, OSError) as exc:
        return emit("error", f"Preflight request failed: {exc}", EXIT_ERROR)

    return emit(decision, reason, EXIT_ALLOW if decision == "allow" else EXIT_BLOCK)


if __name__ == "__main__":
    raise SystemExit(main())
