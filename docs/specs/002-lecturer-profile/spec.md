# 002 – Profil in osebna statistika predavatelja

**Uporabniška zgodba:** US-17 (`docs/05-uporabniske-zgodbe.md`)
**Funkcionalnost:** F13
**Vloga:** predavatelj
**Status:** implementirano

## Opis

**Kot** predavatelj **želim** videti svoj profil in osebno statistiko, **da** imam pregled nad svojimi lekcijami.

Predavatelj zdaj svoje lekcije vidi samo po mesecih v koledarju in nima skupnega pregleda, koliko lekcij mu je bilo dodeljenih, koliko jih je bilo potrjenih in koliko jih še čaka na potrditev koordinatorja. Stran s profilom združi osnovne podatke o računu in te številke na enem mestu.

## Sprejemni kriteriji

- **AC-1:** Prijavljen predavatelj odpre stran s svojim profilom prek povezave »Profile« v navigaciji, ki je poleg povezave »Calendar«. Začetna stran predavatelja po prijavi ostane koledar.
- **AC-2:** Profil prikazuje polno ime (ime in priimek v eni vrstici), e-pošto in vlogo.
- **AC-3:** Na isti strani je osebna statistika z natanko štirimi številkami: dodeljene, potrjene, odsotne in čakajoče lekcije. Postavitev sledi obstoječim stranem aplikacije (za to stran ni wireframa).
- **AC-4:** Številke se izračunajo iz vseh dodelitev predavatelja skupaj, brez izbire obdobja:
  - **dodeljene** = vse dodelitve predavatelja v vseh stanjih (tudi ASSIGNED in REJECTED), vključno z lekcijami v prihodnosti,
  - **potrjene** = dodelitve s stanjem CONFIRMED in prisotnostjo PRESENT,
  - **odsotne** = dodelitve s stanjem CONFIRMED in prisotnostjo ABSENT,
  - **čakajoče** = dodelitve s stanjem REPORTED.

  Dodelitve v stanju ASSIGNED in REJECTED štejejo samo med dodeljene, zato vsota ostalih treh številk ni nujno enaka številu dodeljenih.
- **AC-5:** Številke se ujemajo z lekcijami, ki jih predavatelj vidi v svojem koledarju, če seštejemo vse mesece (pretekle in prihodnje).
- **AC-6:** Predavatelj vidi samo svojo statistiko. Statistike drugega predavatelja ne more pridobiti niti z ročno spremenjenim naslovom ali zahtevo.
- **AC-7:** Koordinator in administrator, ki odpreta stran s profilom, vidita sporočilo o zavrnjenem dostopu, kot pri drugih straneh, namenjenih drugi vlogi (US-01, AC-4). Neprijavljen uporabnik je preusmerjen na prijavo, podatkov pa ne dobi.
- **AC-8:** Predavatelj brez dodelitev vidi profil in statistiko z vrednostmi 0 (brez napake).

## Obseg

**V obsegu:**

- stran s profilom in osebno statistiko za vlogo predavatelj,
- dostop do strani iz navigacije predavatelja,
- prikaz podatkov samo za branje.

**Izven obsega:**

- urejanje profila (ime, e-pošta) in sprememba gesla,
- profil in statistika za koordinatorja in administratorja,
- statistika sistema za administratorja (F10, US-14),
- grafi, izvoz statistike in seznam lekcij za posamezno številko,
- pravila zaklenjenega meseca (F9).

## Odprta vprašanja

- [x] **1. Obdobje statistike:** ali se številke nanašajo na vse dodelitve skupaj, na izbrani mesec ali na izbrano obdobje?
  **Odgovor:** vse dodelitve skupaj, brez izbirnika obdobja (AC-4, AC-5).
- [x] **2. Zavrnjene in nove dodelitve:** ali naj bodo zavrnjene dodelitve posebna (peta) številka?
  **Odgovor:** ne, ostanejo štiri številke, kot jih določa zgodba (AC-3, AC-4).
- [x] **3. Prihodnje lekcije:** ali »dodeljene« vključujejo tudi lekcije v prihodnosti?
  **Odgovor:** da (AC-4).
- [x] **4. Ime in priimek:** ali zadošča prikaz polnega imena v eni vrstici?
  **Odgovor:** da (AC-2).
- [x] **5. Wireframe:** ali bo za stran dodan wireframe?
  **Odgovor:** ne, postavitev sledi obstoječim stranem (AC-3).
- [x] **6. Dostop do strani:** kje je povezava do profila in katera je začetna stran?
  **Odgovor:** povezava »Profile« v navigaciji predavatelja poleg »Calendar«, začetna stran ostane koledar (AC-1).
- [x] **7. Ostale vloge:** kaj vidita koordinator in administrator?
  **Odgovor:** sporočilo o zavrnjenem dostopu, kot pri drugih straneh (AC-7).
