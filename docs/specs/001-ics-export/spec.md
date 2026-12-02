# 001 – Izvoz lekcije v .ics

**Uporabniška zgodba:** US-15 (`docs/05-uporabniske-zgodbe.md`)
**Funkcionalnost:** F11
**Vloga:** predavatelj
**Status:** osnutek

## Opis

**Kot** predavatelj **želim** lekcijo izvoziti v format .ics, **da** jo dodam v svoj koledar (Google Koledar, Outlook).

Predavatelj zdaj svoje lekcije vidi samo v RollCallu. Z izvozom posamezne lekcije jo lahko z enim klikom prenese v koledar, ki ga uporablja vsak dan.

## Sprejemni kriteriji

- **AC-1:** V podrobnostih lastne lekcije (okno, ki se odpre ob kliku na lekcijo v koledarju) je gumb »Export to .ics«, ki prenese datoteko `.ics`.
- **AC-2:** Datoteka vsebuje en dogodek z naslovom, začetkom, koncem in opisom lekcije ter imenom programa.
- **AC-3:** Časi so pravilni v časovnem pasu Europe/Ljubljana, tudi ob prehodu na poletni ali zimski čas.
- **AC-4:** Datoteko je mogoče uvoziti v Google Koledar in Outlook kot en sam dogodek.
- **AC-5:** Izvoz je dovoljen samo predavatelju, ki je lekciji dodeljen. Drug predavatelj, koordinator ali administrator lekcije ne more izvoziti, neprijavljen uporabnik pa tudi ne.
- **AC-6:** Izvoz deluje v vseh stanjih dodelitve (ASSIGNED, REPORTED, CONFIRMED, REJECTED).
- **AC-7:** Ime datoteke: naslov lekcije (npr. `uvod-v-python.ics`)

## Obseg

**V obsegu:**

- izvoz ene lekcije v eno datoteko .ics,
- gumb v podrobnostih lekcije v koledarju predavatelja.

**Izven obsega:**

- izvoz več lekcij ali celega meseca naenkrat,
- naročnina na koledar (živa povezava, ki se sama osvežuje),
- izvoz za koordinatorja in administratorja,
- samodejna posodobitev dogodka, ko se lekcija v RollCallu spremeni.
