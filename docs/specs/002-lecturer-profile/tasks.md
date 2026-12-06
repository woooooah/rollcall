# 002 – Profil in osebna statistika predavatelja: naloge

Načrt: [plan.md](plan.md)

## Naloge

- [ ] **T01** – Servisna funkcija `lecturer_stats(user) -> dict`: en `aggregate()` s `Count("id", filter=Q(...))`
  nad dodelitvami z `user=user`; ključi `assigned` (vsa stanja, tudi prihodnje lekcije), `confirmed`
  (CONFIRMED + PRESENT), `absent` (CONFIRMED + ABSENT), `pending` (REPORTED); brez dodelitev same ničle
  · datoteke: `backend/scheduling/services.py` (obstoječa) · pokriva: AC-4, AC-8
- [ ] **T02** – Testi servisa (razred `LecturerStatsServiceTests`): `test_counts_follow_status_and_attendance_rules`
  (ASSIGNED v prihodnosti, REPORTED, CONFIRMED+PRESENT, CONFIRMED+ABSENT, REJECTED → 5/1/1/1; dodelitev drugega
  predavatelja se ne šteje), `test_lecturer_without_assignments_gets_zeros`
  · datoteke: `backend/scheduling/tests.py` (obstoječa – teste dodamo, obstoječih ne spreminjamo)
  · pokriva: AC-4, AC-6, AC-8
- [ ] **T03** – Akcija `GET /api/assignments/stats/` na `AssignmentViewSet`: `@action(detail=False, methods=["get"])`,
  vrne `Response(services.lecturer_stats(request.user))`, ne uporablja `get_queryset()` in ne bere parametrov;
  v `get_permissions()` veja `if self.action == "stats": return [IsLecturer()]`; `urls.py` ostane nespremenjen
  · datoteke: `backend/scheduling/views.py` (obstoječa) · pokriva: AC-6, AC-7
- [ ] **T04** – API testi (razred `LecturerStatsApiTests`): `test_lecturer_gets_own_stats` (200, štirje ključi –
  potrdi, da router `stats` ne usmeri v `retrieve`; **če vrne 404, se ustavi, popravi `plan.md` in obvesti
  uporabnico**); `test_stats_match_calendar_assignments` (`/api/assignments/` brez `month`, preštej po stanjih in
  prisotnosti po pravilih AC-4, primerjaj s `stats`; lekcije v več mesecih, pretekle in prihodnje);
  `test_replaced_assignment_moves_to_new_lecturer`; `test_lecturer_sees_only_own_stats`;
  `test_user_query_parameter_is_ignored`; `test_unauthenticated_user_gets_401`; `test_coordinator_gets_403`;
  `test_admin_gets_403`; `test_lecturer_without_assignments_gets_zeros` (API)
  · datoteke: `backend/scheduling/tests.py` · pokriva: AC-5, AC-6, AC-7, AC-8
- [ ] **T05** – Stran profila: naslov »Profile«, kartica z Name / Email / Role (oznake vlog kot konstanta v datoteki),
  naslov »My statistics« in mreža štirih kartic »Assigned lessons«, »Confirmed (present)«, »Absent«,
  »Pending review«; podatki profila iz `useAuth().user`, statistika prek `api("/assignments/stats/")`, napaka z
  `errorMessage(err)` v `<p role="alert">`, med nalaganjem »Loading…«
  · datoteke: `frontend/src/pages/ProfilePage.jsx` (nova) · pokriva: AC-2, AC-3, AC-8
- [ ] **T06** – Pot in navigacija: `<Route path="/profile" element={only(["LECTURER"], <ProfilePage />)} />`;
  `LINKS.LECTURER` dobi `["/profile", "Profile"]` za `["/calendar", "Calendar"]` (vrstni red kot v wireframu 02);
  `HOME_BY_ROLE` ostane nespremenjen
  · datoteke: `frontend/src/App.jsx`, `frontend/src/components/Layout.jsx` (obstoječi) · pokriva: AC-1, AC-7
- [ ] **T07** – Lint in testi po ukazih iz AGENTS.md: `ruff check .`, `manage.py test` (z `db`),
  `npm run lint`, `npm test`, `npm run build`
- [ ] **T08** – Preverjanje s Playwright MCP na http://localhost:5173 (`docker compose up --build`, `seed_demo`):
  prijava kot predavatelj pristane na `/calendar`; povezava »Profile« je desno od »Calendar«; stran prikaže polno
  ime, e-pošto, »Lecturer« in štiri kartice z oznakami iz AC-3; številke so enake odgovoru
  `/api/assignments/stats/`; prijava kot koordinator in odprtje `/profile` prikaže »Access denied«
  · pokriva: AC-1, AC-2, AC-3, AC-5, AC-7
- [ ] **T09** – Posodobitev dokumentacije: F13 v `docs/07-pregled-projekta.md` med implementirane in vrstica US-17 v
  tabeli (`docs/05-uporabniske-zgodbe.md` in wireframov ne spreminjamo) · datoteke: `docs/07-pregled-projekta.md`

## Preverjanje sprejemnih kriterijev

| AC | Kako je preverjen | Stanje |
| -- | ----------------- | ------ |
| AC-1 | Playwright MCP (T08): povezava »Profile« za »Calendar«, začetna stran `/calendar` | ☐ |
| AC-2 | Playwright MCP (T08): polno ime, e-pošta, »Lecturer« | ☐ |
| AC-3 | Playwright MCP (T08): natanko štiri kartice s potrjenimi oznakami | ☐ |
| AC-4 | `LecturerStatsServiceTests.test_counts_follow_status_and_attendance_rules` | ☐ |
| AC-5 | `LecturerStatsApiTests.test_stats_match_calendar_assignments`, `test_replaced_assignment_moves_to_new_lecturer`; Playwright MCP (T08) | ☐ |
| AC-6 | `test_lecturer_sees_only_own_stats`, `test_user_query_parameter_is_ignored`, servisni test (T02) | ☐ |
| AC-7 | `test_unauthenticated_user_gets_401`, `test_coordinator_gets_403`, `test_admin_gets_403`; Playwright MCP (T08) | ☐ |
| AC-8 | `test_lecturer_without_assignments_gets_zeros` (servis in API) | ☐ |

## Dnevnik dela z agentom

| # | Kaj je šlo narobe / ročni poseg | Popravek v AGENTS.md ali skillu |
| - | ------------------------------- | ------------------------------- |
| 1 | Agent je novo vejo ustvaril po `git pull` iz `origin/main`; uporabnica je mislila, da je to izvirni repozitorij, ne njen fork. Agent je preveril, da `origin` kaže na njen račun (`woooooah`), zato sprememba ni bila potrebna. | – (brez popravka; nesporazum, ne napaka) |
| 2 | Agent je v plan.md predlagal modul `frontend/src/lib/profile.js` samo zato, da bi imel frontend kaj testirati z Vitestom; uporabnica ga je zavrnila (oznake ostanejo v strani, preverjanje s Playwright MCP). | Skill `write-tests`, pravila: »Do not create modules only to have something to test. If a change has no frontend logic, verify the UI with Playwright MCP instead.« (dodala uporabnica). |
| 3 | Agent je za AC-5 predlagal test, ki sešteva odgovore koledarja po mesecih; uporabnica je določila enostavnejši test s `/api/assignments/` brez parametra `month`. | – |
