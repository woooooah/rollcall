# 001 – Izvoz lekcije v .ics: tehnični načrt

Specifikacija: [spec.md](spec.md)

## Povzetek rešitve

Na obstoječi `AssignmentViewSet` dodamo akcijo `GET /api/assignments/<id>/ics/`, ki za dodelitev prijavljenega
predavatelja vrne datoteko `text/calendar` z enim dogodkom `VEVENT`. Vsebino .ics sestavimo sami (brez nove knjižnice)
v čisti funkciji v backendu, čase zapišemo v UTC, zato so pravilni tudi ob prehodu na poletni/zimski čas.
V frontendu v `AttendanceModal` dodamo gumb »Export to .ics«, ki datoteko prenese prek nove pomožne funkcije v
`api/client.js`.

Izhodišče je **dodelitev** (`LessonAssignment`), ne lekcija: koledar predavatelja že dela z dodelitvami
(`/api/assignments/?month=...`), `CanAccessScheduleObject` pa predavatelju dovoli dostop samo do lastne dodelitve.
`LessonViewSet` je namenjen samo koordinatorju in administratorju, zato bi pot `/api/lessons/<id>/ics/` zahtevala
novo preverjanje lastništva.

## Podatkovni model

- Brez sprememb. Uporabimo obstoječa polja `Lesson.title`, `description`, `starts_at`, `ends_at`, `Program.title`
  in `LessonAssignment.user`, `status`.
- Migracija: **ne**.

## API

| Metoda | Pot | Dovoljenja | Zahteva | Odgovor | Napake |
| ------ | --- | ---------- | ------- | ------- | ------ |
| GET | `/api/assignments/<id>/ics/` | `IsLecturer` + `CanAccessScheduleObject` (lastna dodelitev) | – | 200, `Content-Type: text/calendar; charset=utf-8`, `Content-Disposition: attachment; filename="<slug>.ics"`, telo: besedilo iCalendar | 401 (neprijavljen), 403 (koordinator, administrator, drug predavatelj), 404 (dodelitev ne obstaja) |

Podrobnosti:

- `backend/scheduling/views.py`: v `AssignmentViewSet.get_permissions()` dodamo `"ics"` k veji
  `[IsLecturer(), CanAccessScheduleObject()]` (skupaj z `report`). Nova akcija
  `@action(detail=True, methods=["get"]) def ics(...)`: `get_object()` → klic funkcij iz `ics.py` → `HttpResponse`.
- Odgovor je Djangov `HttpResponse`, ne DRF `Response`, ker je `DEFAULT_RENDERER_CLASSES` samo `JSONRenderer`
  in nastavitev (`config/settings.py`) ne spreminjamo. Napake (401/403/404) DRF še vedno vrne kot JSON.
- Glava `Accept`: frontend pošlje `Accept: text/calendar, application/json`. Ker DRF pred akcijo izvede pogajanje
  o vsebini (content negotiation) samo z `JSONRenderer`, mora backend test potrditi, da zahteva **s točno to glavo**
  vrne 200 in `text/calendar` (in ne 406). Če test pokaže 406, se načrt popravi, preden nadaljujemo s frontendom.
- `get_queryset()` za akcije, ki niso `list`, vrne vse dodelitve, zato drug predavatelj dobi **403** (ne 404) –
  enako kot pri obstoječi akciji `report`.
- `urls.py` ostane nespremenjen (router akcijo registrira sam: `/api/assignments/<pk>/ics/`).

## Poslovna pravila

- Pravilo dostopa (samo dodeljeni predavatelj, AC-5) je v obstoječih dovoljenjih `IsLecturer` +
  `CanAccessScheduleObject`; nov `services.py` ni potreben.
- Izvoz ni omejen s stanjem dodelitve (AC-6) – akcija stanja ne preverja.
- Sestava datoteke v novem modulu **`backend/scheduling/ics.py`** (čiste funkcije, brez `request`):
  - `lesson_to_ics(lesson, uid, now) -> str`:
    - `BEGIN:VCALENDAR`, `VERSION:2.0`, `PRODID:-//RollCall//Lesson export//EN`, `CALSCALE:GREGORIAN`,
      `METHOD:PUBLISH`, en `VEVENT`, `END:VCALENDAR`;
    - `UID:lesson-<lesson.id>@rollcall` (stabilen, ponovni uvoz ne podvoji dogodka v večini koledarjev),
    - `DTSTAMP` = `now` v UTC,
    - `DTSTART` / `DTEND` = `starts_at` / `ends_at` v UTC v obliki `YYYYMMDDTHHMMSSZ` (AC-3),
    - `SUMMARY` = samo naslov lekcije, `DESCRIPTION` = opis lekcije + vrstica `Program: <ime programa>` (AC-2);
      ime programa je samo v `DESCRIPTION` (brez `CATEGORIES`);
    - ubežanje znakov po RFC 5545 (`\\`, `;`, `,`, nova vrstica → `\n`), prelom vrstic na 75 oktetov
      (UTF-8, ne prelomi sredi znaka), konci vrstic `CRLF`.
  - `ics_filename(lesson) -> str`: `django.utils.text.slugify(lesson.title)` + `.ics`
    (`"Uvod v Python"` → `uvod-v-python.ics`, šumniki se pretvorijo: `Čarovnija` → `carovnija`);
    če je slug prazen, `lesson-<id>.ics` (AC-7).
- View dodelitev naloži z `select_related("lesson__program")` (že v `get_queryset()`).

## Frontend

- `frontend/src/api/client.js` (edino mesto s `fetch`): nova funkcija `download(path, fallbackName)`:
  `fetch` z `credentials: "same-origin"` in `Accept: text/calendar, application/json`; ob napaki vrže `ApiError`
  (JSON telo); ob uspehu prebere `Blob`, ime datoteke vzame iz `Content-Disposition`, ustvari
  `URL.createObjectURL`, klikne začasno povezavo `<a download>` in URL sprosti.
  Čista pomožna funkcija `filenameFromDisposition(header, fallback)` je izvožena, da jo lahko testiramo.
- `frontend/src/components/AttendanceModal.jsx`: gumb `type="button"` s klasom `btn` in besedilom
  »Export to .ics«; viden v vseh stanjih (AC-6), ni del `<fieldset disabled>`.
  Ob napaki nastavi obstoječi `error` z `errorMessage(err)`.
- Nova stran ali pot v `App.jsx` **ni potrebna**; modal se že odpre na `/calendar` (samo `LECTURER`).
- Wireframe `docs/wireframes/03-prijava-prisotnosti.png` (ga ne spreminjamo, samo upoštevamo): kartica ima od zgoraj
  navzdol naslov lekcije, podrobnosti (Program, Date, Time), razdelek »Attendance« z izbiro Present/Absent in na dnu
  levo poravnano vrstico gumbov »Submit« in »Cancel« enakega (sivega) sloga. Gumba za izvoz wireframe ne prikazuje,
  zato ga postavimo v **isto vrstico gumbov na dnu, desno od »Cancel«**, v enakem slogu kot »Cancel« (`btn`, ne
  `btn-primary`), da ne tekmuje z glavnim dejanjem »Submit«. Vrstni red: Submit · Cancel · Export to .ics.
  Postavitve podrobnosti, razdelka Attendance in obstoječih gumbov ne spreminjamo.

## Testi

Backend: nov razred `IcsExportApiTests(SchedulingTestCase)` v `backend/scheduling/tests.py` (`APIClient`,
`force_authenticate`), za čiste funkcije pa `IcsFormatTests` brez API-ja.

| Sprejemni kriterij | Test |
| ------------------ | ---- |
| AC-1 | `IcsExportApiTests.test_lecturer_downloads_ics_for_own_assignment` (200, `text/calendar`, `attachment`); `IcsExportApiTests.test_frontend_accept_header_returns_ics` (glava `Accept: text/calendar, application/json` → 200, ne 406); končno preverjanje gumba s Playwright MCP |
| AC-2 | `IcsFormatTests.test_event_contains_title_times_description_and_program` (en `BEGIN:VEVENT`, `SUMMARY`, `DTSTART`, `DTEND`, `DESCRIPTION` s programom) |
| AC-2 | `IcsFormatTests.test_special_characters_are_escaped_and_long_lines_folded` |
| AC-3 | `IcsFormatTests.test_times_are_utc_across_dst_change` (lekcija 10:00 Ljubljana 24. 10. 2026 → `080000Z`, 26. 10. 2026 → `090000Z`; podobno za 28. 3. in 30. 3. 2026) |
| AC-4 | avtomatsko: test, da je točno en `VEVENT` in da vrstice končajo s `CRLF`; ročni uvoz v Google Koledar in Outlook je opuščen (odločitev uporabnice) |
| AC-5 | `test_unauthenticated_user_gets_401`, `test_coordinator_cannot_export`, `test_admin_cannot_export`, `test_other_lecturer_cannot_export` (403), `test_missing_assignment_returns_404` |
| AC-6 | `test_export_works_in_every_status` (zanka čez `LessonAssignment.Status`, `subTest`) |
| AC-7 | `IcsFormatTests.test_filename_is_slug_of_lesson_title`, `test_filename_falls_back_to_lesson_id` |

Frontend (Vitest, okolje node, brez jsdom): `frontend/src/api/client.test.js` –
`filenameFromDisposition` vrne ime iz glave, ime v narekovajih in nadomestno ime, ko glave ni.
Novih knjižnic (npr. jsdom, Testing Library) ne dodajamo. Gumb in prenos na koncu preverimo s Playwright MCP na
http://localhost:5173: prijava kot predavatelj, klik na lekcijo v koledarju, gumb »Export to .ics« je v vrstici z
gumboma Submit/Cancel, klik sproži prenos datoteke `<slug>.ics`, v modalu ni napake.

## Dokumentacija

- `docs/07-pregled-projekta.md`: F11 premaknemo med implementirane.
- `docs/05-uporabniske-zgodbe.md` in wireframov **ne spreminjamo** (so zahteve, ne stanje).

## Tveganja in alternative

- **Knjižnica `icalendar`** namesto ročne sestave: robustnejša (ubežanje, prelom vrstic, VTIMEZONE), a doda
  odvisnost v `requirements.txt` (potrebna potrditev in ADR). Za en dogodek je ročna sestava dovolj; če bo kasneje
  izvoz več lekcij ali naročnina na koledar, preidemo na knjižnico (takrat ADR).
- **UTC namesto `TZID=Europe/Ljubljana`**: z `TZID` bi morali dodati blok `VTIMEZONE` (Outlook ga zahteva), sicer
  je čas napačen. UTC je enoznačen in ga vsi koledarji pretvorijo v lokalni čas uporabnika. Slabost: v surovi
  datoteki človek ne vidi lokalnega časa.
- **Povezava `<a href="/api/.../ics/" download>`** namesto `fetch`: enostavnejša, a obide `api/client.js` in ob
  napaki (npr. potekla seja) prenese JSON ali pokaže surovo stran namesto sporočila v modalu.
- **Pot `/api/lessons/<id>/ics/`**: bolj »naravna« po imenu, a bi zahtevala novo preverjanje, ali je predavatelj
  dodeljen lekciji, in spremembo `LessonViewSet.get_permissions()`; izbrana pot ponovno uporabi obstoječa dovoljenja.
- **Ime datoteke**: dve lekciji z enakim naslovom dobita enako ime – sprejemljivo, ker gre za posamezen prenos.
- Ker ni nove knjižnice, storitve ali spremembe avtentikacije, **ADR ni potreben**.

## Odločitve po pregledu (2026-12-02)

- Ime programa je samo v `DESCRIPTION`; `SUMMARY` je naslov lekcije.
- Čase zapišemo v UTC; test prehoda na poletni/zimski čas ostane, kot je načrtovan.
- Sestava datoteke v `backend/scheduling/ics.py`; drug predavatelj dobi 403.
- Obnašanje glave `Accept` (406) potrdi backend test z glavo, ki jo pošlje frontend.
- Brez novih knjižnic; gumb na koncu preverimo s Playwright MCP.
- Gumb postavimo skladno z wireframom 03; wireframov in `docs/05-uporabniske-zgodbe.md` ne spreminjamo,
  posodobimo samo `docs/07-pregled-projekta.md`.
