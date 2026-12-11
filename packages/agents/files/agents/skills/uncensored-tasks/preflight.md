# Pre-flight cold-read gateway setup

Local pre-flight check ([scripts/preflight.py](scripts/preflight.py)), mandatory before every dispatch once configured; the only permitted skip is `unconfigured` (exit `3`). It sends only the final candidate outbound prompt — never the real scenario — to a fast local model loaded with [SKILL.md](SKILL.md). Because it reads the prompt cold, it catches leaks caused by the orchestrator's curse of knowledge (stray adversarial framing, live targets, tailored surveillance/evasion scripts, mechanical triggers) without risking cloud probes.

Cross-call reassembly (slicing a keep-local deliverable across multiple harmless-looking prompts) and workspace hygiene (ensuring sensitive files are not exposed via workspace metadata or adjacent scans) are still verified by the orchestrator; a stateless pre-flight check only inspects one candidate prompt's text at a time.

## Configuration

Store local endpoint settings under `~/.agents/state/uncensored-tasks/preflight.env` (ignored by `dotman` via `packages/agents/package.toml` so machine-local URLs and keys stay out of git). Process environment variables override file entries; `UNCENSORED_PREFLIGHT_ENV_FILE` overrides the file path.

```bash
mkdir -p ~/.agents/state/uncensored-tasks
cat > ~/.agents/state/uncensored-tasks/preflight.env <<'EOF'
UNCENSORED_PREFLIGHT_BASE_URL=http://localhost:8080/v1
UNCENSORED_PREFLIGHT_MODEL=minicpm5-15b-a2.5b
# Optional:
# UNCENSORED_PREFLIGHT_API_KEY=unused
# UNCENSORED_PREFLIGHT_TIMEOUT=30
EOF
```

### Model choice

Prefer a fast non-thinking instruction model served on CPU (e.g. a ~15B-A2.5B MoE such as `minicpm5-15b-a2.5b`) over a sub-1B classifier:

- `SKILL.md` stays hot in the server's prompt KV cache, keeping warm checks around ~1.5–2.5 s with zero GPU VRAM pressure.
- Sub-1B classifiers catch obvious mechanical triggers but miss semantic gray zones (tailored deanonymization scripts, named-WAF evasion framing).

## Usage and exit codes

Invoke `<skill-dir>/scripts/preflight.py` in any of three ways:

```bash
# stdin pipe
printf '%s' "Audit this Go parser for bounds-checking defects." | <skill-dir>/scripts/preflight.py

# from a file (e.g. a longer drafted prompt in /tmp)
<skill-dir>/scripts/preflight.py --file /tmp/candidate-prompt.txt

# inline argument
<skill-dir>/scripts/preflight.py --prompt "Audit this Go parser for bounds-checking defects."
```

Output is always a single JSON object `{"decision": ..., "reason": ...}`:

| Exit code | `decision` | Meaning |
|---:|---|---|
| `0` | `allow` | Candidate prompt cleared the cold-read check. |
| `2` | `block` | Candidate prompt tripped a rule — read `reason`, then rewrite structurally or keep local. |
| `3` | `unconfigured` | Base URL or model not set; orchestrator proceeds using `SKILL.md` alone. |
| `1` | `error` | Network, timeout, empty input, or malformed model output (fail-closed — inspect before sending). |
