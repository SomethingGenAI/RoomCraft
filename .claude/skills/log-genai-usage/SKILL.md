---
name: log-genai-usage
description: Append an honest evidence-linked entry to RoomCraft's GenAI usage log after substantial AI-assisted code, prompts, skills or documentation. Distinguishes agent validation from human review so course acknowledgements can be written accurately.
---

# Log GenAI usage

Append to [docs/ai-usage.md](../../../docs/ai-usage.md); create the log if absent. One concise entry
per substantial task is enough. Do not duplicate a task entry for every small correction.

Record date, operator (only if known), assistant/model (only if known), purpose and artifact paths,
agent checks actually performed, and human review/edits actually reported. If the model or operator
is unknown, say so; do not infer the operator from a configured Git identity. “Human review pending”
is an honest state. Agent proofreading and automated checks are not human review.

Do not rewrite earlier entries or claim someone's review without evidence. Append a correction
when new information changes an earlier entry. Do not copy secrets, personal room information,
identifiable participant data or raw private transcripts into this log.

The log supports each document's own GenAI acknowledgement; it does not replace that section.
Use only the entries relevant to the document and describe what the assistance actually did.
