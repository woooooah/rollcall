---
name: feature-spec
description: Spec-driven workflow for a new feature in RollCall. Use when the user asks to start, specify, plan or break down a new feature or user story (US-xx), or mentions spec.md, plan.md or tasks.md in docs/specs/. Produces docs/specs/NNN-<name>/spec.md, plan.md and tasks.md, one step at a time with user review in between.
---

# Feature spec workflow (spec -> plan -> tasks -> implement)

Every new feature goes through four steps. **Stop after each of the first three steps and wait for the user to review.**
Never start writing code before `tasks.md` is approved.

## 0. Prepare

1. Find the user story in `docs/05-uporabniske-zgodbe.md` (US-xx) and check `docs/07-pregled-projekta.md` for what already exists.
2. Pick the next free number: look at `docs/specs/` and use `NNN` = highest + 1, zero padded (`001`, `002`, ...).
3. Folder name: `docs/specs/NNN-<short-kebab-name>/` (e.g. `001-ics-export`).
4. Documents are written in **Slovene** (like the rest of `docs/`); code identifiers stay in English.

## 1. spec.md – WHAT and WHY

Copy `templates/spec.md`. Fill in from the user story:
- user story and role, acceptance criteria (numbered, testable, copied/refined from US-xx),
- scope and explicitly out of scope,
- open questions. If anything is unclear, **ask the user** instead of guessing.

No technical decisions in spec.md (no models, endpoints or components).

## 2. plan.md – HOW

Copy `templates/plan.md`. Read the code you will touch first. The plan must name concrete files:
- data model changes (and whether a migration is needed – that needs user approval, see AGENTS.md),
- API: method, path, permissions, request/response, error codes (use the `add-api-endpoint` skill conventions),
- business rules and where they live (`services.py`),
- frontend: pages/components, route in `App.jsx`, wireframe reference. Open the wireframe image in `docs/wireframes/`
  (Read the `.png`) and describe in plan.md where new UI elements go relative to what it shows. Never change wireframes.
  Do not guess a layout without having looked at the image,
- testing strategy: which tests prove which acceptance criterion,
- risks and alternatives. If a decision is architectural, propose an ADR (`write-adr` skill).

## 3. tasks.md – STEPS

Copy `templates/tasks.md`. Split the plan into small tasks (each roughly one commit, < ~150 changed lines):
- checkbox list `- [ ] T01 ...`, ordered: backend model/service -> API -> tests -> frontend -> UI test -> docs,
- each task lists the files it touches and which acceptance criteria (AC-n) it covers,
- the last tasks are always: run lint + tests (AGENTS.md commands), update docs (`07-pregled-projekta.md`, README if needed).

## 4. Implement

- Work task by task. After each task: run lint/tests for the touched part, then tick the box in `tasks.md` (`- [x]`).
- If the plan turns out wrong, update `plan.md` / `tasks.md` first and tell the user what changed and why.
- At the end, check every acceptance criterion in `spec.md` and write which test or manual check covers it.
- Record every time the user had to correct you in the "Agent log" section at the bottom of `tasks.md`
  (what went wrong, what was added to AGENTS.md or a skill to prevent it). This feeds the PR description.
