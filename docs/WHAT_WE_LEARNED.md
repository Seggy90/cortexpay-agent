# What we learned

Environment used throughout: Python 3.12.14, Debian 13 CPU, OpenMinion 0.1.27, llama.cpp b13494 with Qwen2.5 0.5B Instruct Q4_K_M at temperature zero in the adapter. These are integration observations, not confirmed upstream bugs. Output can vary by backend and state.

## Tool execution needs its own success signal

In the first integration we sent the SDK directly to llama-server on port 8181 with a 96-token ceiling. We asked “Explain the pending payment check. State the decision and reason.” with a decorated no-argument check_payment in tools and forced_tools. We expected a tool-backed reply. The session cp-88b29c57895f emitted run.completed but returned “Please provide the pending payment check” with zero observed callbacks. A later attempt with the full optional task schema asked us to restate task conditions. This can turn a missing check into a misleading success.

To investigate, use a disposable checkout, set the provider port to 8181 and max_tokens to 96 in agents.json, restore that prompt in agent.py, run the Nova example and inspect callback count before the guard. A different outcome is possible. The current integration uses a reduced optional schema and requires callback evidence. An SDK result field listing requested, executed and rejected tool names would let clients distinguish these cases without application counters.

## A draft and the final response can disagree

Earlier free-text testing produced an unverified closure for Atlas (cp-6dbe3137780f) and described a proposed 50 XLM transfer as money already sent for Nova (cp-33f310a4e309). Another trial expanded XLM incorrectly. The model has no transaction authority. We replaced unrestricted advice with constrained action selection and compare it with the policy. The raw SDK reply and per-tool draft remain separate in JSON. The closure indicator is a client heuristic, not a security check.

A minimal local-model profile with optional memory capture, task metadata and freshness classification clearly documented would help builders test one skill at a time. A per-phase timing breakdown would also distinguish CPU generation time from tool latency. Try a fixed test fixture with a cold and a warm model and compare model requests, tool calls and final responses separately.

## Scope

No Portal or Gemma4 measurements. No upstream fix or bonus claim. The model chooses from supplied actions using explicit routing guidance. This tests grounded tool use and validation, not independent fraud detection.

## A valid enum can still be wrong

See [the baseline trace](baseline.json). Qwen chose “Record the check” for a blocked case even with a three-action JSON schema. The validator marked it as mismatched. Running the same model with one synthetic example for each class produced the expected choices in three direct model probes. The final adapter includes those examples. Keep the policy guard even when a model returns schema-valid JSON. A provider tutorial could show both syntactic validation and a separate domain check.
