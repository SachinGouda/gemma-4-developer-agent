# Gemma 4 Developer Agent — Kaggle Competition Solution

Autonomous software-engineering coding agent built for [**Google - The Gemma 4 Developer Agent Competition**](https://www.kaggle.com/competitions/gemma-4-developer-agent) (Kaggle, Oct–Dec 2026) using Google's declarative Agent Development Kit (`adk-submission`) and `gemma-4-31b-it-qat-w4a16-ct` served via vLLM on 4× NVIDIA L4 GPUs.

## Final Results

- **Best Public Leaderboard:** `0.15` (replicated independently on V8 and V10)
- **Best Private Leaderboard:** `0.12` (2.4× improvement over the initial `0.05` private baseline, replicated identically on V8 and V10)

### Full Iteration Log (V1 → V10)

| Version | Key Changes | Status | Public LB | Private LB |
| :--- | :--- | :--- | :---: | :---: |
| V1 | Dual-agent (`coder` + `analyzer`), `4 min`, no thinking | Complete | `0.06` | `0.05` |
| V2 | `5 min` / `100` turns, grep-first localization | Complete | `0.03` | `0.05` |
| V3 | `3.5 min` / `80` turns, analyzer-first localization, `docs_src` + graph warnings | Complete | `0.08` | `0.05` |
| V4 | V3 prompts + QLoRA adapter (`swe_lora_v2`, rank 16) | Error | — | — |
| V5 | Prompt refinements + LF line-ending fix, no thinking | Complete | `0.06` | `0.03` |
| V6 | V3 baseline re-run with LF line endings | Complete | `0.05` | `0.06` |
| **V7** | Dropped LoRA (restored ~46k KV cache), enabled bounded thinking (`1536`/`1024`), 3-role `AgentTool` (`coder` + `analyzer` + `patch_reviewer`), Phase-2 pytest flags | Complete | **`0.10`** | **`0.10`** |
| **V8** | **Single lean `LlmAgent`** (removed sub-agent handoff overhead), Gemma 4 thinking sampling (`temp: 1.0`, `top_k: 64`, `thinking_budget: 4096`, `max_output_tokens: 10240`), `28` tool calls / `8 min` cap, inline `git diff` self-audit | Complete | **`0.15`** | **`0.12`** |
| V9 | `34` tool calls, `temp: 0.2`, full-file pytest runs | Timed out (>12h) | — | — |
| **V10** | Timeout-safe refinement of V8: `28` tool calls / `5.5 min` / `120s` command timeout, `temp: 0.7`, `thinking_budget: 3072`, `max_output_tokens: 10240`, fast `-k` pytest, PR/export & caller/async tracing | Complete | **`0.15`** | **`0.12`** |

## Final Architecture (V10)

A **single, budget-phased `LlmAgent`** (`agent.yaml`) with all 9 harness tools registered, no LoRA adapters, and zero sub-agent handoff tax:

- **Model:** `gemma-4-31b-it-qat-w4a16-ct` (full ~46k vLLM KV cache preserved)
- **Sampling (`configs/sampling.yaml`):** `temperature: 0.7`, `top_p: 0.95`, `top_k: 64`, `max_output_tokens: 10240`, `thinking_budget: 3072`, `include_thoughts: true`
- **Budgets (`eval_config.yaml`):** `max_tool_calls: 28`, `max_time_minutes: 5.5`, `timeout_seconds: 120`, `max_turns: 65`
- **3-Phase Workflow (`prompts/system.md`):**
  1. **Phase 1 (Calls 1–8) — Locate & Reproduce:** Batched `git grep` + test discovery, caller/subclass/`async def` tracing, minimal `/tmp/repro.py` run before editing.
  2. **Phase 2 (Calls 9–18) — Surgical Fix & Verification:** Exact `edit_file` root-cause edits, PR/feature `__init__.py`/`__all__` checks, `py_compile && python3 /tmp/repro.py` (including edge cases), and fast targeted `-k` pytest matching Phase 2's `-p no:anyio -o timeout=0 -o python_classes="Test* *Test"` flags.
  3. **Phase 3 (Calls 19–28 / on `budget_warning`) — Inline Self-Audit & Submit:** Batched `git status --short; git diff` audit for stray `/workspace` files, protected test/config contamination, and missed edge cases before calling `submit_patch()`.

## Key Engineering Lessons Learned

1. **No-LoRA beat naive QLoRA by a wide margin:** Attaching any LoRA adapter caused vLLM on 4× L4 GPUs to allocate 8 rank-128 LoRA slots, shrinking KV cache from ~46k to ~7.6k tokens. Synthetic diff-hunk trajectories with mismatched tool schemas also degraded Gemma 4's native tool calling.
2. **Bounded thinking mode unlocked a major leap (`0.05` → `0.10` private):** Disabling thoughts (`include_thoughts: false`) hurt multi-step root-cause reasoning and tool-call formatting.
3. **Single-agent beat multi-agent under tight harness budgets (`0.10` → `0.12` private, `0.10` → `0.15` public):** Sub-agent handoffs consumed shared tool calls and wall-clock time re-reading the same files; a single budget-aware agent with batched shell commands and an inline diff audit performed better and faster.
4. **Respecting the 12-hour wall clock across ~120 sequential tasks:** Pairing `max_tool_calls: 28` with fast `-k` pytest runs and higher thinking temperature (`0.7–1.0`) prevented both repetition loops (`temp: 0.2`) and 12-hour timeouts (`V9`).
5. **Harness-specific guardrails matter:** Repeating `{problem_description}` at the bottom of the system prompt survived 14k-token context compaction; banning `search_similar_code` (while keeping it registered) avoided >100k-char context-overflow crashes; enforcing LF (`\n`) line endings avoided cross-platform packaging issues.

## Repository Structure

```text
├── agent.yaml                         # Root ADK LlmAgent configuration (final V10)
├── configs/
│   └── sampling.yaml                  # Gemma 4 thinking & sampling parameters
├── eval_config.yaml                   # Per-task execution budgets
├── prompts/
│   └── system.md                      # Budget-phased engineering & self-audit prompt
├── build_submission.py                # Static validator & LF-clean submission.zip packager
├── training/
│   └── lora_training_colab.ipynb      # Earlier QLoRA experiment (documented for reference)
└── project_setup.md                   # Competition setup notes
```

## Validate & Package Submission

```bash
python build_submission.py
```

This validates YAML schemas, `!include` targets, single-model constraints, ADK `{variable}` placeholders, allowed extensions, LF-only line endings, and outputs a clean `submission.zip`.
