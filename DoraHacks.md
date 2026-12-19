# CortexPay Agent

**Brief description**

A read-only OpenMinion agent checks Stellar Testnet payment proposals, recommends a next step and flags model advice that conflicts with spending rules.

**Tags**

OpenMinion, Cortensor, Python, AI Agents, Stellar, Developer Tools

## Describe your Build

### Can a payment reviewer trust a small model?

A valid response can still recommend the wrong action. In our first constrained run, the model suggested recording a check for a proposal above the spending limit. CortexPay caught that disagreement. The policy kept the proposal blocked.

### How it works

An operator selects a demo recipient and enters an amount and a per-payment limit. CortexPay reads a fixed snapshot or queries Stellar Horizon. OpenMinion 0.1.27 runs a local Qwen model and exposes the result of a read-only check_payment tool. The model selects a follow-up action. A validator compares it with the deterministic verdict. Nothing is signed or transferred.

### Try the example

Nova requests 150 XLM against a 100 XLM limit. The policy blocks the proposal and the recorded model suggests reducing the amount. Try 50 XLM to isolate a different issue. Nova still needs manual review because it is outside the allowlist. Atlas is the listed comparison account.

### What we tested

We tested agent sessions, read-only tool registration, forced calls, a local provider adapter and result diagnostics. We recorded callback times and retained raw responses. One synthetic example per action helped our small model select a better next step. The repository includes the earlier mismatch, setup instructions, automated tests and feedback for SDK maintainers.

### Links

- [Public source](https://github.com/Seggy90/cortexpay-agent)
- [Video walkthrough](https://cortexpay-agent.seggybuddyawan99.chatgpt.site/Demo.mp4)
- [Recorded cases](https://cortexpay-agent.seggybuddyawan99.chatgpt.site/)
- [Building Blocks Tested](https://github.com/Seggy90/cortexpay-agent/blob/main/docs/BUILDING_BLOCKS_TESTED.md)
- [What We Learned](https://github.com/Seggy90/cortexpay-agent/blob/main/docs/WHAT_WE_LEARNED.md)

The hosted viewer replays recorded evidence. Run the Python app for live inference. We used AI-assisted development, local llama.cpp, Qwen2.5 0.5B Instruct and public testnet account data. We did not use Portal or Gemma4.
