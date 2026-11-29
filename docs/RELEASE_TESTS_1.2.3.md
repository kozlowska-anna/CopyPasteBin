# Testy kandydata CopyPasteBin 1.2.3

**Polski** | [English](RELEASE_TESTS_1.2.3.en.md)

Ten dokument zapisuje przygotowanie i testy kandydata naprawczego 1.2.3.
Nie rozszerza deklarowanej kompatybilności produktu.

## Tożsamość kandydata

- commit kodu wysłanego do testowego PPA:
  `3afcafa6d557fe2ace88b61a99a49cc4e35078a9`;
- wersja aplikacji: `1.2.3`;
- przetestowana wersja pakietów Debiana: `1.2.3-1~test1`;
- wersja rozszerzenia GNOME: `8`;
- gałąź: `codex/stability-ergonomics-m`.

Kandydat obejmuje trzy poprawki: wykrywanie adresu e-mail przed końcową
interpunkcją zdania, informowanie o globalnym wyłączeniu rozszerzeń
użytkownika przez GNOME oraz przywoływanie już otwartego edytora schowka.

## Testy automatyczne — PASS

28 listopada 2026 na Linuksie wykonano:

- 295 testów produktu, integracji, bezpieczeństwa, instalacji i pakowania;
- 26 testów statycznej strony;
- łącznie 321 z 321 testów zakończonych wynikiem PASS;
- `git diff --check` bez błędów.

Testy pakowania obejmowały paczkę offline, trzy rozdzielone pakiety DEB,
migrację instalacji oraz powtarzalną budowę źródłowego pakietu Debiana z
zatwierdzonego commita. Dwie niezależne budowy źródłowe były bajtowo
identyczne.

SHA-256 lokalnych artefaktów kontrolnych:

- `copypastebin_1.2.3.orig.tar.gz`:
  `1fc9a7e5a2d7385eb0c2044773510f45777d7cfb1ef17d6adad3156b2d0885d1`;
- `copypastebin_1.2.3-1~test1.debian.tar.xz`:
  `24baf9aa8550919528de00af6932961074c8bccbef19b10163e30aebcad28b2a`;
- `copypastebin-backend_1.2.3-1~test1_all.deb`:
  `91ae107723ff377019b6d1b10a1c90b7644b15e312a4343a0404fd4e621eedbc`;
- `gnome-shell-extension-copypastebin_1.2.3-1~test1_all.deb`:
  `e3a48ad201517410b5f972322d4ca69e21078745101b49995444e2d5e9d52894`;
- `copypastebin_1.2.3-1~test1_all.deb`:
  `99be7ed9470be4156b9f3f04b5867616bdd36e53e3accf80317ab693ce14e3c0`.

Są to lokalne artefakty kontrolne, a nie pliki pobrane z PPA. Podpisany zestaw
źródłowy przeszedł kontrolę podpisów i `dput --check-only`. Lintian zgłosił
wewnętrzny błąd sprzątania katalogu tymczasowego, dlatego jego przebieg nie
jest oznaczony jako PASS.

## Test LIVE z testowego PPA — PASS

29 listopada 2026 użytkowniczka wykonała kontrolowaną aktualizację ze
stabilnego `1.2.2-1` do `1.2.3-1~test1` na Ubuntu Resolute, GNOME Shell 50.1 i
Waylandzie. Symulacja APT wskazała aktualizację dokładnie trzech pakietów CPB,
bez nowych instalacji i usuwania innych pakietów. Po instalacji potwierdzono:

- dokładnie zgodne wersje `1.2.3-1~test1` pakietów `copypastebin`,
  `copypastebin-backend` oraz `gnome-shell-extension-copypastebin`;
- backend zgłaszał wersję produktu `1.2.3` i protokołu `2`;
- systemowe rozszerzenie w `/usr/share/gnome-shell/extensions` miało wersję
  `8`, było włączone i miało stan `ACTIVE`;
- menu działało stabilnie;
- syntetyczny adres e-mail bezpośrednio przed końcową kropką wywołał właściwy
  baner;
- po pełnym ponownym zalogowaniu istniejące okno edytora było wielokrotnie
  skutecznie przenoszone na pierwszy plan bez tworzenia drugiego okna.

Samo wyłączenie i ponowne włączenie rozszerzenia po aktualizacji nie było
wystarczającym sposobem potwierdzenia załadowania nowego kodu. Przed ponownym
zalogowaniem edytor nie przechodził na pierwszy plan, a interfejs pokazywał
sprzeczne komunikaty. Po rozpoczęciu nowej sesji GNOME ten sam test wielokrotnie
zakończył się powodzeniem. Instrukcje instalacji wymagają więc ponownego
zalogowania także po aktualizacji pakietu rozszerzenia.

## Granice dowodów

- źródło i wszystkie trzy pakiety binarne `1.2.3-1~test1` uzyskały status
  `Published` w testowym PPA;
- ostrzeżenie instalatora o `disable-user-extensions=true` ma pokrycie w
  testach automatycznych, ale nie było osobno testowane LIVE przez zmianę
  globalnego ustawienia GNOME;
- nie testowano OCR, STT, mikrofonu ani nowych środowisk graficznych;
- nie odczytywano prawdziwego schowka, historii ani prywatnych danych;
- wyniki interakcji z GNOME są dowodem LIVE zgłoszonym przez użytkowniczkę;
- kandydat nie został jeszcze opublikowany w stabilnym PPA ani jako GitHub
  Release.
