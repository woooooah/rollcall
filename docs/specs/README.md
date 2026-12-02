# Specifikacije funkcionalnosti

Vsaka nova funkcionalnost, razvita z agentom, ima svojo mapo `NNN-<ime>/` s tremi dokumenti:

| Dokument   | Vsebina                                             | Kdo ga pripravi                          |
| ---------- | --------------------------------------------------- | ---------------------------------------- |
| `spec.md`  | uporabniška zgodba, sprejemni kriteriji, obseg      | razvijalec (agent pomaga)                |
| `plan.md`  | tehnični načrt: model, API, frontend, testi         | agent, razvijalec pregleda in popravi    |
| `tasks.md` | naloge s potrditvenimi polji in dnevnik dela z agentom | agent, razvijalec pregleda            |

Postopek in predloge so v skillu [`.claude/skills/feature-spec`](../../.claude/skills/feature-spec/SKILL.md).
