# tokencost-cli

Offline token estimator, context-window budgeter, and API cost calculator for LLM & AI agent repositories.

## Features

- **Zero-Dependency Token Estimation**: Works completely offline without downloading external tokenizer files.
- **Multi-Model Pricing Profiles**: Includes `gpt-6.3-astra`, `gpt-6-luna`, `gpt-4o`, `gpt-4o-mini`, and `o3-mini`.
- **Context Budget Guardrails**: Fail CI builds when prompt/context directories exceed a target fraction of a model's context window.
- **PR-Ready Reports**: Export summaries in `text`, `json`, or `markdown`.

## Installation

```bash
pip install -e .
```

## Quick Start

```bash
# List supported models
tokencost models

# Analyze a directory for gpt-6.3-astra
tokencost analyze ./prompts --model gpt-6.3-astra

# Generate a Markdown summary for CI pull request comments
tokencost analyze . --format markdown

# Enforce a context budget (fail if > 40% of context window)
tokencost analyze ./context --max-context-ratio 0.40
```

## Development

```bash
python -m unittest discover -s tests -v
```

## License

MIT
