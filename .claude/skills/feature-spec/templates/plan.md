# NNN – <Ime funkcionalnosti>: tehnični načrt

Specifikacija: [spec.md](spec.md)

## Povzetek rešitve

2–4 stavki: kako bomo funkcionalnost izvedli.

## Podatkovni model

- Spremembe modelov (datoteka, polja) ali »brez sprememb«.
- Migracija: da/ne (potrebna potrditev uporabnika).

## API

| Metoda | Pot | Dovoljenja | Zahteva | Odgovor | Napake |
| ------ | --- | ---------- | ------- | ------- | ------ |
| GET    | `/api/...` | `IsLecturer` + lastništvo | – | 200 ... | 403, 404 |

## Poslovna pravila

- Pravilo → funkcija v `backend/<app>/services.py`.

## Frontend

- Strani / komponente (`frontend/src/...`), pot v `App.jsx`, povezava na wireframe.

## Testi

| Sprejemni kriterij | Test |
| ------------------ | ---- |
| AC-1 | `backend/<app>/tests.py::<Class>.test_...` |

## Tveganja in alternative

- ...
