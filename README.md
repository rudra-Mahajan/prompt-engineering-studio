# 🎯 Prompt Engineering Studio

Framework for designing **deterministic LLM prompts**, enforcing **OWASP LLM01 prompt-injection boundaries**, and running **A/B schema compliance evaluations**.

## Capabilities
- **Prompt Patterns:** Chain-of-Thought (`cot`), ReAct (`react`), Few-Shot, and strict JSON output contracts
- **Security Guardrails:** Detects instruction overrides, system-prompt exfiltration, delimiter hijacking, and jailbreaks
- **Variant Scoring:** Automated JSON validity and required-key schema coverage benchmarking

## Run Tests
```bash
pip install -r requirements.txt
pytest -v
```
