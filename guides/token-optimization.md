# Token Optimization Guide for Claude API

Reduce costs without sacrificing quality.

---

## 1. Model Selection Tiers

| Use Case | Recommended Model | Why |
|---|---|---|
| Simple Q&A, classification | claude-3-haiku | Fastest, cheapest, sufficient for structured tasks |
| Code review, summarization | claude-3-5-haiku | Better reasoning, still cost-effective |
| Complex reasoning, analysis | claude-3-5-sonnet | Best balance of quality vs cost |
| Research, long-form writing | claude-3-opus | Maximum quality, use sparingly |

**Rule:** Start with haiku. Only upgrade when output quality is insufficient.

---

## 2. Prompt Compression Techniques

### Remove Filler Phrases
```
❌ "Please make sure to carefully explain in order to help me understand"
✅ "Explain"

❌ "I would like you to provide a detailed analysis of"
✅ "Analyze"
```

### Use Structured Formats
```
❌ "First look at the error message, then check the logs, then review the config"
✅ "Check: 1) error message 2) logs 3) config"
```

### Trim System Prompts
- Remove redundant instructions (don't repeat "be concise" 3 times)
- Use bullet points instead of paragraphs
- Remove hedging language ("if you have time, perhaps consider")

### Deduplicate Context
- Don't repeat the same information in system + user messages
- Reference earlier context rather than restating it

---

## 3. Prompt Caching (Claude API)

Claude supports prompt caching for repeated system prompts:

```python
{
  "system": [
    {
      "type": "text",
      "text": "Your long system prompt here...",
      "cache_control": {"type": "ephemeral"}
    }
  ]
}
```

**When to cache:**
- System prompts >1024 tokens used across multiple requests
- Large document context reused across conversation turns
- Tool definitions sent with every request

**Savings:** Cached tokens cost ~10% of normal input price.

---

## 4. Batching Strategies

### Multi-task Batches
Instead of one request per task, combine related tasks:
```
❌ Request 1: "Review function A"
   Request 2: "Review function B"
   Request 3: "Review function C"

✅ Request 1: "Review functions A, B, and C. For each: bugs, security, performance."
```

### Batch API
For non-interactive workloads (nightly runs, bulk processing):
- Use the Batch API for 50% cost reduction
- Accepts up to 10,000 requests per batch
- Results available within 24 hours

---

## 5. Output Length Control

Tokens are charged for both input AND output. Control output size:

```
# Instead of open-ended:
"Explain Kubernetes networking"

# Constrain output:
"Explain Kubernetes networking in 3 bullet points, max 50 words each"
```

### Structured Output
Request JSON to avoid verbose prose:
```
"Return JSON: {summary: string, issues: string[], severity: 'low'|'medium'|'high'}"
```

---

## 6. Context Window Management

For long conversations:
- Summarize earlier turns instead of sending full history
- Use `optimize.py --compress` on accumulated context
- Implement sliding window: keep last N turns + running summary

---

## 7. Cost Estimation Workflow

Before deploying a new prompt to production:

```bash
# Estimate cost at scale
echo "Your prompt here" | python optimize.py --analyze

# Compress and re-estimate
python optimize.py prompt.txt --compress --analyze

# Test with template
python optimize.py prompt.txt --template system-devops --analyze
```

**Target:** Keep routine prompts under 500 tokens input.
**Budget alert:** Set alerts when daily spend exceeds threshold via Anthropic Console.
