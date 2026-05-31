# claude-cost-optimizer

![Python](https://img.shields.io/badge/python-3.11%2B-blue?logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)
![CI](https://img.shields.io/github/actions/workflow/status/yourusername/claude-cost-optimizer/ci.yml?label=CI)

A collection of Claude API prompt optimization tools to minimize token usage and reduce costs — without requiring an API key.

## Features

- **Token estimation** using `tiktoken` (cl100k_base) or character heuristics as fallback
- **Prompt compression** via pattern-based heuristics (removes filler phrases, deduplication, whitespace normalization)
- **Cost analysis** across all current Claude models (Haiku, Sonnet, Opus)
- **Built-in system prompt templates** for DevOps, code review, and data analysis workflows
- **Token breakdown** showing system vs user prompt costs

## Installation

```bash
git clone https://github.com/yourusername/claude-cost-optimizer
cd claude-cost-optimizer
pip install -r requirements.txt
```

## Usage

```bash
# Count tokens in a prompt file
python optimize.py prompt.txt

# Analyze cost across all models
python optimize.py prompt.txt --analyze

# Compress prompt and show savings
python optimize.py prompt.txt --compress

# Compress and write to file
python optimize.py prompt.txt --compress -o compressed.txt

# Prepend a system template and analyze total cost
python optimize.py prompt.txt --template system-devops --analyze

# Use a custom system prompt file
python optimize.py prompt.txt --system my-system.txt --analyze

# Pipe from stdin
echo "Explain Kubernetes networking" | python optimize.py --analyze

# Compress and analyze in one pass
python optimize.py verbose-prompt.txt --compress --analyze
```

### Example Output

```
══════════════════════ Token Analysis ══════════════════════
  Estimator  : tiktoken cl100k_base
  System     :        312 tokens
  User       :         87 tokens
  Total      :        399 tokens

═══════════════ Cost Estimates (input tokens only) ═════════
  Model                  Single req    Per 1K reqs
  ───────────────────── ────────────  ────────────
  claude-3-haiku         $  0.000100  $      0.1000
  claude-3-5-haiku       $  0.000319  $      0.3192
  claude-3-sonnet        $  0.001197  $      1.1970
  claude-3-5-sonnet      $  0.001197  $      1.1970
  claude-3-opus          $  0.005985  $      5.9850
```

## Templates

| Template | Use Case |
|---|---|
| `system-devops` | Kubernetes, Terraform, CI/CD review |
| `system-coder` | Code review, debugging, refactoring |
| `system-analyst` | Data analysis, reporting |
| `chain-of-thought` | Step-by-step reasoning (token-efficient CoT) |

Templates live in `templates/`. Edit them to match your workflows.

## Guides

See [`guides/token-optimization.md`](guides/token-optimization.md) for:
- Model selection tiers
- Prompt compression techniques
- Prompt caching strategies
- Batching patterns for bulk workloads
- Output length control

## Project Structure

```
claude-cost-optimizer/
├── optimize.py              # Main CLI tool
├── requirements.txt
├── templates/
│   ├── system-devops.md     # DevOps system prompt
│   ├── system-coder.md      # Code review system prompt
│   ├── system-analyst.md    # Data analysis system prompt
│   └── chain-of-thought.md  # Token-efficient CoT template
├── guides/
│   └── token-optimization.md
└── .github/workflows/ci.yml
```

## Contributing

1. Fork the repository
2. Create a branch: `git checkout -b feat/my-improvement`
3. Make your changes and add tests if applicable
4. Run linting: `ruff check .`
5. Open a pull request with a clear description

When adding new templates, follow the existing format and add an entry to the README table.

## License

MIT
