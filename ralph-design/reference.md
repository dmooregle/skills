# Ralph design contract

The architect owns this process. Designer and security architect report to the architect.

## Layout

- Skill: `ralph-design/`
- Lead: `agents/architect.md`
- UI specialist: `agents/designer.md`
- Security specialist: `agents/security-architect.md`
- Spec template: `spec-template.md`
- Default spec: `<workspace>/specs/<slug>.md`
- Optional supporting docs: `<workspace>/specs/<slug>/`

Use a path the user named when they named one. Otherwise write `specs/<slug>.md`. The slug is the `#` title, lowercased, non-alphanumerics turned into hyphens, forty characters at most.

This skill does not write `.agents/ralph/`. It does not call `ralph`.

## Grill

Do not write the spec during the grill. Do not act on the design until the user confirms shared understanding.

1. Look up facts. Read the workspace, existing specs, glossary, ADRs, and tests. Do not ask the user for a fact you can look up. A fact-finding pass uses a fresh context when the host can start one. Decisions stay with the user.
2. Map a design tree. Roots are the product outcome and the done condition. Branches are requirements, architecture, UI when a UI is needed, security when code or architecture needs it, constraints, out of scope, acceptance criteria, test seams, and implementation slices.
3. Ask the current frontier only: decisions whose parents are already decided. Number the questions in the round. For each question, give a recommended answer and the reason. Then wait.
4. After the user answers, update the tree, look up any new facts, and ask the next frontier. Repeat until the frontier is empty.
5. Restate the shared understanding: outcome, done condition, user-visible flow or not, requirements, architecture, UI, security, constraints, out of scope, seams, and slices. Ask the user to confirm. If they correct anything, reopen that branch and grill again.
6. Write the spec only after that confirmation.

Challenge fuzzy terms. Use one name for each domain concept. Prefer the project's existing vocabulary. Record a decision in the spec when it is settled.

## Specialists

Bring in the designer when the product has a UI or the done condition is a user-visible flow. The designer names views, flows, states, and the observable UI result. No prototypes.

Bring in the security architect when the work touches authentication, authorization, session, user input, upload, payment, outbound, login, password, csrf, xss, or credential handling, or when the user asks for strong security practice. The security architect names risks and OWASP-informed controls. No exploit steps.

Specialists report to the architect. The architect asks the user.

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
