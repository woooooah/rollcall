# 001 – Izvoz lekcije v .ics: naloge

Načrt: [plan.md](plan.md)

## Naloge

- [x] **T01** – Modul za sestavo .ics: `lesson_to_ics(lesson, uid, now)` (VCALENDAR z enim VEVENT, `UID`, `DTSTAMP`,
  `DTSTART`/`DTEND` v UTC, `SUMMARY` = naslov lekcije, `DESCRIPTION` = opis + `Program: <ime>`, ubežanje znakov,
  prelom vrstic na 75 oktetov, `CRLF`) in `ics_filename(lesson)` (`slugify` + `.ics`, nadomestno `lesson-<id>.ics`)
  · datoteke: `backend/scheduling/ics.py` (nova) · pokriva: AC-2, AC-3, AC-4, AC-7
- [x] **T02** – Testi za `ics.py` (razred `IcsFormatTests`): vsebina dogodka in en sam `VEVENT`, `CRLF`; ubežanje
  posebnih znakov in prelom dolgih vrstic (tudi s šumniki); časi v UTC ob prehodu na zimski (24. 10. / 26. 10. 2026)
  in poletni čas (28. 3. / 30. 3. 2026); ime datoteke iz naslova, s šumniki in nadomestno ime
  · datoteke: `backend/scheduling/tests.py` · pokriva: AC-2, AC-3, AC-4, AC-7
- [x] **T03** – Akcija `GET /api/assignments/<id>/ics/` na `AssignmentViewSet`: `"ics"` v veji
  `[IsLecturer(), CanAccessScheduleObject()]` v `get_permissions()`, akcija vrne `HttpResponse` s
  `text/calendar; charset=utf-8` in `Content-Disposition: attachment; filename="<slug>.ics"`, brez preverjanja stanja
  · datoteke: `backend/scheduling/views.py` · pokriva: AC-1, AC-5, AC-6
- [x] **T04** – API testi (razred `IcsExportApiTests`): predavatelj prenese lastno dodelitev (200, glave);
  zahteva z glavo `Accept: text/calendar, application/json` vrne 200 in `text/calendar` (ne 406); neprijavljen → 401;
  koordinator, administrator in drug predavatelj → 403; neobstoječa dodelitev → 404; izvoz v vseh štirih stanjih
  (`subTest`). **Če test z glavo `Accept` vrne 406: ustavi se, popravi `plan.md` in obvesti uporabnico.**
  · datoteke: `backend/scheduling/tests.py` · pokriva: AC-1, AC-5, AC-6
- [x] **T05** – Frontend pomožni funkciji v klientu: `filenameFromDisposition(header, fallback)` in
  `download(path, fallbackName)` (`fetch` s `credentials: "same-origin"` in
  `Accept: text/calendar, application/json`, ob napaki `ApiError`, ob uspehu prenos prek `Blob` in začasne povezave)
  · datoteke: `frontend/src/api/client.js` · pokriva: AC-1, AC-7
- [x] **T06** – Vitest testi za `filenameFromDisposition`: ime iz glave, ime v narekovajih, nadomestno ime brez glave
  · datoteke: `frontend/src/api/client.test.js` (obstoječa – teste dodamo, obstoječih ne brišemo) · pokriva: AC-7
- [x] **T07** – Gumb »Export to .ics« v `AttendanceModal` skladno z wireframom 03: v vrstici gumbov na dnu, desno od
  »Cancel«, slog `btn`, `type="button"`, zunaj `<fieldset disabled>`, viden v vseh stanjih; napaka prek
  `errorMessage(err)` v obstoječem `error`
  · datoteke: `frontend/src/components/AttendanceModal.jsx` · pokriva: AC-1, AC-6
- [x] **T08** – Lint in testi po ukazih iz AGENTS.md: `ruff check .`, `manage.py test` (z `db`),
  `npm run lint`, `npm test`, `npm run build`
- [x] **T09** – Preverjanje s Playwright MCP na http://localhost:5173 (`docker compose up --build`, `seed_demo`):
  prijava kot predavatelj, odpri lekcijo, gumb je desno od »Cancel«, klik prenese `<slug>.ics`, brez napake v modalu;
  preveri vsaj eno lekcijo v stanju, ki ni ASSIGNED · pokriva: AC-1, AC-6
- [x] ~~**T10** – Ročni uvoz izvožene datoteke v Google Koledar in Outlook~~ · **opuščeno** (odločitev uporabnice, 2026-12-02); AC-3 in AC-4 sta preverjena samo z avtomatskimi testi in pregledom datoteke iz T09
- [x] **T11** – Posodobitev dokumentacije: F11 v `docs/07-pregled-projekta.md` med implementirane
  (`docs/05-uporabniske-zgodbe.md` in wireframov ne spreminjamo) · datoteke: `docs/07-pregled-projekta.md`

## Preverjanje sprejemnih kriterijev

| AC | Kako je preverjen | Stanje |
| -- | ----------------- | ------ |
| AC-1 | `IcsExportApiTests.test_lecturer_downloads_ics_for_own_assignment`, `IcsExportApiTests.test_frontend_accept_header_returns_ics`, Playwright MCP (T09) | ☑ testi zeleni; Playwright (T09): gumb desno od »Cancel«, prenos `arrays-and-linked-lists.ics` brez napake |
| AC-2 | `IcsFormatTests.test_event_contains_title_times_description_and_program`, `IcsFormatTests.test_special_characters_are_escaped_and_long_lines_folded` | ☑ testi zeleni |
| AC-3 | `IcsFormatTests.test_times_are_utc_across_dst_change`; datoteka iz T09 (10:00 CET → `090000Z`) | ☑ test zelen (ročni uvoz opuščen) |
| AC-4 | `IcsFormatTests.test_event_contains_title_times_description_and_program` (en `VEVENT`, `CRLF`); datoteka iz T09 | ◐ struktura po RFC 5545 preverjena s testi; uvoz v Google Koledar in Outlook ni preizkušen (T10 opuščen) |
| AC-5 | `test_unauthenticated_user_gets_401`, `test_coordinator_cannot_export`, `test_admin_cannot_export`, `test_other_lecturer_cannot_export`, `test_missing_assignment_returns_404` | ☑ testi zeleni (`IcsExportApiTests`) |
| AC-6 | `IcsExportApiTests.test_export_works_in_every_status`, Playwright MCP (T09) | ☑ test zelen; Playwright (T09): prenos deluje v stanjih CONFIRMED in ASSIGNED |
| AC-7 | `IcsFormatTests.test_filename_is_slug_of_lesson_title`, `IcsFormatTests.test_filename_falls_back_to_lesson_id`, `client.test.js` (`filenameFromDisposition`) | ☑ testi zeleni |

## Dnevnik dela z agentom

| # | Kaj je šlo narobe / ročni poseg | Popravek v AGENTS.md ali skillu |
| - | ------------------------------- | ------------------------------- |
| 1 | Agent je v plan.md predvidel spremembo `docs/05-uporabniske-zgodbe.md` (označitev US-15 kot narejene); uporabnica je popravila: 05 so zahteve, stanje se vodi samo v `docs/07-pregled-projekta.md`. | AGENTS.md, »Do not change without explicit user confirmation«: dodana vrstica za `docs/05-uporabniske-zgodbe.md` in `docs/wireframes/` (dodala uporabnica). |
| 2 | Agent je predvidel morebitno posodobitev wireframa in ga pred pisanjem plana ni odprl (postavitev gumba je ugibal). Uporabnica je zahtevala, da wireframe odpre in upošteva, a ga ne spreminja. | Skill `feature-spec`, korak 2: wireframe (`.png`) je treba odpreti in v plan.md opisati postavitev; wireframov ne spreminjamo. |
| 3 | Agent je obnašanje glave `Accept` (406) zapisal kot domnevo iz branja DRF; uporabnica je zahtevala, da se domneva potrdi s testom. | Skill `add-api-endpoint`, korak 6: endpoint, ki ne vrača JSON, potrebuje test z glavo `Accept`, ki jo pošlje frontend. |
| 5 | Playwright MCP ni deloval: privzeto išče Google Chrome, ki ni nameščen, nato pa je pričakoval novejšo različico Chromiuma (1252 namesto 1223). Uporabnica je potrdila `--browser chromium` v `.mcp.json` in namestila brskalnik. | `.mcp.json`: `--browser chromium` (potrdila uporabnica). |
| 4 | Agent je v T06 `client.test.js` označil kot novo datoteko, čeprav že obstaja (ni preveril mape `src/api/`). | – (enkratna napaka; pred pisanjem tasks.md preveri obstoj datotek z `ls`) |
