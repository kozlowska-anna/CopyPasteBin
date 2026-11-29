# Testy kandydata CopyPasteBin 1.2.4

**Polski** | [English](RELEASE_TESTS_1.2.4.en.md)

Ten dokument zapisuje przygotowanie i testy kandydata naprawczego 1.2.4.
Nie rozszerza deklarowanej kompatybilności produktu. Wcześniejszy kandydat
1.2.3 i jego szerszy test LIVE pozostają opisane w
[osobnym raporcie](RELEASE_TESTS_1.2.3.md).

## Przyczyna nowej wersji

Po teście `1.2.3-1~test1` review wskazało brak sprzątania timera aktywacji po
zakończeniu procesu edytora. Poprawka i test regresyjny znalazły się w commicie
`3c6589e91ca100cfd5d8efe715e936f85b7506b9`. Ponieważ zmienił się kod
rozszerzenia, a archiwum `copypastebin_1.2.3.orig.tar.gz` było już opublikowane
w testowym PPA, nie użyto ponownie wersji upstream 1.2.3. Kandydat otrzymał
nową wersję 1.2.4.

## Tożsamość kandydata

- commit kodu wysłanego do testowego PPA:
  `d61e6b7575893a61a4e775565f5f394fa515a61c`;
- wersja aplikacji: `1.2.4`;
- przetestowana wersja pakietów Debiana: `1.2.4-1~test1`;
- wersja rozszerzenia GNOME: `8`;
- gałąź: `codex/stability-ergonomics-m`.

## Testy automatyczne — PASS

29 listopada 2026 na Linuksie wykonano:

- 295 testów produktu, integracji, bezpieczeństwa, instalacji i pakowania;
- 26 testów statycznej strony;
- łącznie 321 z 321 testów zakończonych wynikiem PASS;
- `git diff --check` bez błędów.

Osobno powtórzono dwa testy reprodukowalności źródła i pakietów po poprawieniu
znacznika czasu `debian/changelog`; oba przeszły. Pełny zestaw uruchomiony z
zatwierdzonego commita także przeszedł bez błędów.

SHA-256 podpisanego zestawu źródłowego i lokalnych pakietów kontrolnych:

- `copypastebin_1.2.4.orig.tar.gz`:
  `4855795f876b98d43c976b36636e15b91da1f6b374033697e63c81722d1ce8bb`;
- `copypastebin_1.2.4-1~test1.debian.tar.xz`:
  `6926d128116a96bd1921288c68b3647850a8cd7b0243e9e4d797b248fdd0cb70`;
- `copypastebin-backend_1.2.4-1~test1_all.deb`:
  `f1d51789a4f5c61a30b77ec4e8c1722e92c65fda37b9b7d20573ad5ec08a0296`;
- `gnome-shell-extension-copypastebin_1.2.4-1~test1_all.deb`:
  `3ba4a26a2dbba8700f04316620b18eab60ce17b33833f656618d53621ddb8fd4`;
- `copypastebin_1.2.4-1~test1_all.deb`:
  `8f110ab09a0c10682037a11a1bccd38d8b8539f8da09c66dde76168443c201a1`.

Pakiety binarne są lokalnymi artefaktami kontrolnymi, a nie plikami pobranymi
z PPA. Podpisy `.dsc`, `.buildinfo` i `.changes` przeszły kontrolę GPG, a
podpisany zestaw źródłowy przeszedł `dput --check-only` przed uploadem.

## Test LIVE z testowego PPA — PASS

29 listopada 2026 użytkowniczka wykonała kontrolowaną aktualizację z
`1.2.3-1~test1` do `1.2.4-1~test1` na Ubuntu Resolute, GNOME Shell 50.1 i
Waylandzie. Symulacja APT wskazała aktualizację dokładnie trzech pakietów CPB,
bez nowych instalacji i usuwania pakietów.

Po instalacji i pełnym ponownym zalogowaniu potwierdzono:

- dokładnie zgodne wersje `1.2.4-1~test1` pakietów `copypastebin`,
  `copypastebin-backend` i `gnome-shell-extension-copypastebin`;
- backend zgłaszał wersję produktu `1.2.4` i protokołu `2`;
- systemowe rozszerzenie w `/usr/share/gnome-shell/extensions` miało wersję
  `8`, było włączone i miało stan `ACTIVE`;
- istniejące okno edytora było wielokrotnie skutecznie przenoszone na pierwszy
  plan bez jego zamykania;
- zamknięcie edytora i jego ponowne otwarcie również działało prawidłowo;
- oba cykle powtórzono kilkukrotnie bez zauważonej niestabilności.

Test zamyka nieblokującą uwagę review dotyczącą finalnej zmiany timera, której
nie zawierał pakiet `1.2.3-1~test1`.

## Granice dowodów

- źródło i wszystkie trzy pakiety binarne `1.2.4-1~test1` uzyskały status
  `Published` w testowym PPA;
- test LIVE 1.2.4 był skupiony na finalnej zmianie cyklu życia edytora, a nie
  na ponownym pełnym teście wszystkich funkcji 1.2.3;
- nie wykonywano pełnego testu wszystkich kategorii detekcji, anonimizacji
  obrazów, OCR, STT ani mikrofonu;
- agent nie odczytywał prawdziwej treści schowka, historii ani prywatnych
  danych;
- wyniki interakcji z GNOME są dowodem LIVE zgłoszonym przez użytkowniczkę;
- kandydat nie został jeszcze opublikowany w stabilnym PPA ani jako GitHub
  Release.
