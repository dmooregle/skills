# Ralph design contract

The architect owns this process. Designer and security architect are separate persona runs that report to the architect.

## Layout

- Skill: this skill directory (the directory that contains `SKILL.md`). After `npx skills add`, that is the installed skill directory.
- Lead: `agents/architect.md`
- UI specialist: `agents/designer.md`
- Security specialist: `agents/security-architect.md`
- Spec template: `spec-template.md`
- Scripts: `scripts/ralph-design-facts`, `scripts/ralph-design-write`, `scripts/ralph-design-check`, `scripts/ralph-design-security`, `scripts/ralph-design-budget` in this skill directory
- Budget state: `<workspace>/.agents/ralph-design/budget.json`
- Default spec: `<workspace>/specs/<slug>.md`
- Optional supporting docs: `<workspace>/specs/<slug>/`

This skill does not write `.agents/ralph/`. It does not call `ralph`. If this file and the scripts disagree, the scripts win for mechanical checks. The scripts do not decide the design.

## Scripts

Run these from the workspace root, using the scripts in this skill directory. Pass `--project` when the workspace is not the current directory.

`ralph-design-budget start` reads plan usage and records `usedPercent` when the design starts. `--run-limit <percent>` sets an optional per-execution cap. The cap is off unless the user sets it.

`ralph-design-budget check --moment grill|specialist|write` reads plan usage again. Run it before the grill, before each specialist run, and before writing the spec.

`ralph-design-budget approve --confirmed` records explicit user approval to continue at or above 90%. Without `--confirmed` it refuses. Tool approval is not budget approval.

`ralph-design-facts` prints JSON: `test_command`, `language`, `ui_exists`, `auth_libraries`, `e2e_harness`. Run it before the grill. Do not ask the user for a fact this script can find. After it returns, do not re-derive language, test command, UI presence, auth libraries, or e2e harness.

`ralph-design-write --confirmed --from <draft.md>` writes the draft unchanged. Without `--confirmed` it refuses. With no `--path`, it slugs the `#` title the same way ralph-loop does: lowercase, non-alphanumerics to hyphens, 40 characters max, and writes `specs/<slug>.md`. With `--path`, it writes that path. The script does not invent the design.

`ralph-design-check <spec.md>` fails unless the first line is a single `#` title, the template headings are present, `User-visible flow` is `yes` or `no`, and each implementation slice has observable behavior, seams, and strategy `tdd` or `test-after`.

`ralph-design-security <spec.md>` fails a security slice whose title, seams, or observable behavior contain none of: authentication, authorization, session, user input, upload, payment, outbound, login, password, csrf, xss, credential. It flags a security phrase the loop does not match.

## Budget

Use the same source ralph-loop uses when it is available: `agent usage --json`, reading `usedPercent`. Override the binary with `RALPH_DESIGN_AGENT` or `RALPH_AGENT`.

Default stop is 90%. At or above 90%, refuse to continue until the user explicitly approves more spend. Record that approval in `budget.json`. Do not treat a host tool-approval prompt as that approval.

If the user sets a per-execution limit, stop once this run has consumed that many percentage points of `usedPercent` since start.

If usage cannot be read, say so and stop rather than guessing. Do not invent a monthly token quota the host does not expose.

A check runs before a step. A step already running can finish past the line.

## Grill

Do not write the spec during the grill. Do not act on the design until the user confirms shared understanding.

1. Run `ralph-design-budget start`, then `ralph-design-budget check --moment grill`, then `ralph-design-facts`. Read existing specs, glossary, ADRs, and tests for facts the script does not return. Do not re-derive language, test command, UI presence, auth libraries, or e2e harness. Do not ask the user for a fact the script or the workspace can find. Decisions stay with the user.
2. Map a design tree. Roots are the product outcome and the done condition. Branches are requirements, architecture, UI when a UI is needed, security when code or architecture needs it, constraints, out of scope, acceptance criteria, test seams, and implementation slices.
3. Ask the current frontier only: decisions whose parents are already decided. Number the questions in the round. For each question, give a recommended answer and the reason. Then wait.
4. After the user answers, update the tree, look up any new facts, and ask the next frontier. Repeat until the frontier is empty.
5. Restate the shared understanding: outcome, done condition, user-visible flow or not, requirements, architecture, UI, security, constraints, out of scope, seams, and slices. Ask the user to confirm. If they correct anything, reopen that branch and grill again.
6. After confirmation, run `ralph-design-budget check --moment write`. Write the draft to a file. Do not also paste the full spec into the conversation. Run `ralph-design-write --confirmed --from <draft.md>`. Then run `ralph-design-check` and `ralph-design-security`. If a check fails, fix the spec file and write again. Do not change a decided requirement to satisfy a check.

Challenge fuzzy terms. Use one name for each domain concept. Prefer the project's existing vocabulary. Record a decision in the spec when it is settled.

## Specialists

Start the designer as a separate persona run when the product has a UI, `ui_exists` is true, or the done condition is a user-visible flow. Start the security architect as a separate persona run when facts show auth libraries, the work touches a security surface, or the user asks for strong security practice.

Before each specialist run, run `ralph-design-budget check --moment specialist`.

Give the specialist only that persona file, the facts JSON, and the current design context. Do not send the specialist through this reference. Require a structured report:

- Designer: `views`, `flows`, `states`, `observable_done`, `questions`, `recommendations`
- Security architect: `surfaces`, `risks`, `controls`, `questions`, `recommendations`

Each `questions` item has `question`, `recommended`, and `reason`. The architect puts those questions on the frontier and asks the user.

A specialist does not interview the user, write the spec, or choose for the user. A specialist does not re-derive language, test command, UI presence, auth libraries, or e2e harness. No prototypes. Security design names risks and OWASP-informed controls. No exploit steps.

## Spec the draft Architect can use

`--gen-prompt` pastes the spec as raw text. The only mechanical parse is the first `#` heading, which becomes the branch slug. Later personas see `PROMPT.md`, not `spec.md`. Put every decided fact the draft Architect needs in the spec itself.

The spec must start with a single `#` title and then use the template headings. Write:

- Product outcome
- Done condition, including whether done is a user-visible flow
- Decided requirements
- Architecture: modules, interfaces, and seams. No file-path dump and no product code
- Constraints that must stay true
- Out of scope
- Acceptance criteria with observable behavior
- Test seams. Prefer an existing seam. Prefer the highest seam that still proves the behavior
- Ordered implementation slices. Each slice names observable behavior, seams, and `tdd` when that behavior is concrete and the suite is cheap, otherwise `test-after`. Name `integration` or `e2e` only when unit is not enough
- UI decisions when there is a UI
- Security surfaces and OWASP-informed controls when there is security work

Leave no product decision that the later Architect would have to block on. Unresolved choices stay out of the spec; they stay in the grill until the user decides.

## Security phrases

When a slice touches a security surface, put the matching phrase in that slice's title, seams, or observable behavior. The loop matches these phrases:

authentication, authorization, session, user input, upload, payment, outbound, login, password, csrf, xss, credential

Use the same phrases in the Security section. Controls are design requirements, for example authenticate before a privileged action, authorize every object access, bind a session to a logged-in identity, validate user input at the boundary, restrict upload type and size, keep payment card data out of application storage, allow only intended outbound destinations, hash passwords, send a csrf token on cookie-authenticated state changes, encode output to prevent xss, and keep credentials out of source and logs.

## Handoff

Tell the user the spec path. They can pass that path to ralph-loop with `ralph --gen-prompt <spec.md>`. This skill does not run that command.
