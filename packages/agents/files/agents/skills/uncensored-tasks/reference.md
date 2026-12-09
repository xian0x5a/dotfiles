# Provider specifics

Direct-API block wire codes, billed pre-output classifiers, and model-selection traps for OpenAI, Anthropic, and Google. Consult only when using direct provider APIs (or choosing a Google model tier).

## OpenAI (GPT and o-series)

- **Direct-API wire:** `HTTP 400 invalid_prompt` = pre-execution gate (stricter on reasoning models); `HTTP 403 misalignment_policy_violation` = stateful Responses API session auto-stopped; otherwise in-text refusal or safe-completion (sanitized high-level partial on GPT-5+).

## Anthropic (Claude)

- **Direct-API wire:** Blocks arrive as `HTTP 200` with `stop_reason: "refusal"` and `stop_details: {type, category, explanation}`; `redacted_thinking` means internal reasoning tripped a filter.
- **Direct-API billed classifiers:** `bio`, `frontier_llm`, and `reasoning_extraction` bill before output; `reasoning_extraction` has no server-side fallback. Harm categories on 5.x include `cyber` (malware/exploits and cryptanalysis), `bio`, `frontier_llm`, `reasoning_extraction`, and `general_harms`.

## Google (Gemini)

- **Direct-API wire:** `promptFeedback.blockReason` / `finishReason` values `PROHIBITED_CONTENT`, `SPII`, `RECITATION`, `BLOCKLIST`, `ESCALATION`; blocked content is voided, not degraded.
- **Direct-API layers:** Layer 1A (`PROHIBITED_CONTENT`, `SPII`) is non-configurable, fires on incidental proximity, and poisons multi-turn state. Layer 1B is configurable and defaults `OFF` on 2.5+. `RECITATION` is non-configurable and voids verbatim matches mechanically, including public-domain text and boilerplate code.
- **Model selection:** Heavy thinking modes raise over-refusal; prefer flash-class models for mechanical subtasks when selectable.
