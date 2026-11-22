# Using and maintaining the agent setup

`AGENTS.md` holds durable project rules; `CLAUDE.md` imports it. Custom workflows live in
`.claude/skills/`. Read one matching skill and its relevant references, not the whole library.

## Portability

Any coding agent with filesystem access may open these SKILL.md files and follow their workflows.
The four custom skills use portable name/description frontmatter and ordinary-language inputs;
they do not depend on Claude's `$ARGUMENTS`, Explore agent, fork mode or slash commands.

Claude Code discovers `.claude/skills`. Codex's documented repository discovery location is
`.agents/skills`; this setup uses explicit paths from AGENTS for cross-agent access, so it does not
promise that the shared skills appear in every client's native selector. Codex supports symlinked
skill folders if the team later chooses native discovery. Avoid copying and maintaining two versions.
Other clients may need AGENTS attached to their project context. Host tools, sandboxes and
permissions still apply; a readable skill does not supply missing tools or dependencies.

## Active library

| Skill | Why retained / operating limits |
| --- | --- |
| [check-llm-solver-split](../.claude/skills/check-llm-solver-split/SKILL.md) | Trace proposal → solve → verify → release; handle stale results, failures, tool authority and isolated baseline experiments. Review output is evidence, not approval to merge. |
| [add-catalog-product](../.claude/skills/add-catalog-product/SKILL.md) | Required metadata, provenance, assumptions, variant identity and exclusion from solver input. Can prepare research candidates before a schema exists. |
| [draft-course-doc](../.claude/skills/draft-course-doc/SKILL.md) | Rubric and evidence coverage for reports, UAT plans, presentations and pitch. Does not fabricate results or claim page compliance without rendering. |
| [log-genai-usage](../.claude/skills/log-genai-usage/SKILL.md) | Real log path, known identity/model only, honest human-review status. |
| [docx](../.claude/skills/docx/SKILL.md), [pdf](../.claude/skills/pdf/SKILL.md), [pptx](../.claude/skills/pptx/SKILL.md) | Artifact creation/inspection. Check local dependencies first; “preinstalled” in an upstream skill describes its original environment. Follow the task's requested format. |
| [frontend-design](../.claude/skills/frontend-design/SKILL.md) | Visual design help when building UI. RoomCraft UX, accessible measurement entry and accurate plan states take precedence over stylistic novelty. |
| [webapp-testing](../.claude/skills/webapp-testing/SKILL.md) | Playwright helper for a real running app. Use the repo's chosen test stack once established; browser automation is not UAT with real people. Wait for observable readiness for streaming/long-lived connections where network-idle is inappropriate. |
| [skill-creator](../.claude/skills/skill-creator/SKILL.md) | Fallback when the host lacks a skill-authoring workflow. Do not load competing versions at once or require an expensive evaluation campaign for a minor edit. |

The Anthropic packages are pinned to `e4bb5d960d87126ff3b3a8af1a104b7db67560ba`; their supplied
files were compared byte-for-byte with that commit during this review. Keep their licence files
and VENDORED.md provenance. Load helper source only when relevant; the bundled office XML schemas
are dependencies, not extra project instructions.
`.gitattributes` marks these packages as vendored for GitHub reviews and exempts their unchanged
upstream formatting from Git whitespace checks; project-owned files retain the normal checks.

[doc-coauthoring](../.claude/optional-skills/doc-coauthoring/SKILL.md) is preserved outside automatic
discovery for an explicitly requested workshop. Its many question/approval stages add friction to
routine autonomous work and duplicate the course-document workflow. No upstream file was edited.

## Permissions and private information

`.claude/settings.json` keeps targeted file denies and no broad shell allowlist, bypass mode,
automatic external writes or execution hooks. `.env.example` is explicitly carved out of the env
deny list under current Claude permission syntax; it must contain placeholders only. Check
`/permissions` in the installed client, especially on older versions. A local/managed deny can
still prevent access. JSON/schema validation alone does not test enforcement in a running client.

These rules protect recognized file-tool operations and some analyzable shell reads. Arbitrary
scripts, MCP servers and other agents need their own permissions; this is not a secrets sandbox.
Never work around a denied file via another tool. Keep actual secrets outside agent-accessible
files where practical. `.gitignore` reduces accidental commits but does not control access.

Keep personal permissions, OAuth credentials and credentialed MCP config local. Read Linear/Notion
using the host's authenticated connectors; do not make a global MCP or model change for this repo.
Use [project-context.md](project-context.md) for the right projects. A read-only audit does not
authorize posting comments, closing tasks or messaging teammates.

The held-out set has no path yet. Do not invent a deny glob and claim it is protected. When it is
frozen, record its manifest and access policy; separate storage/evaluation credentials are stronger
isolation than agent instructions. Preserve an authorized final-evaluation route.

## Adding a skill

Start from an observed repeated mistake or useful workflow. Prefer a small instruction/reference
over a new skill for a one-off task. Add custom skills when real commands, fixtures and recurring
work justify them; do not maintain a roadmap of hypothetical skills.
For third-party additions: inspect the workflow and scripts, resolve dependencies, pin a revision,
preserve the actual licence and test realistic requests. A marketplace listing is not validation.

For custom changes, validate frontmatter/relative links and exercise representative positive,
negative and missing-evidence cases. Distinguish author self-review from independent agent trials.
Record failures and fixes; do not claim behavioral improvement from a schema validator alone.

### Optional external candidates

Researched on 2026-11-22; neither is installed or required:

- [Vercel web-design-guidelines](https://github.com/vercel-labs/agent-skills/tree/5a37a6329fbad3666c3207392a6a7c0110e92efb/skills/web-design-guidelines):
  consider for keyboard, focus, forms and UX review once the editor works. The entrypoint and
  bundled guideline reference were reviewed. The README states MIT; resolve licence-file
  provenance before vendoring. Distinguish stylistic advice from usability defects.
- [Trail of Bits property-based-testing](https://github.com/trailofbits/skills/tree/149d7b21f4067765b82e67029730b42d228ef4b4/plugins/property-based-testing):
  consider for geometry/numeric invariants once the solver and test framework exist. Only the
  entrypoint was reviewed; inspect supporting files and try a concrete property before adoption.
  The repository declares CC-BY-SA-4.0; preserve its licence and attribution requirements.

Sources checked 2026-11-22:

- [Agent Skills format](https://agentskills.io/specification)
- [Codex skill discovery](https://developers.openai.com/codex/skills)
- [Claude settings](https://code.claude.com/docs/en/settings) and
  [permission patterns and limits](https://code.claude.com/docs/en/permissions)
- [Anthropic pinned packages](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills)
