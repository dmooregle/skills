# <Product outcome in a few words>

## Product outcome

<Who can do what, and why that matters.>

## Done condition

Done when <observable result>.

User-visible flow: yes | no

## Requirements

1. As a <actor>, I want <capability>, so that <benefit>.
2. ...

## Architecture

- Modules and responsibilities
- Interfaces between modules
- Seams where behavior can be observed
- Data the system stores or exchanges
- Constraints from the existing workspace

## UI decisions

Include this section only when there is a UI. Otherwise write: No UI.

- Views or screens
- Primary flows
- Empty and error states
- Observable result of the done flow

## Security

Include this section only when the design needs security work. Otherwise write: No security surface.

Surfaces: <phrases from this list that apply: authentication, authorization, session, user input, upload, payment, outbound, login, password, csrf, xss, credential>

| Surface | Risk | Required control |
| --- | --- | --- |
| <phrase> | <risk in design language> | <OWASP-informed control as a requirement> |

## Constraints

- <Must stay true during implementation.>

## Out of scope

- <Not in this spec.>

## Acceptance criteria

1. <Observable behavior that proves a requirement.>
2. ...

## Test seams

- <Module, interface, or flow to test, and what it proves.>

## Implementation slices

Ordered. Each slice is small enough to implement and verify on its own.

### Slice 1: <title that includes any security phrase this slice touches>

- Observable behavior: <what a test or a user can see>
- Seams: <seams, including any security phrase>
- Strategy: tdd | test-after
- Levels: unit | integration | e2e
- Depends on: none | Slice N

### Slice 2: <title>

- Observable behavior:
- Seams:
- Strategy:
- Levels:
- Depends on:
