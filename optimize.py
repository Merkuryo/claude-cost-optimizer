#!/usr/bin/env python3
"""Claude API prompt optimization tool — estimate token counts and reduce costs."""

import re
import sys
from pathlib import Path

import click

try:
    import tiktoken
    _ENC = tiktoken.get_encoding("cl100k_base")
    HAS_TIKTOKEN = True
except Exception:
    _ENC = None
    HAS_TIKTOKEN = False

# Claude pricing per 1M tokens (USD, as of 2024-Q4)
MODEL_PRICING: dict[str, dict[str, float]] = {
    "claude-3-haiku":    {"input": 0.25,  "output": 1.25},
    "claude-3-5-haiku":  {"input": 0.80,  "output": 4.00},
    "claude-3-sonnet":   {"input": 3.00,  "output": 15.00},
    "claude-3-5-sonnet": {"input": 3.00,  "output": 15.00},
    "claude-3-opus":     {"input": 15.00, "output": 75.00},
}

TEMPLATES_DIR = Path(__file__).parent / "templates"


def count_tokens(text: str) -> int:
    """Return estimated token count for *text*."""
    if HAS_TIKTOKEN and _ENC is not None:
        return len(_ENC.encode(text))
    return max(1, len(text) // 4)


def compress_prompt(text: str) -> str:
    """Apply heuristics to reduce prompt token count without changing intent."""
    # Collapse excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Collapse multiple spaces/tabs (preserve newlines)
    text = re.sub(r"[ \t]{2,}", " ", text)
    # Strip trailing whitespace per line
    text = "\n".join(line.rstrip() for line in text.splitlines())

    # Remove verbose filler phrases
    substitutions = [
        (r"(?i)\bplease (?:make sure to |ensure that you |be sure to )", ""),
        (r"(?i)\bI would like you to ", ""),
        (r"(?i)\bcould you please ", ""),
        (r"(?i)\bI want you to ", ""),
        (r"(?i)\bin order to\b", "to"),
        (r"(?i)\bdue to the fact that\b", "because"),
        (r"(?i)\bat this point in time\b", "now"),
        (r"(?i)\bin the event that\b", "if"),
        (r"(?i)\bit is (?:important|worth noting) that ", ""),
        (r"(?i)\bplease note that ", ""),
        (r"(?i)\bas you (?:may|might) know,? ", ""),
        (r"(?i)\bwhat I need you to do is ", ""),
        (r"(?i)\bI need you to ", ""),
    ]
    for pattern, replacement in substitutions:
        text = re.sub(pattern, replacement, text)

    # Deduplicate adjacent identical non-empty lines
    lines = text.splitlines()
    deduped: list[str] = []
    prev_stripped = ""
    for line in lines:
        stripped = line.strip()
        if stripped and stripped == prev_stripped:
            continue
        deduped.append(line)
        if stripped:
            prev_stripped = stripped

    return "\n".join(deduped).strip()


def analyze_prompt(user_text: str, system_text: str = "") -> dict:
    """Return token breakdown and per-model cost estimates."""
    system_tokens = count_tokens(system_text) if system_text else 0
    user_tokens = count_tokens(user_text)
    total_tokens = system_tokens + user_tokens

    costs = {
        model: {
            "input_cost": round((total_tokens / 1_000_000) * pricing["input"], 8),
            "per_1k_requests": round(
                (total_tokens / 1_000_000) * pricing["input"] * 1000, 4
            ),
        }
        for model, pricing in MODEL_PRICING.items()
    }
    return {
        "system_tokens": system_tokens,
        "user_tokens": user_tokens,
        "total_tokens": total_tokens,
        "estimator": "tiktoken cl100k_base" if HAS_TIKTOKEN else "heuristic (chars÷4)",
        "costs": costs,
    }


def load_template(name: str) -> str:
    path = TEMPLATES_DIR / f"{name}.md"
    if not path.exists():
        raise click.BadParameter(
            f"Template file not found: {path}", param_hint="--template"
        )
    return path.read_text(encoding="utf-8")


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.argument("prompt_file", type=click.Path(path_type=Path), required=False)
@click.option(
    "--compress", is_flag=True,
    help="Rewrite prompt using compression heuristics to reduce token count.",
)
@click.option(
    "--analyze", is_flag=True,
    help="Show token breakdown and cost estimates for all Claude models.",
)
@click.option(
    "--template",
    type=click.Choice(
        ["system-devops", "system-coder", "system-analyst", "chain-of-thought"]
    ),
    default=None,
    help="Prepend a built-in system prompt template before analysis.",
)
@click.option(
    "--system",
    type=click.Path(exists=True, path_type=Path),
    default=None,
    help="Path to an additional system prompt file.",
)
@click.option(
    "--output", "-o",
    type=click.Path(path_type=Path),
    default=None,
    help="Write compressed output to FILE instead of stdout.",
)
def main(
    prompt_file: Path | None,
    compress: bool,
    analyze: bool,
    template: str | None,
    system: Path | None,
    output: Path | None,
) -> None:
    """Estimate token count and optimize Claude API prompts.

    \b
    Reads PROMPT_FILE or stdin when no file argument is given.

    \b
    Examples:
      optimize.py prompt.txt
      optimize.py prompt.txt --analyze
      optimize.py prompt.txt --compress -o compressed.txt
      optimize.py prompt.txt --template system-devops --analyze
      echo "Explain Kubernetes" | optimize.py --analyze
    """
    # Read input text
    if prompt_file:
        p = Path(prompt_file)
        if not p.exists():
            raise click.BadParameter(f"File not found: {p}", param_hint="PROMPT_FILE")
        text = p.read_text(encoding="utf-8")
    elif not sys.stdin.isatty():
        text = sys.stdin.read()
    else:
        raise click.UsageError("Provide PROMPT_FILE or pipe input via stdin.")

    # Build system context from template and/or --system file
    system_parts: list[str] = []
    if template:
        tmpl_text = load_template(template)
        system_parts.append(tmpl_text)
        click.echo(
            f"[template] {template}.md — {count_tokens(tmpl_text)} tokens",
            err=True,
        )
    if system:
        system_parts.append(system.read_text(encoding="utf-8"))
    system_text = "\n\n".join(system_parts)

    original_tokens = count_tokens(text)

    if compress:
        compressed = compress_prompt(text)
        comp_tokens = count_tokens(compressed)
        saved = original_tokens - comp_tokens
        pct = (saved / original_tokens * 100) if original_tokens else 0.0

        click.echo(f"Original  : {original_tokens:>8,} tokens")
        click.echo(f"Compressed: {comp_tokens:>8,} tokens")
        click.echo(
            f"Saved     : {saved:>8,} tokens  ({pct:.1f}%)"
            f"  [{'tiktoken' if HAS_TIKTOKEN else 'heuristic'}]"
        )

        if output:
            output.write_text(compressed, encoding="utf-8")
            click.echo(f"\nWritten → {output}")
        else:
            click.echo("\n" + "─" * 60)
            click.echo(compressed)

        # Use compressed text for any subsequent --analyze
        text = compressed

    elif not analyze:
        estimator = "tiktoken cl100k_base" if HAS_TIKTOKEN else "heuristic (chars÷4)"
        click.echo(f"Token count: {original_tokens:,}  [{estimator}]")

    if analyze:
        result = analyze_prompt(text, system_text)
        w = 54
        click.echo(f"\n{'Token Analysis':═^{w}}")
        click.echo(f"  Estimator  : {result['estimator']}")
        if system_text:
            click.echo(f"  System     : {result['system_tokens']:>10,} tokens")
        click.echo(f"  User       : {result['user_tokens']:>10,} tokens")
        click.echo(f"  Total      : {result['total_tokens']:>10,} tokens")
        click.echo(f"\n{'Cost Estimates (input tokens only)':═^{w}}")
        click.echo(f"  {'Model':<22} {'Single req':>12}  {'Per 1K reqs':>12}")
        click.echo(f"  {'─'*22} {'─'*12}  {'─'*12}")
        for model, costs in result["costs"].items():
            click.echo(
                f"  {model:<22} ${costs['input_cost']:>11.6f}"
                f"  ${costs['per_1k_requests']:>11.4f}"
            )


if __name__ == "__main__":
    main()
