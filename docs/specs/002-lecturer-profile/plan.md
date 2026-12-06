# 002 – Profil in osebna statistika predavatelja: tehnični načrt

Specifikacija: [spec.md](spec.md)

## Povzetek rešitve

Na obstoječi `AssignmentViewSet` dodamo seznamsko akcijo `GET /api/assignments/stats/`, ki vrne štiri števce
za **prijavljenega** predavatelja. Števce izračuna nova funkcija v `services.py` z enim agregacijskim poizvedbenim
klicem nad `LessonAssignment`. Podatke profila (polno ime, e-pošta, vloga) frontend že ima v `AuthContext`
(iz `GET /api/auth/me/`), zato zanje ne potrebujemo novega endpointa. V frontendu dodamo stran `ProfilePage`
na poti `/profile` (samo `LECTURER`) in povezavo »Profile« v navigaciji predavatelja za »Calendar«.

## Podatkovni model

- Brez sprememb. Uporabimo obstoječa polja `LessonAssignment.user`, `status` in `attendance`
  ter `User.full_name`, `email`, `role`.
- Migracija: **ne**.

## API

| Metoda | Pot | Dovoljenja | Zahteva | Odgovor | Napake |
| ------ | --- | ---------- | ------- | ------- | ------ |
| GET | `/api/assignments/stats/` | `IsLecturer` | – (parametri se ne upoštevajo) | 200 `{"assigned": int, "confirmed": int, "absent": int, "pending": int}` | 401 (neprijavljen), 403 (koordinator, administrator) |

Podrobnosti:

- `backend/scheduling/views.py`: nova akcija `@action(detail=False, methods=["get"]) def stats(self, request)`
  na `AssignmentViewSet`, ki vrne `Response(services.lecturer_stats(request.user))`.
- `AssignmentViewSet.get_permissions()`: nova veja `if self.action == "stats": return [IsLecturer()]`
  (brez `CanAccessScheduleObject`, ker akcija ne dela z enim objektom).
- Akcija **ne uporablja** `get_queryset()`: ta za akcije, ki niso `list`, vrne vse dodelitve, zato bi bila
  napaka, če bi jo kdo kasneje uporabil brez filtra. Filter po uporabniku je v servisu (AC-6).
- Akcija ne sprejema parametra uporabnika (npr. `?user=`); vedno šteje za `request.user`. Tako drug predavatelj
  statistike ne more pridobiti (AC-6) in 404 ni mogoč.
- `urls.py` ostane nespremenjen: `SimpleRouter` registrira seznamske akcije (`detail=False`) **pred** potjo
  `assignments/<pk>/`, zato `stats` ne pade v `retrieve`. To potrdi test happy path.
- Serializer ni potreben (odgovor je slovar štirih celih števil).

## Poslovna pravila

- Nova funkcija v `backend/scheduling/services.py`:
  `lecturer_stats(user) -> dict` z enim `aggregate()` in `Count("id", filter=Q(...))`:
  - `assigned` = vse dodelitve z `user=user` (vsa stanja, tudi prihodnje lekcije),
  - `confirmed` = `status=CONFIRMED` in `attendance=PRESENT`,
  - `absent` = `status=CONFIRMED` in `attendance=ABSENT`,
  - `pending` = `status=REPORTED`.
  (AC-4). Brez dodelitev vrne same ničle (AC-8; `Count` vrne 0, ne `None`).
- Skladnost s koledarjem (AC-5): koledar kaže dodelitve, kjer je `user=request.user` (filter v
  `AssignmentViewSet.get_queryset()` za `list`). Statistika uporablja isti pogoj, samo brez omejitve meseca.
  Pri zamenjavi predavatelja (`replace_lecturer`) se `assignment.user` spremeni, zato dodelitev izgine iz
  koledarja **in** statistike prejšnjega predavatelja ter se prikaže pri novem.
- Pravila dostopa (AC-6, AC-7) so v dovoljenjih (`IsLecturer`) in v tem, da servis dobi samo `request.user`.

## Frontend

- **`frontend/src/pages/ProfilePage.jsx`** (nova): podatke profila vzame iz `useAuth().user`, statistiko naloži z
  `api("/assignments/stats/")` v `useEffect`; napako prikaže z `errorMessage(err)` v `<p role="alert">`
  (kot `CalendarPage`). Med nalaganjem prikaže »Loading…«. Oznake vlog
  (`{ ADMIN: "Administrator", COORDINATOR: "Coordinator", LECTURER: "Lecturer" }`) in seznam štirih kartic
  (ključ iz odgovora + oznaka, v vrstnem redu assigned, confirmed, absent, pending) sta konstanti v tej datoteki;
  ločenega modula v `lib/` ne dodajamo.
- **`frontend/src/App.jsx`**: `<Route path="/profile" element={only(["LECTURER"], <ProfilePage />)} />`.
  Koordinator in administrator dobita obstoječo stran »Access denied« iz `ProtectedRoute`, neprijavljen uporabnik
  je preusmerjen na `/login` (AC-7). `HOME_BY_ROLE.LECTURER` ostane `/calendar` (AC-1).
- **`frontend/src/components/Layout.jsx`**: `LINKS.LECTURER` dobi drugi element `["/profile", "Profile"]`
  za `["/calendar", "Calendar"]`.
- **Postavitev** (za stran profila wireframa ni, sledimo obstoječim stranem):
  - Wireframe `docs/wireframes/02-koledar.png` v glavi kaže povezavi »Calendar« in »Profile« drugo ob drugi, v tem
    vrstnem redu, pred gumbom »Logout«. Glave ne preurejamo; povezavo dodamo v obstoječi `<nav>`, kjer je zdaj
    »Calendar«, zato bo vrstni red Calendar · Profile enak wireframu.
  - Vsebina strani: naslov `h1` »Profile« (`text-xl font-semibold`, kot ostale strani), pod njim `card` s
    seznamom `<dl>`: Name (`full_name`), Email, Role (oznaka vloge). Pod kartico naslov `h2` »My statistics«
    in mreža štirih kartic (`grid grid-cols-2 gap-4 sm:grid-cols-4`, vsaka `card`) z veliko številko in oznako.
  - Oznake v angleščini: »Assigned lessons«, »Confirmed (present)«, »Absent«, »Pending review«.
    »Confirmed« v legendi koledarja pomeni stanje CONFIRMED (tudi odsotne), zato pojasnilo »(present)« prepreči
    zmedo.

## Testi

Backend: nov razred `LecturerStatsApiTests(SchedulingTestCase)` v `backend/scheduling/tests.py` (`APIClient`,
`force_authenticate`) in `LecturerStatsServiceTests` za `services.lecturer_stats`.

| Sprejemni kriterij | Test |
| ------------------ | ---- |
| AC-1 | Playwright MCP: povezava »Profile« je za »Calendar«, po prijavi je predavatelj na `/calendar` |
| AC-2 | Playwright MCP: stran prikaže polno ime, e-pošto in »Lecturer« |
| AC-3 | Playwright MCP: natanko štiri kartice z oznakami »Assigned lessons«, »Confirmed (present)«, »Absent«, »Pending review« |
| AC-4 | `LecturerStatsServiceTests.test_counts_follow_status_and_attendance_rules` (dodelitve v stanjih ASSIGNED – tudi prihodnja, REPORTED, CONFIRMED+PRESENT, CONFIRMED+ABSENT, REJECTED → assigned=5, confirmed=1, absent=1, pending=1) |
| AC-5 | `LecturerStatsApiTests.test_stats_match_calendar_assignments`: isti predavatelj pokliče `/api/assignments/` **brez** parametra `month` (vrne vse njegove dodelitve), odgovor prešteje po stanjih in prisotnosti po pravilih AC-4 in primerja s `/api/assignments/stats/`; podatki zajemajo več mesecev, pretekle in prihodnje lekcije; `test_replaced_assignment_moves_to_new_lecturer` |
| AC-6 | `test_lecturer_sees_only_own_stats` (dodelitve drugega predavatelja se ne štejejo), `test_user_query_parameter_is_ignored` (`?user=<id drugega>` vrne lastne številke) |
| AC-7 | `test_unauthenticated_user_gets_401`, `test_coordinator_gets_403`, `test_admin_gets_403`; v frontendu ročno s Playwright MCP (koordinator na `/profile` vidi »Access denied«) |
| AC-8 | `test_lecturer_without_assignments_gets_zeros` |
| (vse) | `test_lecturer_gets_own_stats` (happy path, 200, ključi odgovora; hkrati potrdi, da router `stats` ne usmeri v `retrieve`) |

Frontend: novih Vitest testov ni (stran nima čistih pomožnih funkcij, novih knjižnic, kot sta jsdom ali Testing
Library, ne dodajamo). Obstoječi `npm test` mora ostati zelen. Stran preverimo s Playwright MCP na
http://localhost:5173 (z demo podatki `seed_demo`): predavatelj (AC-1, AC-2, AC-3, številke enake API odgovoru),
koordinator na `/profile` (AC-7).

## Dokumentacija

- `docs/07-pregled-projekta.md`: F13 premaknemo med implementirane in dodamo vrstico US-17 v tabelo.
- `docs/05-uporabniske-zgodbe.md` in wireframov **ne spreminjamo**.

## Tveganja in alternative

- **Pot `/api/auth/me/stats/` ali `/api/profile/`** namesto `/api/assignments/stats/`: bolj »osebno« ime, a bi
  statistiko dodelitev postavili v app `accounts`, ki ne pozna modela `LessonAssignment`. Izbrana pot ostane v
  `scheduling` in sledi vzorcu akcij na `AssignmentViewSet`.
- **Razširitev `GET /api/auth/me/`** s statistiko: en klic manj, a bi se statistika računala ob vsakem nalaganju
  aplikacije (AuthContext) in za vse vloge.
- **Štetje v frontendu** iz `/api/assignments/` brez parametra `month`: brez novega endpointa, a prenese vse
  dodelitve in podvoji pravila štetja v JavaScriptu.
- **Pot `stats` proti `<pk>`**: če bi se vrstni red poti v routerju spremenil, bi `/assignments/stats/` šla v
  `retrieve` in vrnila 404. Happy path test to ujame.
- **Zmeda »Assigned«**: v legendi koledarja »Assigned« pomeni stanje ASSIGNED, v statistiki pa vse dodelitve.
  Oznaka »Assigned lessons« to omili.
- **Frontend brez avtomatskih testov**: stran preverimo samo ročno s Playwright MCP; regresije v prihodnje ne bo
  ujel CI. Sprejeto, ker je logika štetja v backendu in tam pokrita s testi.
- Ni nove knjižnice, storitve ali spremembe avtentikacije, zato **ADR ni potreben**.

## Odločitve po pregledu (2026-12-06)

- Oznake kartic: »Assigned lessons«, »Confirmed (present)«, »Absent«, »Pending review«.
- Pot ostane `GET /api/assignments/stats/`; da router `stats` ne zamenja s `<pk>`, potrdi test.
- AC-5: test primerja statistiko z odgovorom `/api/assignments/` brez parametra `month`, preštetim po stanjih
  (brez seštevanja po mesecih).
- `lib/profile.js` ne dodajamo; oznake so v `ProfilePage.jsx`, frontend preverimo s Playwright MCP.
