# Evaluation freeze workflow

Implemented tooling; **the actual held-out set is not prepared or frozen**. Tests use authored
temporary files only. This workflow makes no model calls and does not run evaluation.

Before the midterm freeze, the data owner curates the remaining measured rooms and labelled
language cases in an ignored/private directory. Do not include names, addresses or participant
identifiers. Preserve source attribution and anonymous measurement/label provenance. The
existing development runner still rejects allocated held-out sources before opening them.

## Human preparation handoff (proposed, 2 December)

ROO-22 is assigned to Nam and currently targets **8 December** in Linear; this is a tracker
target, not a confirmed official midterm date. Confirm collectors, reviewers and dates before
promising a completed freeze. No held-out content was opened for this planning update.

| Required work | Coordination / acceptance | Timing |
| --- | --- | --- |
| At least 10 real measured rooms, anonymous provenance and three budgets each | Nam coordinates A; individual collectors and access remain unconfirmed | Before the agreed freeze; confirm against the 8 December tracker target |
| 40 held-out wishes and 40 edits with expected results | Proposed B coordination: Zishan/Ishani; team/pilot authors and two label reviewers still need confirmation | Author and review before sealing; keep separate from tuning data |
| Review AI-authored development labels and align scoring projections with B's real contracts | Nam with Ishani/Zishan; two human reviewers, no AI approval substituted | Before using these labels as an approved tuning reference |
| Curate the 20 allocated held-out synthetic rooms and seal the complete inventory | Nam coordinates the authorized preparation; record source groups, manifest digest and actual freeze date | After measurements/labels are ready, at the team-agreed midterm freeze |

Agents can validate supplied formats and prepare tooling. They cannot supply real measurements,
human ratings or evidence of participant consent. ROO-38's five-room physical checks and the
UAT with at least five target users remain separate from preparing this inventory.

## Index and input contract

`FreezeIndex` in `freeze.py` defines the offline inventory. It embeds the existing `SourceSplit`,
a `scope` of `proposal` or `partial`, and cases with these fields:

| Field | Meaning |
| --- | --- |
| `id` | Unique case identifier. |
| `partition` | `dev` or `held_out`. |
| `kind` | `room`, `wish` or `edit`. |
| `source_group` | Original room or original language example, shared by all derivatives. |
| `origin` | `dataset_derived_synthetic`, `tape_measured` or `authored_language`. |
| `input_path` | Relative JSON path under the private data root. |
| `expected_path` | Relative JSON path with expected outcomes and grading criteria. |
| `provenance_path` | Relative JSON path with anonymous measurement/source/label evidence. |
| `budgets_cents` | For rooms, exactly three integer amounts: <30000, 30000â€“70000, >70000. Empty for language cases. |

Room inputs have the shape `{"room": {...}}`; the room is validated by the shared Room schema.
Language inputs have `text` and optional `context`; edits require nonempty initial context.
Expected results and provenance must be nonempty JSON objects. Their semantic correctness,
the truth of a measurement claim, and B's eventual label/context contract need human review;
these are not certified by a checksum or a file-format check.

Groups cannot cross partitions, kinds or origins. Dataset groups must match the pinned source
allocation. Exactly identical input objects are rejected across partitions even if JSON
formatting differs. The curator must also check semantic duplicates and correctly group
paraphrases/augmentations; the tool cannot discover undeclared common ancestry.

A `proposal` inventory requires distinct groups for at least 20 development synthetic rooms,
20 held-out synthetic rooms, 10 held-out measured rooms, 20 development wishes and 20 edits,
and 40 held-out wishes and 40 edits. Multiple variants of one original cannot inflate these
counts. A `partial` inventory explicitly carries that limitation and is useful for fixture
testing; it does not complete the proposal's test-set commitment.

## Seal once, then preserve the digest

Only run the following when the actual inputs and labels are ready for freezing:

```bash
uv run python -m evaluation.freeze seal --root docs/private/held-out --index docs/private/held-out/index.json
```

The fixed `freeze-manifest.json` inside that root records the full validated index, UTC freeze
time, byte lengths and raw/canonical SHA-256 hashes for all declared inputs, expectations and
provenance. The command refuses an existing seal before opening case files and publishes without
overwriting another manifest. Paths cannot escape the root; symlinks, nonregular/oversized
files, duplicate JSON keys and nonfinite values fail. No files are silently repaired.

Record the **printed manifest digest independently**, in the team's freeze record when
publication is authorized. Preserve the manifest and the exact original data bytes. This is
integrity checking, not encrypted storage or operating-system access control. Do not change,
remove or rename a seal to reopen data for tuning. Development can continue separately.

## Final evaluation access

After freeze, do not read the held-out inputs or even run their checksum verification until
the team explicitly requests final evaluation. Then use the independently recorded digest
and a reference to that actual request:

```bash
uv run python -m evaluation.freeze verify --root docs/private/held-out --manifest docs/private/held-out/freeze-manifest.json --expected-sha256 'sha256:<recorded digest>' --final-evaluation-request '<reference to the actual team request>'
```

The request guard runs before file access. It is a procedural convention, not authentication:
any nonempty string passes this guard. The string records the caller's assertion; typing one
does not itself grant permission. A changed manifest or held-out artifact fails. The
current development files are not reopened: their freeze-time hashes remain in the manifest.
Verification prints no case contents and does not run a benchmark or produce a KPI result.

The [final engine runner](final.md) now binds the exact verified input bytes, manifest digest,
request reference and actual code/configuration into its run evidence. Its capture helper
consumes the same bytes it checked, without reopening changed files. Tests use only authored
temporary fixtures; the actual held-out inventory and final run remain pending. The full
production-agent/language/same-model comparison remains separate work. Human collection has
a [draft protocol](human-evaluation.md) and [observation scorer](human-scores.md); actual
participants, measurements and ratings are not supplied by either tool.


## Synthetic preparation update (3 December)

Thirty synthetic rooms and 90 engine requests were prepared privately, without scoring,
human review or sealing. See [preparation](prefreeze.md) and [human intake](test-data-intake.md).
The full held-out inventory remains incomplete; the current freeze protections above apply.
