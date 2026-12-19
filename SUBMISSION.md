# [Hackathon #5] CortexPay Agent — a read-only Stellar payment reviewer

[Source and setup](https://github.com/Seggy90/cortexpay-agent) · [Demo video](https://cortexpay-agent.seggybuddyawan99.chatgpt.site/Demo.mp4) · [Explore recorded runs](https://cortexpay-agent.seggybuddyawan99.chatgpt.site/)

A payment operator needs to know why a request should stop and what to check next. CortexPay uses OpenMinion 0.1.27 to run a local Qwen model with a read-only payment tool. A deterministic cap and demo allowlist control the decision. The model suggests a next step. A human can acknowledge a review without sending funds.

Try Nova at 150 XLM against a 100 XLM cap. Inspect the tool timing and account evidence in the exported JSON. Reduce the amount to 50 XLM and rerun to isolate the recipient check. The public page replays captured cases. Local inference runs with the Python SDK and llama.cpp.

[Building Blocks Tested](https://github.com/Seggy90/cortexpay-agent/blob/main/docs/BUILDING_BLOCKS_TESTED.md) · [What We Learned](https://github.com/Seggy90/cortexpay-agent/blob/main/docs/WHAT_WE_LEARNED.md) · [Run evidence](https://github.com/Seggy90/cortexpay-agent/blob/main/examples.json)

AI-assisted development. Testnet data only. No paid API, Portal or Gemma4 required.

In the three recorded cases all tool-conditioned drafts matched the expected next action. The filmed BLOCK case completed normally. The SDK marked the final REVIEW and ALLOW responses unverified. We expose both stages and report these limitations.
