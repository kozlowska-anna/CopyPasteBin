# Etap 0 — wyniki testów na Windows

Podsumowania wykonanych scenariuszy z [TEST-PROTOCOL.md](TEST-PROTOCOL.md).
Każdy wpis rozdziela trzy rodzaje informacji:

- **Fakty z dziennika sondy** — to, co zapisała sonda (metadane, bez treści).
- **Obserwacje `Win+V`** — to, co osoba testująca zobaczyła w historii
  schowka; sonda historii `Win+V` nie sprawdza.
- **Ograniczenia dowodowe** — czego te dane nie dowodzą.

Dzienniki sondy, identyfikatory testowe i pliki `.exe` **nie są** częścią
repozytorium. Nazwy dzienników podano wyłącznie po to, by można było je
odnaleźć w lokalnym katalogu `windows\wyniki` komputera testowego.

## Środowisko

| Pozycja | Wartość |
|---|---|
| Komputer | Dell (komputer testowy) |
| System | Windows 11 Home, kompilacja 10.0.26200 |
| Architektura | x64 (AMD64) |
| Konto | zwykłe, `elevated=false` we wszystkich dziennikach |
| Historia `Win+V` | włączona |
| Synchronizacja między urządzeniami | *do uzupełnienia* |
| Sposób uruchamiania | interaktywny PowerShell, ręcznie |

---

## S5c — unikalny identyfikator a historia `Win+V` (18.11.2026)

**Ocena: zamknięty.**

### Fakty z dziennika sondy

| Dziennik | Próba | Format syntetyczny | `history_val` | `cloud_val` | `exclude_monitor` | Obce zdarzenia w czasie próby |
|---|---|---|---|---|---|---|
| `s05c-20261118-141020` | 1: `history=1 cloud=0` | obecny | 1 | 0 | absent | **tak** (przed próbą) |
| `s05c-20261118-141020` | 2: `history=0 cloud=0` | obecny | 0 | 0 | absent | **tak** (przed próbą) |
| `s05c-20261118-141020` | 3: `+exclude-monitor` | obecny | 0 | 0 | present | **tak** (przed próbą) |
| `s05c-r-20261118-142908` | — | — | — | — | — | podejście przerwane, brak publikacji |
| `s05c-r-20261118-143310` | 2 (powtórka) | obecny | 0 | 0 | absent | **nie** |
| `s05c-r-20261118-143310` | 3 (powtórka) | obecny | 0 | 0 | present | **nie** |

- Wartości flag mają poprawny rozmiar (brak dopisku `_size_gt4`).
- W pierwszym podejściu przed każdą próbą widać podwójne zdarzenie bez formatu
  syntetycznego, 2–3 s przed publikacją — ślad skopiowania polecenia do
  PowerShella. Pierwsze z tych zdarzeń dwukrotnie miało `open=failed
  open_error=5` (rywalizacja z programem kopiującym przy jednej próbie
  otwarcia).
- W powtórce S5c-R obce zdarzenia wystąpiły dopiero po próbie 3 (najpewniej
  kopiowanie wyników), poza oknem pomiaru.
- Wszystkie dzienniki zamknięte (`probe_summary`, `probe_stop`); w żadnym nie
  występuje `CPB-STAGE0-CANARY`.

### Obserwacje `Win+V`

| Próba | Obserwacja | Status |
|---|---|---|
| 1: `history=1 cloud=0` | identyfikator widoczny | kontrola pozytywna |
| 2: pierwsze podejście | zgłoszono „nowy identyfikator" | **unieważnione** — zanieczyszczenie kopiowanymi poleceniami, brak potwierdzenia zgodności znak po znaku |
| 3: pierwsze podejście | widoczny wpis z `exclude-monitor` | **unieważnione** — najpewniej kafelek ze skopiowanym poleceniem |
| 2: powtórka S5c-R | identyfikator **nieobecny** | wiążące |
| 3: powtórka S5c-R | identyfikator **nieobecny** | wiążące |
| `history=0 cloud=0` w S6 (15:14) | identyfikator **nieobecny**, `EXIT=0` | niezależne potwierdzenie próby 2 |

### Wniosek

Na tej kompilacji Windows wpis z `CanIncludeInClipboardHistory = 0` (DWORD)
nie trafia do historii `Win+V`; wpis z wartością `1` trafia. Pierwsze
podejście pokazało, że kopiowanie poleceń podczas pomiaru unieważnia
obserwacje — stąd „Zasady pomiaru" w protokole.

### Ograniczenia dowodowe

- Kody `EXIT` właściciela z powtórki S5c-R nie zostały zapisane; sonda
  potwierdza jednak, że obie publikacje się udały.
- Nie wyodrębniono wpływu samego `ExcludeClipboardContentFromMonitorProcessing`
  (próba 3 miała jednocześnie `history=0`).
- Każdy wariant w powtórce wykonano raz (próba 2 ma dodatkowe potwierdzenie w
  S6).
- Zmiany schowka między uruchomieniami sondy nie są rejestrowane.

---

## S6 — formaty prywatności z uszkodzonymi wartościami (18.11.2026)

**Ocena: PASS** (z ograniczeniami poniżej).

**Odstępstwo od pierwotnego protokołu:** według notatek osoby testującej
polecenia S6 wykonano z dodatkowym `--unique-canary`, aby kafelki `Win+V` dało
się przypisać do konkretnych prób. Dziennik sondy nie rejestruje tekstu
schowka, więc nie potwierdza tego niezależnie; ostatnia próba
(`--unique-canary --history 0 --cloud 0`) ma to potwierdzone wyjściem
właściciela.

### Fakty z dziennika sondy

| Dziennik | Wariant | Odczyt sondy | EXIT |
|---|---|---|---|
| `s06-20261118-144515` | `--history bad-value` | `history_fmt=present`, `history_val=invalid_value`, `cloud_fmt=absent` | nie zapisano |
| `s06-20261118-145651` | `--history short` | `history_fmt=present`, `history_val=invalid_short`, `cloud_fmt=absent` | nie zapisano |
| `s06b-20261118-150310` | `--cloud bad-value` | `cloud_fmt=present`, `cloud_val=invalid_value`, `history_fmt=absent` | nie zapisano |
| `s06-cloud-short-151109` | `--cloud short` | `cloud_fmt=present`, `cloud_val=invalid_short`, `history_fmt=absent` | 0 |
| `s06-presence-151408` (sonda `--presence-only`) | `--unique-canary --history 0 --cloud 0` | `presence_only=true`, `history_fmt=present`, `cloud_fmt=present`, `history_val=-`, `cloud_val=-` | 0 |

- We wszystkich próbach format syntetyczny obecny, `open=ok`, brak obcych
  zdarzeń w czasie próby.
- Ostatnia próba: `seq_after=2360` w dzienniku zgadza się z `seq=2360` w
  wierszu `publish` właściciela (`open=ok emptied=true text=set synthetic=set
  history=0:set cloud=0:set text_published=true`).
- Dzienniki bez publikacji testowej — **nieudane wywołania, nie wyniki**:
  `s06-20261118-144424` (dwa obce zdarzenia, najpewniej skopiowane polecenie),
  `s06-20261118-145143`, `s06-20261118-145313`, `s06b-20261118-150027`,
  `s06b-20261118-150146`, `s06-cloud-short-150946` (prawdopodobnie m.in.
  polecenia z błędną ścieżką `.\build\` uruchomione w katalogu
  `windows\build`; nieodnalezione polecenie nie uruchamia żadnego programu).
- Wszystkie 11 dzienników S6 zamknięte (`probe_summary`, `probe_stop`),
  `elevated=false`; w żadnym nie występuje `CPB-STAGE0-CANARY`.

### Obserwacje `Win+V`

| Wariant | Obserwacja |
|---|---|
| `--history bad-value` | nowy wpis widoczny |
| `--history short` | nowy wpis widoczny (program uruchomiony dwukrotnie) |
| `--cloud bad-value` | nowy wpis widoczny |
| `--cloud short` | nowy wpis widoczny |
| `--history 0 --cloud 0` (kontrola) | identyfikator nieobecny |

### Wniosek

Sonda poprawnie rozróżnia wartość nieprawidłową (`invalid_value`) i za krótką
(`invalid_short`) i nie wypisuje ich treści; w trybie `--presence-only` nie
odczytuje wartości flag. W obu testowanych wariantach uszkodzona lub za krótka
wartość `CanIncludeInClipboardHistory` **nie** ukryła wpisu przed `Win+V`;
spośród przetestowanych wariantów wpis był ukryty tylko przy poprawnym DWORD
`0` (S5c-R i próba kontrolna S6).

### Ograniczenia dowodowe

- Drugie uruchomienie `--history short` nie zostało zarejestrowane w żadnym
  dzienniku.
- Numer sekwencji schowka zmieniał się także między uruchomieniami sondy
  (np. 2083→2092, 2103→2131, 2138→2173, 2224→2268, 2303→2352); tych zmian nie
  da się przypisać.
- Kody `EXIT` zapisano tylko dla `--cloud short` i próby kontrolnej.
- Każdy wariant zarejestrowano raz.
- Warianty `--cloud` nie zawierały formatu historii, więc widoczność wpisu w
  `Win+V` jest dla nich oczekiwana i nie mówi nic o obsłudze
  `CanUploadToCloudClipboard` przez Windows; synchronizacji w chmurze nie
  sprawdzano.

---

## S7 — zajęty schowek (22–23.11.2026)

**Ocena: PASS** (z odstępstwami i ograniczeniami poniżej).

Sonda „zwykła" — domyślna, jedna próba otwarcia (dziennik `s07-`); sonda „z
ponawianiem" — `--open-attempts 10 --open-delay-ms 50` (dziennik `s07b-`).
Wszystkie dzienniki zamknięte (`probe_summary`, `probe_stop`), `elevated=false`;
po każdej próbie żaden program testowy nie działał; w żadnym dzienniku nie
występuje `CPB-STAGE0-CANARY`.

**Odstępstwa od protokołu:**

- Próba 6 (przerwanie blokady): blokadę przerwano poleceniem
  `Stop-Process -Name CpbClipboardBlocker` z trzeciego okna zamiast `Ctrl+C`
  — patrz „Ograniczenia dowodowe".
- Wykonano dwie dodatkowe, nieplanowane próby z blokadą właściciela 10 000 ms
  (pomyłka w poleceniu); jeden z tych dzienników ma mylącą nazwę (tabela).
- Właściciela uruchamiano zwykle bez dopisku `; "EXIT=$LASTEXITCODE"`.
- Próbę 12 (blokada okresowa ze 100 cyklami) pominięto, bo wynik próby 11
  jest jednoznaczny.

### Fakty z dzienników

Blokada właściciela (`--hold-after-ms`). We wszystkich próbach wiersz
`publish` właściciela: `open=ok`, `text_published=true`, `hold_after=ok`
(poza próbą 1, która nie ma blokady), a `seq` zgadza się z `seq_before`
zdarzenia sondy. Każda próba ma dokładnie jedno zdarzenie z
`synthetic_fmt=present` na jedną publikację i żadnego obcego zdarzenia.

| Nr | Dziennik | Blokada | Sonda | `open` | `open_error` | `open_attempts` | `open_time` | EXIT |
|---|---|---|---|---|---|---|---|---|
| 1 | `s07-k0-20261123-001811` | brak (3 publikacje) | zwykła | ok (3×) | 0 | 1 | lt1ms | 0 (odczytany po 3. uruchomieniu) |
| 2 | `s07-h50-20261123-002913` | 50 ms | zwykła | failed | 5 | 1 | lt1ms | wywnioskowany: 0 |
| 2 (powt.) | `s07-h50-20261123-003630` | 50 ms | zwykła | failed | 5 | 1 | lt1ms | wywnioskowany: 0 |
| 3 | `s07b-h50-20261123-004437` | 50 ms | z ponawianiem | ok | 0 | 2 | 50to250ms | wywnioskowany: 0 |
| 4 | `s07-h250-20261123-004437` | 250 ms | zwykła | failed | 5 | 1 | lt1ms | wywnioskowany: 0 |
| 5 | `s07b-h250-20261123-004854` | 250 ms | z ponawianiem | ok | 0 | 6 | 250msto1s | wywnioskowany: 0 |
| 7 | `s07-h1000-20261123-010705` | 1000 ms | zwykła | failed | 5 | 1 | lt1ms | wywnioskowany: 0 |
| 8 | `s07b-h1000-20261123-013404` | 1000 ms | z ponawianiem | failed | 5 | 10 | 250msto1s | wywnioskowany: 0 |
| 9 | `s07-h5000-20261123-013530` | 5000 ms | zwykła | failed | 5 | 1 | lt1ms | wywnioskowany: 0 |
| 10 | `s07b-h5000-20261123-013629` | 5000 ms | z ponawianiem | failed | 5 | 10 | 250msto1s | wywnioskowany: 0 |
| dod. | `s07-int-20261123-005030` | 10 000 ms | zwykła | failed | 5 | 1 | lt1ms | 0 |
| dod. | `s07-h1000-20261123-010542` (**nazwa myląca** — faktycznie 10 000 ms) | 10 000 ms | zwykła | failed | 5 | 1 | lt1ms | wywnioskowany: 0 |

„Wywnioskowany: 0" — kod nie został wypisany; właściciel zwraca `3` wyłącznie
przy publikacji z `open=failed` (`SyntheticOwner.cs`), a wszystkie te
publikacje mają `open=ok`.

Przerwanie blokady (próba 6):

| Dziennik | Przebieg w oknie blokady | EXIT blokady | Właściciel po blokadzie | Sonda |
|---|---|---|---|---|
| `s07-int-20261123-005255` | `hold_start`, `hold_end` po 10 s — **nie przerwano** | 0 | `open=ok`, `text_published=true` | `open=ok`, 1 próba |
| `s07-int-20261123-005633` | jak wyżej — **nie przerwano** | 0 | `open=ok`, `text_published=true` | `open=ok`, 1 próba |
| `s07-int-20261123-010058` | `hold_start`, brak `hold_end` i `blocker_stop` — przerwano przez `Stop-Process` | −1 | `open=ok`, `text_published=true`, `seq=563` | `open=ok`, 1 próba, `seq_before=563` |

Wiążący jest trzeci wiersz; dwa pierwsze dokumentują zwolnienie schowka po
naturalnym końcu blokady.

Blokada okresowa (próba 11): dzienniki `s07-per25-20261123-013859` (sonda
zwykła) i `s07-blocker-20261123-013900` (blokada).

- Blokada: 25 z 25 cykli `hold_start`/`hold_end` (po około 200 ms, przerwy
  około 30 ms), żadnego `hold open=failed`, wiersz `blocker_stop`.
- Właściciel (`--count 10 --interval-ms 300 --vary`): 10 z 10 publikacji z
  `open=ok` i `text_published=true`, `EXIT=0`; kolejne publikacje co około
  470 ms zamiast co 300 ms.
- Sonda: 10 zdarzeń z `synthetic_fmt=present`, `seq_before` zgodne z 10
  wartościami `seq` właściciela (774–828), wszystkie `open=ok` przy 1 próbie,
  `failed_opens=0`, brak obcych zdarzeń.

Nieudane wywołania (dzienniki bez publikacji testowej, nie są wynikami):
`s07-k0-20261122-233943`, `s07-k0-20261122-233953`, `s07-k0-20261122-234330`,
`s07-k0-20261122-234411`, `s07b-h50-20261123-003253`,
`s07b-h50-20261123-004249` (sonda działała, właściciela nie uruchomiono) oraz
`s07b-h50-20261123-003256` (sonda omyłkowo uruchomiona w oknie właściciela;
jedno obce zdarzenie, najpewniej kopiowanie wyników).

Obserwacja uboczna: wiersz `render_all_request` pojawia się przy każdym
zakończeniu właściciela, także bez opóźnionego renderowania.

### Wniosek

Gdy schowek jest zajęty, sonda dostaje `open=failed` z kodem `5` (odmowa
dostępu). Krótkie ponawianie (do 10 × 50 ms) pozwoliło otworzyć schowek przy
blokadzie 50 i 250 ms; przy blokadzie 1000 ms i dłuższej nie wystarczyło.
Liczba prób rosła z długością blokady (2 przy 50 ms, 6 przy 250 ms). Sonda
nie zgubiła żadnego zdarzenia — w każdej próbie jedno zdarzenie na jedną
publikację — i nie ponawiała zdarzenia po czasie. Po zabiciu programu, który
trzymał schowek, Windows od razu go zwolnił. Przy blokadzie okresowej (około
87% czasu zajętości) sonda z jedną próbą otwarcia ani razu nie trafiła na
blokadę, choć właściciel był przez nią spowalniany.

### Ograniczenia dowodowe

- `Ctrl+C` w dwóch podejściach nie przerwało blokady (blokada doszła do
  `hold_end`). Nie ustalono, czy klawisze nie trafiły do okna, czy zostały
  naciśnięte za późno, czy program nie reaguje; zwolnienie po `Ctrl+C` **nie**
  zostało więc potwierdzone — potwierdzone jest tylko zwolnienie po
  `Stop-Process`.
- Wyjaśnienie wyniku blokady okresowej (powiadomienie dociera do sondy, zanim
  blokada odzyska schowek) jest hipotezą; wynik dotyczy tych parametrów
  blokady i jednej serii.
- Kody `EXIT` w większości prób są wywnioskowane z kodu, nie odczytane.
- Wiersz `publish` z `open=ok` nie podaje liczby prób ani czasu otwarcia,
  więc nie wiadomo, jak długo właściciel czekał na schowek w próbie 11.
- Każdy wariant wykonano raz (50 ms z sondą zwykłą i 10 000 ms — dwa razy).
- Przedziały `open_time` są zgrubne; liczba prób w sondzie z ponawianiem
  zależy także od rozdzielczości zegara systemu.
- Zmiany schowka między uruchomieniami sondy (widoczne jako skoki numeru
  sekwencji, np. 313→357, 742→768) nie są rejestrowane ani przypisane.

---

## S8 — opóźnione udostępnianie danych (06.12.2026)

**Ocena: PASS z zastrzeżeniami** — próby 1, 2, 3, 6 i 7 ważne; próby 4 i 5
nieważne według kryterium 6, z przyczyny opisanej w „Lukach protokołu".

Środowisko inne niż w poprzednich scenariuszach: Windows 11 Home 26H2,
kompilacja **10.0.26300.9974** (wcześniej 10.0.26200), x64, historia `Win+V`
włączona, `probe_version=0.2`. Narzędzia przebudowano tego dnia
(`build.cmd` bez ostrzeżeń).

**Odstępstwa od protokołu:**

- Próby wykonał Claude, a nie osoba testująca: sondę i właściciela
  uruchamiano w kartach panelu Terminal aplikacji Claude, przez skrypt
  pomocniczy z tabelą opcji z protokołu (bez wpisywania poleceń ręcznie);
  sondę zatrzymywano wysłanym `Ctrl+C`. Kopiowanie i wklejanie w próbie 6
  wykonano przez sterowanie Notatnikiem (computer use).
- Kolejność: próba 7 przed próbą 6 (próba 6 czekała na zgodę na sterowanie
  Notatnikiem).
- W próbie 6 pierwsze `Ctrl+A`/`Ctrl+C` trafiło w puste, przypadkiem otwarte
  okno Notatnika; kopiowanie `abc` powtórzono w oknie z `abc`, nadal w czasie
  oczekiwania sondy.
- Opcjonalnej próby 7 z wyłączoną historią (`tekst-h0`) nie wykonano.

### Fakty z dzienników

Wszystkie dzienniki sondy zamknięte (`probe_summary`, `probe_stop`),
`elevated=false`, `reentries=0`, `failed_opens=0`; po każdej próbie żaden
program testowy nie działał; w żadnym dzienniku w `wyniki` nie występuje
`CPB-STAGE0-CANARY`. Każdy właściciel: `owner_start` zgodny z tabelą, jeden
`publish` z `open=ok`, `EXIT=0`, `owner_summary render_requests=1`.
`seq_before` zdarzenia z `synthetic_fmt=present` zawsze równe `seq`
właściciela.

| Nr | Dzienniki (`s08-…`) | `synthetic_render` | `render_wait_ms` (sonda) | `render_result` / `render_ms` (właściciel) | Ważna |
|---|---|---|---|---|---|
| 1 | `d0-20261206-063103`, `d0-wl-20261206-063112` | `ok,error:0` | 1 | `set` / 0 | tak |
| 2 | `d1000-20261206-063155`, `d1000-wl-20261206-063202` | `ok,error:0` | 1009 | `set` / 1007 | tak |
| 3 | `d5000-20261206-063251`, `d5000-wl-20261206-063258` | `ok,error:0` | 5016 | `set` / 5008 | tak |
| 4 | `nic-20261206-063337`, `nic-wl-20261206-063339` | `null,error:0` | 1017 | `withheld` / 1014 | nie (kryt. 6) |
| 5 | `d120k-20261206-063422`, `d120k-wl-20261206-063424` | `null,error:1460` | **30015** | `set_failed` / 120005 | nie (kryt. 6) |
| 6 | `d120k-abc-20261206-071442`, `d120k-abc-wl-20261206-071444` | `null,error:1460` | **30002** | `set_failed` / 120015 | tak |
| 7 | `tekst-h1-20261206-064214`, `tekst-h1-wl-20261206-064216` | `-` | `-` | `render_request format=text` → `set` / 2006 | tak |

Próba 7 (sonda bez `--render-synthetic`): `publish` z `text=delayed`,
`synthetic=set`, `text_published=false`; sonda `text=true`,
`render_requests=0`. Właściciel otrzymał `render_request format=text` przy
`t=0.248`, 0,215 s po publikacji (`t=0.033`).

Próba 6 (kopiowanie `abc` w czasie oczekiwania sondy): Notatnik reagował
normalnie (zaznaczenie widoczne od razu, bez zawieszenia, bez komunikatu
o błędzie). W dzienniku sondy brak zdarzenia po `abc`; u właściciela brak
`clipboard_emptied`; numer sekwencji 1032 bez zmian aż do zakończenia
właściciela. Wklejenie `Ctrl+V` po zatrzymaniu sondy wkleiło tekst testowy
właściciela, nie `abc`.

Żaden właściciel nie zapisał wiersza `cleanup`. W próbach 1–3 (format
syntetyczny dostarczony) po zakończeniu właściciela sonda nie zarejestrowała
zdarzenia. W próbach 4, 5 i 6 (format niedostarczony) przy zakończeniu
właściciela pojawiło się jedno zdarzenie: `seq` +1, `text=true`,
`synthetic_fmt=absent` (np. próba 4: sonda `t=17.440`; właściciel
`render_all_request` `t=15.030`, przesunięcie zegarów 2,407 s).

### Wniosek

Windows przerywa oczekiwanie na opóźnione dane po około **30 s** (dwa
pomiary: 30 015 i 30 002 ms) z kodem **1460** (`ERROR_TIMEOUT`); odpowiedź
właściciela po tym czasie się nie zapisuje (`set_failed`). Do 5 s wołający
czeka całe opóźnienie (różnica wobec czasu właściciela do 8 ms). Przez czas
oczekiwania wołający trzyma schowek otwarty: kopiowanie w Notatniku nie
zmieniło schowka i nie zostało później dokończone, a Notatnik nie
poinformował o niepowodzeniu. Odpowiedź bez danych daje `null` z kodem
błędu `0`. Przy włączonej historii `Win+V` inny składnik systemu poprosił
o opóźniony tekst około 0,2 s po publikacji.

### Luki protokołu (do poprawy przed kolejnym wykonaniem)

- **Sprzątanie właściciela nie działa.** Wiersz `cleanup` nie pojawił się
  w żadnej próbie: przy zamykaniu okna `render_all_request` przychodzi
  wcześniej, a w `OnHandleDestroyed` okno nie jest już właścicielem
  schowka. Tekst testowy zostaje w schowku po próbie. Protokół zakładał
  zdarzenie po sprzątaniu.
- **Zdarzenie przy zakończeniu właściciela z niedostarczonym formatem** nie
  jest wśród wyjątków kryterium 6, więc unieważnia próby 4 i 5 (w próbie 6
  zaliczone jako zdarzenie zamiast nieobecnego zdarzenia po sprzątaniu).
  Jest powtarzalne — powtórzenie prób tego nie zmieni.

**Stan luk (po wykonaniu):** obie poprawiono w protokole i we właścicielu
(`owner_version=0.2`): sprzątanie przeniesiono przed zamykanie okna, a
zdarzenie przy zakończeniu właściciela bez sprzątania dodano jako wyjątek 2
kryterium 6. Według tego wyjątku zdarzenia z prób 4 i 5 są oczekiwane.
Ocena powyżej zostaje bez zmian, bo poprawiony protokół wymaga też nowego
właściciela (`owner_version=0.2`, wiersz `cleanup`), którego w tym wykonaniu
nie było.

**Sprawdzenie poprawki (06.12.2026, `owner_version=0.2`):** powtórzono
próby 1 (`d0-20261206-072526`, `d0-wl-20261206-072528`) i 4
(`nic-20261206-072603`, `nic-wl-20261206-072605`). Obie ważne według
poprawionego protokołu. U właściciela kolejno `clipboard_emptied`,
`cleanup emptied_own_data=true still_owner=true open=ok`,
`render_all_request`, `owner_summary`, `owner_stop`, `EXIT=0`. W sondzie
przy zakończeniu właściciela dokładnie jedno zdarzenie: `seq` +1,
`text=false`, `synthetic_fmt=absent` (wyjątek 1); w próbie 4 nie ma już
zdarzenia z `text=true` z pierwszego wykonania. Pozostałe wartości jak
wcześniej (`render_wait_ms` 2 i 1012, `synthetic_render=null,error:0` w
próbie 4). Prób 2, 3, 5, 6 i 7 poprawionym właścicielem nie powtarzano.

### Ograniczenia dowodowe

- To, że prośbę o tekst w próbie 7 wysłała usługa historii `Win+V`, jest
  hipotezą; kod wyklucza tylko sondę. Bez próby `tekst-h0` nie ma porównania.
- Przypisanie zdarzenia przy zakończeniu właściciela usunięciu
  niedostarczonego formatu przez Windows jest hipotezą opartą na czasach.
- Czy Notatnik w ogóle próbował otworzyć schowek, czy ponawiał próby —
  nieustalone; wiadomo tylko, że schowek się nie zmienił.
- Granica 30 s zmierzona dwa razy na jednym komputerze i jednej kompilacji;
  pozostałe warianty wykonano po razie.
- Zmiany schowka między próbami (np. `seq` 1010→1026 między próbą 7 a 6)
  nie są rejestrowane ani przypisane.

---

## S9 — zdarzenia sesji i zasilania (06.12.2026)

**Ocena: PASS z zastrzeżeniem** — kroki 1–5 wykonane; kryterium narzędzi
nr 3 spełnione; przy wylogowaniu dziennik nie ma `probe_summary` ani
`probe_stop` (ograniczenie sondy, opis niżej).

Środowisko jak w S8: Windows 11 Home 10.0.26300.9974, x64, historia `Win+V`
włączona, `probe_version=0.2`, `owner_version=0.2`; uśpienie S3 dostępne
(`powercfg /a`).

**Odstępstwa od protokołu:**

- Sondę i właściciela uruchamiał Claude (karty panelu Terminal, sonda
  zatrzymywana wysłanym `Ctrl+C`); blokowanie, usypianie, przełączanie konta
  i wylogowanie wykonała osoba testująca.
- W kroku 5 sondę uruchomiono przez WMI (`Win32_Process.Create`, proces
  nadrzędny `WmiPrvSE`), w osobnym oknie PowerShella, żeby nie była procesem
  potomnym aplikacji Claude zamykanej przy wylogowaniu.

### Fakty z dzienników

Każdy krok ma osobny dziennik `s09-<krok>-…`; `elevated=false`,
`own_session_known=true`, `failed_opens=0`, `other_session_events_ignored=0`
we wszystkich krokach.

| Krok | Dziennik | Wiersze sesji i zasilania (`t=` sondy) | Zmiany schowka |
|---|---|---|---|
| 1 `Win+L`, 10 s | `s09-1-blokada-20261206-073048` | `lock` 67.673, `unlock` 82.965 | brak |
| 2 `Win+L` przy publikacjach | `s09-2-blokada-publ-20261206-073230` (+ `-wl-20261206-073349`) | `lock` 82.162, `unlock` 106.893 | 18, w tym 3 z `gate=locked` |
| 3 uśpienie | `s09-3-uspienie-20261206-073454` | `lock` 148.303, `power suspend` 148.582, `resume_automatic` 176.061, `resume_suspend` 176.244, `unlock` 180.698 | 1 obce (niżej) |
| 4 przełączenie konta | `s09-4-przelaczenie-20261206-073904` | `lock` 43.523, `console_disconnect` 53.859, `console_connect` 78.683, `unlock` 78.807 | brak |
| 5 wylogowanie | `s09-5-wylogowanie-20261206-074048` | `query_end_session logoff=true` 76.926, `end_session ending=true logoff=true` 77.022, `listener_removed` 77.669 | brak |

Wszystkie wiersze `session` mają `own_session_verified=true`; bramka sondy
przełącza się na `locked` przy `lock` i na `open` przy `unlock`.

**Krok 2.** Właściciel `--count 20 --interval-ms 2000 --vary`: 18 publikacji
z `open=ok`, 2 z `open=failed`, `EXIT=3`. Sonda: 18 zdarzeń, `seq_before`
zgodne z 18 wartościami `seq` właściciela; 3 zdarzenia w czasie blokady mają
`gate=locked` i **nie mają** pól `text`, `open` ani formatów
(`gated_updates=3`). Zegary zestawione przez publikację 1 (`seq=1054`:
właściciel `t=0.030`, sonda `t=79.017`): blokada ≈ 3,2 s po starcie
właściciela. Publikacje 3 i 4 (≈ 4–19 s) nie otworzyły schowka po 400
próbach: `open_error=5`, `open_time=5to30s`. Publikacje 5–7 (22–26 s, ekran
nadal zablokowany) i późniejsze — `open=ok`.

**Krok 3.** Przed uśpieniem (`t=72.560`) jedno zdarzenie z `text=false` i
wszystkimi formatami `absent` (opróżnienie schowka). Według osoby
testującej w tym czasie usuwała z historii `Win+V` kafelki z tekstem
testowym z S8; usunięcie kafelka bieżącej zawartości schowka jest
prawdopodobną przyczyną (nie zweryfikowano osobną próbą). Zdarzenie nie
wynika z działania narzędzi.
Windows sam zablokował sesję przed uśpieniem (`lock` 0,3 s przed `suspend`).

**Krok 5.** Brak wierszy `probe_summary` i `probe_stop`. W kodzie sondy
podsumowanie zapisuje wyłącznie `Stop()`, wywoływane po `Ctrl+C`; przy
wylogowaniu okno zostało zniszczone (`listener_removed`), a proces
zakończony, zanim `Main` zapisał `probe_stop`.

### Wniosek

Sonda otrzymuje wszystkie badane zdarzenia własnej sesji: blokadę,
odblokowanie, uśpienie i wybudzenie (dwa wiersze `resume_…`), odłączenie i
podłączenie konsoli przy przełączeniu konta oraz `query_end_session` i
`end_session` przy wylogowaniu. Podczas blokady nie odczytuje schowka.
Zaraz po zablokowaniu ekranu schowek był przez około 15 s niedostępny dla
innych programów (kod 5), potem — mimo trwającej blokady — znowu dostępny.

### Ograniczenia dowodowe

- Kto trzymał schowek przez ~15 s po zablokowaniu, nie wiadomo (hipoteza:
  przełączanie na ekran blokady). Obserwacja z jednej blokady.
- `other_session_events_ignored=0` w kroku 4 wynika z rejestracji
  `NOTIFY_FOR_THIS_SESSION`: zdarzenia innych sesji w ogóle nie docierają,
  więc licznik nie sprawdza filtra sesji.
- Przy wylogowaniu sonda `0.2` nie zapisywała podsumowania (ograniczenie
  narzędzia). Poprawione w `probe_version=0.3`, patrz niżej.
- Wartości `t=` po wybudzeniu: czy zegar sondy liczy czas uśpienia, nie
  sprawdzano.
- Każdy krok wykonano raz.

**Sprawdzenie poprawki (06.12.2026, `probe_version=0.3`):** powtórzono
krok 5 (`s09-5-wylogowanie-20261206-081240`, sonda uruchomiona przez WMI).
Kolejno: `query_end_session logoff=true` 9.997, `end_session ending=true
logoff=true` 10.008, `probe_summary` 10.011, `probe_stop reason=end_session`
10.011, `listener_removed` 10.019. Dziennik zamknięty; po zalogowaniu żaden
program testowy nie działał.

---

## S11 — historia i synchronizacja Windows (06.12.2026)

**Ocena: PASS** — dwie konfiguracje (historia włączona, historia
wyłączona); trzecia (historia i synchronizacja) nie wykonana, bo
synchronizacja nie jest używana (`EnableCloudClipboard` nieustawione), a
protokół każe jej nie włączać specjalnie do testu.

Środowisko jak w S8/S9; `probe_version=0.3`, `owner_version=0.2`.
Historię wyłączyła osoba testująca w Ustawieniach
(`EnableClipboardHistory` 1 → 0, sprawdzone w rejestrze).

**Odstępstwa od protokołu:**

- Polecenia uruchamiał Claude (karty panelu Terminal, skrypt z listą
  poleceń); jeden dziennik sondy na konfigurację, osobny dziennik dla każdego
  uruchomienia właściciela.
- **Dodatek:** w każdej konfiguracji piąte polecenie z opóźnionym tekstem
  (`--delay-text-ms 2000 --stay-seconds 15`). Polecenia z S1 i S5 nie używają
  opóźnionego renderowania, więc same nie mogą wywołać `render_request`, które
  protokół każe porównywać. Dodatek odpowiada też pominiętej w S8 próbie 7 z
  historią wyłączoną (`tekst-h0`).
- Historii `Win+V` nie oglądano.

### Fakty z dzienników

Dzienniki sondy: `s11-h1-20261206-081611` (historia włączona),
`s11-h0-20261206-082049` (wyłączona); właściciel: `s11-<konf>-wl-<polecenie>-…`.
W obu: dziennik zamknięty, `failed_opens=0`, `reentries=0`, sonda
`render_requests=0`; każdy właściciel `open=ok`, `EXIT=0`.

| Polecenie | Historia włączona: `seq`, zdarzenia | Historia wyłączona: `seq`, zdarzenia |
|---|---|---|
| S1 (bez opcji) | 6 (od 0), 1 | 42 (od 36), 1 |
| `--exclude-monitor` | 13, 1 | 49, 1 |
| `--history 0` | 20, 1 | 56, 1 |
| `--history 1` | 27, 1 | 63, 1 |
| dodatek: opóźniony tekst | 33, 1 + 1 po sprzątaniu | 69, 1 + 1 po sprzątaniu |
| `render_request format=text` (dodatek) | **1**, 0,22 s po publikacji | **0** |

W obu konfiguracjach: jedna zmiana schowka na jedną publikację; numer
sekwencji rośnie o 7 przy zwykłej publikacji i o 6 przy opóźnionym tekście;
`exclude_monitor`, `history_fmt` i `history_val` (`0`, `1`) odczytane tak
samo; przy opóźnionym tekście sonda widzi `text=true`.

### Wniosek

Ustawienie historii nie zmienia liczby zdarzeń, przyrostu numerów sekwencji
ani tego, co odczytuje sonda. Zmienia jedno: przy włączonej historii inny
składnik systemu prosi o opóźniony tekst około 0,2 s po publikacji (tak samo
w S8, próba 7); przy wyłączonej nikt o niego nie prosi.

### Ograniczenia dowodowe

- Zależność prośby o tekst od ustawienia historii wskazuje na usługę historii
  schowka, ale jej nie dowodzi (nie identyfikowano procesu — sonda tego z
  założenia nie robi).
- Każde polecenie wykonano raz w każdej konfiguracji; konfiguracji z
  synchronizacją nie badano.

---

## S12 — uprawnienia (06.12.2026)

**Ocena: PASS** — dotyczy wykonań S8, S9 i S11 z 06.12.2026 (wcześniejsze
scenariusze mają własne zapisy `elevated=false` w swoich wpisach).

### Fakty

- Wszystkie 17 dzienników sondy z S8, S9 i S11 (14 z `probe_version=0.2`,
  3 z `0.3`) ma w `probe_start` `elevated=false`.
- Narzędzia kompilowano `build.cmd` kompilatorem wbudowanym w Windows
  (.NET Framework 4.x), z konta zwykłego użytkownika; niczego nie
  instalowano ani nie pobierano.
- Wszystkie polecenia uruchamiano z konta zwykłego użytkownika: w kartach
  panelu Terminal aplikacji Claude albo (S9, krok 5) przez WMI w osobnym
  oknie PowerShella tego samego użytkownika.

### Obserwacje osoby testującej

- W czasie testów (ok. 6:24–8:21) nie pojawiło się żadne okno UAC — według
  osoby testującej.

### Ograniczenia dowodowe

- Brak okna UAC opiera się na obserwacji osoby testującej; dzienniki go nie
  rejestrują (`elevated=false` dotyczy tylko uruchomionej sondy).
- Uprawnień właściciela i blokady nie zapisuje się w ich dziennikach; wszystkie
  uruchamiano z tego samego, zwykłego konta co sondę.
