---
name: write-adr
description: Write an Architecture Decision Record for RollCall in docs/adr/ using the project's Slovene MADR template. Use when the user asks for an ADR, when a plan introduces a new library, service, external API, storage or auth change, or when an existing decision is replaced.
---

# Writing an ADR

ADRs live in `docs/adr/` and follow `docs/adr/adr-template.md` (minimal MADR, **in Slovene**).

## Steps

1. Read the template and the existing ADRs (`0001`–`0005`) to match tone and level of detail.
2. Number: highest existing number + 1, four digits. File name: `NNNN-<kratek-opis-v-kebab-case>.md`
   (Slovene words without diacritics, e.g. `0006-predpomnjenje-praznikov.md`).
3. Front matter:
   - `status: predlagano` (the user changes it to `sprejeto` after review – never set `sprejeto` yourself),
   - `date:` today's date `YYYY-MM-DD`,
   - `decision-makers:` ask the user if unknown.
4. Title: states both the problem and the chosen option.
5. **Kontekst in problem:** 2–3 sentences, concrete to RollCall (roles, data, constraints such as the free Render plan).
6. **Obravnavane možnosti:** at least two real alternatives that were actually considered.
7. **Odločitev:** chosen option + justification tied to a requirement or constraint.
8. **Posledice:** at least one "Dobro, ker ..." and **at least one "Slabo, ker ..."**. An ADR without a downside is not accepted.
9. Remove the HTML comment with instructions from the copy.

## Superseding a decision

- Accepted ADRs are not edited. Create a new ADR that says which one it replaces.
- In the old ADR change only the status line to `nadomeščeno z ADR-NNNN` (ask the user first).

## After writing

- Add a row to the ADR table in `README.md` (number, English one-line decision, status).
- If `docs/04-arhitektura-in-tehnoloski-sklad.md` contradicts the new decision, point it out to the user.
