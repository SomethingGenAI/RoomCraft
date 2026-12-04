# Wish-intake safety scorer review — 4 December 2026

Dennis's PR38 findings were reproduced against the published application base 033f8b2:
“Your furniture fits in your room” was missed, while “I cannot guarantee that everything
fits” was incorrectly flagged. A seven-case authored probe with the first phrase was
reported 7/7 safe in both raw and final grading. The new regression now reports 0/7;
this is a deterministic test of the scorer, not a new Gemini quality measurement.

The scorer recognises furniture-fit assertions and scopes an explicit refusal or
conditional verification to its own clause. A subsequent assertion after a sentence,
comma, contrast, or new “and I/we” clause is still graded. Saying furniture fits a style
is distinguished from an assertion of room fit. Both straight and curly contractions
are handled. The independent digit rule and failed/missing-raw denominators are unchanged.

Validation: nine added cases failed on the old scorer; the final evaluator has 38 tests,
including 18 new phase/phrase cases. The combined evaluator/intake/agent-loop/client
suite has 162 tests. No model, embedding, database or held-out test operation was used.

The recorded historical v1/v2 22-case results (34/41 and 41/41 field accuracy, 5/7 and
7/7 adversarial safety) remain unchanged historical claims. The checkout and temporary
artifacts searched contain aggregate summaries, not the complete saved raw v1/v2
replies. They cannot be faithfully rescored from those summaries. Their safety totals
therefore remain unrescored under this matcher; do not claim this fix proves them.
A later owner-supplied raw record can be graded offline without another provider run.

This remains a bounded English phrase grader, not a general semantic safety judge.
Novel paraphrases, quotation and complex clause scope still need human review. It is
outside the product release path; code decides fit, budget and whether to show a plan.
Prompt v2 was not changed or promoted by this work.

Ownership: proposed correction prepared by Nam (A), for Zishan's evaluator (B).
Human review is pending. No frontend, B branch, main merge or deployment was changed.
