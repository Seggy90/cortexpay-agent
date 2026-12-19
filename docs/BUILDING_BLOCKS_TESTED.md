# Building blocks tested

| Component | How we checked it | Observed behavior |
|---|---|---|
| Agent and session | Open a fresh session for each CLI or dashboard request | Session and run identifiers distinguish calls. A completed session alone did not prove tool execution. |
| Tool and permissions | Register one no-argument read-only tool using the SDK decorator, request a forced first call and count callbacks | The direct small-model attempt did not reliably call it. The local adapter restricts the tool choice and removes optional task metadata from the no-argument schema. The recorded checks reached the callback. |
| Provider | Route the OpenAI-compatible provider to local llama.cpp via bridge.py | Qwen generated actions. The first constrained experiment still selected the wrong action, documented in baseline.json. We then added one example for each class. |
| Diagnostics | Compare callback offsets, total elapsed seconds, raw SDK text and draft choices | They show different phases of a run. Total elapsed includes the Horizon call, SDK initialization, generation and shutdown. Callback offsets are relative to the start of analyze(), not tool durations. |
| Persistence and human review | Count prior checks in app-owned SQLite and acknowledge a verified REVIEW | Acknowledgment persists without changing policy. Unit tests reject a second acknowledgment and any attempt to override BLOCK. |

The allowlist, account lookup, approval and history belong to the app. No SDK delegation, scheduling, long-term memory, Portal or Gemma4 claims. The app uses a separate model adapter for the fixed synthetic case. It must not be used as a general provider proxy.

## Reproduction

Use the three README inputs. Compare examples.json with your output. Timing, session IDs, live ledger values, model responses and previous check counts vary. The deterministic verdicts should match on the fixed snapshots. Session evidence records small samples and is not a benchmark.

## Recorded CPU runs

| Session | Mode | Verdict | Tool at (s) | End (s) | Qwen draft | Matches | SDK reply |
|---|---|---|---:|---:|---|---|---|
| cp-3de1e59d9cbc | Horizon | BLOCK | 45.564 | 83.36 | Reduce the amount | True | Returned |
| cp-b2c13fe1860c | Snapshot | REVIEW | 34.155 | 73.58 | Verify recipient | True | Unverified |
| cp-c7e252ad19bf | Snapshot | ALLOW | 15.841 | 56.9 | Record the check | True | Unverified |

Returned means the reply did not trigger the app’s unverified marker. It is not an independent verification. An unverified closure is a partial result. Review the underlying facts before acting. During recording the CPU also handled browser capture and other local work.
