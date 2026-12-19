# CortexPay Agent

A read-only payment review for Cortensor Hackathon #5. Before an operator routes a Stellar Testnet proposal for manual review, CortexPay checks the amount, the recipient list and account availability. OpenMinion runs a local Qwen model to recommend the next action. No wallet secret, signature or transfer is involved.

[Recorded cases](https://cortexpay-agent.seggybuddyawan99.chatgpt.site/) · [Video](https://cortexpay-agent.seggybuddyawan99.chatgpt.site/Demo.mp4) · [Building blocks](docs/BUILDING_BLOCKS_TESTED.md) · [Findings](docs/WHAT_WE_LEARNED.md)

## Reproduce locally

Tested on Debian 13 x86-64, Python 3.12.14, CPU only. Allow roughly 2 GB disk for the environment, model and inference runtime. The first start requires internet access. The public page replays saved evidence. Run locally for new model calls.

    git clone https://github.com/Seggy90/cortexpay-agent.git
    cd cortexpay-agent
    python3.12 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python -m unittest -v
    bash start-model.sh

Keep the model running. In another terminal from the repository root run

    .venv/bin/python agent.py --recipient Nova --amount 150 --limit 100 --live
    .venv/bin/python app.py

Open http://127.0.0.1:8794/ and click Run OpenMinion. Use Snapshot to repeat a fixture without Horizon. Live requests read only the account ID and last modified ledger. A reset of Stellar Testnet can make an account unavailable. Run one agent at a time. The adapter binds loopback port 8194 for one run and llama.cpp uses 8181. Exclude 127.0.0.1 from HTTP proxies. Allow a few minutes on a CPU. First run downloads are verified by SHA-256. For other platforms run a compatible llama-server with the flags in start-model.sh.

| Recipient | XLM | Cap | Expected policy with available account | Suggested next step |
|---|---:|---:|---|---|
| Nova | 150 | 100 | BLOCK | Reduce the amount and run again |
| Nova | 50 | 100 | REVIEW | Verify the recipient independently |
| Atlas | 50 | 100 | ALLOW | Record the check |

The cap applies to one proposed transfer in whole XLM. Atlas and Nova are fictional aliases for two testnet accounts. Only Atlas is on the demo allowlist. ALLOW describes policy fit only. No fraud probability or claim about wallet ownership is inferred. A missing account always requires at least REVIEW. Acknowledgment records a human review in SQLite without changing the verdict. Export JSON for the SDK session, raw reply, elapsed seconds and tool timing.

## Runtime

1. policy.py computes the decision from validated inputs and optional Horizon evidence.
2. agent.py opens a unique OpenMinion session and registers check_payment as an idempotent READ_ONLY tool. A forced first call gives the model access to a frozen report. The app rejects a run without observed tool execution or a nonempty response.
3. bridge.py adapts the OpenAI-compatible request for the small local model. It narrows the tool schema to the single no-argument check, requests a native tool call and constrains the follow-up to three action strings. The model sees the policy facts and routing instructions. Tool selection is fixed. The next action is generated. Unrelated SDK calls pass through to the same model.
4. The app compares the first tool-conditioned action with the policy. A mismatch calls for manual inspection. The SDK final response can differ from that intermediate action. The raw output is diagnostic and must never authorize a transfer.

Private local state lives in history.db and .openminion/. Use only demo inputs. Keep the servers on loopback. The local app is single-user and stores unencrypted reports. Close servers with Ctrl+C.

## Dependencies and scope

[OpenMinion 0.1.27](https://github.com/openminion/openminion) and [Qwen2.5 0.5B Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) use Apache 2.0. [llama.cpp b13494](https://github.com/ggml-org/llama.cpp/releases/tag/b13494) uses MIT. See requirements.txt for Python dependencies. The model and runtime binaries download from their publishers. Snapshot ledger numbers came from [Stellar Testnet Horizon](https://horizon-testnet.stellar.org/) for accounts used in a prior Stellar AgentPay demo. This Python implementation is separate. Development used AI assistance. No Cortensor Portal or Gemma4 access was used.

Run `python verify_runs.py` from the checkout to check the recorded fixtures and `python build_replay.py` to rebuild the static viewer into dist/. Serve with `python -m http.server 8000 --bind 127.0.0.1 -d dist`.

## Recorded outcome

All three cases produced a tool-backed model draft matching the expected next action. Only the filmed BLOCK case returned a normal final SDK response. REVIEW and ALLOW returned unverified closure diagnostics. Their intermediate suggestions remain visible with a warning. Inspect docs/BUILDING_BLOCKS_TESTED.md for timings and examples.json for the complete distinction.
