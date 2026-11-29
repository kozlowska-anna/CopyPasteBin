# Publikacja CopyPasteBin na PPA

Ta procedura opisuje rzeczywisty workflow CopyPasteBin, a nie ogólny poradnik
Launchpada. Źródłami prawdy są bieżący kod pakowania, testy pakowania oraz
raporty `docs/RELEASE_TESTS_*.md`. Jeżeli procedura i kod się rozchodzą,
zatrzymaj się, przedstaw różnicę i zaproponuj aktualizację dokumentacji.

## Granice odpowiedzialności

- Umiejętność nie daje zgody na podpisanie, upload, merge, push, instalację ani
  publikację wydania. Uzyskaj osobną, wyraźną zgodę bezpośrednio przed każdą
  zewnętrzną zmianą stanu.
- Agent przygotowuje i kontroluje źródła oraz artefakty, uruchamia podpisywanie
  po zgodzie i sprawdza wynik. Właścicielka wpisuje hasło wyłącznie w systemowym
  oknie GPG/pinentry i wykonuje polecenia wymagające `sudo` na komputerze
  testowym.
- Nie zapisuj ani nie wypisuj haseł, PIN-ów, kluczy prywatnych, tokenów lub
  prywatnej konfiguracji GPG. Nie używaj hasła w argv, stdin, czacie ani pliku.
- Nie instaluj brakujących narzędzi i nie obchodź braku klucza, pinentry lub
  uprawnień. Nie używaj `--force` przy `dput`.
- Nie mieszaj instalacji PPA/DEB z instalacją użytkownika z tar.gz. Wszystkie
  trzy pakiety systemowe muszą pochodzić z jednego kanału i mieć dokładnie tę
  samą wersję.
- Testy używają wyłącznie danych syntetycznych. Nie odczytuj schowka, historii,
  reguł, wykluczeń ani innych prywatnych danych.

## Źródła projektu, które trzeba przeczytać

Przed działaniem przeczytaj aktualne wersje:

- `debian/README.source`;
- `debian/changelog`;
- `packaging/deb/build-source-package.sh`;
- `packaging/deb/build-deb.sh`;
- `tests/unit/test_deb_packaging.py`;
- najnowszy pasujący `docs/RELEASE_TESTS_*.md` i jego wersję angielską.

Skrypty celowo tylko budują lokalne artefakty. Nie wybierają PPA, nie podpisują
i nie wysyłają pakietów.

## 1. Warunki rozpoczęcia

Rozpocznij dopiero, gdy właścicielka zatwierdziła przygotowanie konkretnego
kandydata i wiadomo:

- z jakiego commita lub gałęzi ma pochodzić;
- jaka jest wersja aplikacji i wersja Debiana;
- czy celem jest PPA testowe, czy stabilne;
- jaki jest wspierany codename Ubuntu zapisany w `debian/changelog`;
- jaki zakres testów LIVE będzie wymagany.

Pracuj w czystym, właściwym worktree. Najpierw wykonaj:

```bash
pwd
git status --short --branch
git rev-parse --show-toplevel
git rev-parse HEAD
git remote -v
git log -5 --oneline --decorate
```

Jeżeli worktree zawiera nieoczekiwane lub cudze zmiany, nie przygotowuj z niego
wydania. Nie przełączaj ani nie porządkuj takiej gałęzi; użyj osobnego worktree
po ustaleniu właściwej podstawy.

Przed pushem lub uploadem pobierz stan zdalny i potwierdź oczekiwaną relację
historii. Nie wykonuj merge ani rebase bez osobnej zgody.

## 2. Wersjonowanie

Aktualny schemat:

- aplikacja/upstream: `X.Y.Z`;
- kandydat testowego PPA: `X.Y.Z-1~testN`;
- stabilne PPA: `X.Y.Z-1`.

`~testN` sortuje się przed stabilnym `-1`. Numer `testN` można zwiększyć tylko
wtedy, gdy archiwum upstream `copypastebin_X.Y.Z.orig.tar.gz` pozostaje
bajtowo identyczne. Obecny builder eksportuje `HEAD` do tego archiwum, dlatego
zmiana kodu lub innych plików upstream po opublikowaniu kandydata zwykle wymaga
nowej wersji upstream, np. przejścia z `1.2.3` na `1.2.4`, a nie ponownego
użycia `1.2.3-1~test2`.

Launchpad traktuje nazwę i zawartość `.orig.tar.gz` jako niezmienną w obrębie
danego archiwum. Nie usuwaj starego uploadu i nie używaj `--force`, aby obejść
konflikt. Jeżeli zmieniło się wyłącznie `debian/`, możliwość ponownego użycia
starego orig wymaga osobnego, jawnie zweryfikowanego workflow quilt; obecne
skrypty go nie automatyzują, więc nie improwizuj.

Zaktualizuj wszystkie bieżące miejsca wersjonowane i odpowiadające im testy.
Lista zależy od wersji repozytorium; zwykle obejmuje:

- `CHANGELOG.md`, `CHANGELOG.en.md`;
- `debian/changelog`, `debian/README.source`, `debian/cpb.1`, `debian/rules`;
- `pyproject.toml`, `src/copypastebin/__init__.py`;
- `gnome-extension/.../about.js`;
- `packaging/build-offline-bundle.sh`;
- `packaging/deb/build-source-package.sh` i AppStream metainfo;
- `packaging/offline/README-INSTALL.txt`;
- testy migracji, pakowania i instalatora.

Nie zmieniaj historycznych raportów testowych tak, jakby dotyczyły nowego
kandydata. Wyszukaj stare i nowe oznaczenia przez `rg`, a każde trafienie oceń
według kontekstu.

Data w `debian/changelog` nie może wyprzedzać czasu commita. Przyszły znacznik
czasu zaburzał reprodukowalność pakietów. Użyj rzeczywistej, już osiągniętej
godziny.

## 3. Commit przed testami reprodukowalności

`build-source-package.sh` celowo eksportuje zatwierdzony `HEAD`, a katalog
`debian/` bierze z worktree. Nieuruchamianie go z brudnymi zmianami wersji jest
ważnym wymaganiem, nie kosmetyką. Brudny worktree może połączyć stare źródła z
nowym pakowaniem i dać mylące błędy.

Po kontroli diffu utwórz mały lokalny commit wersjonujący:

```bash
git diff --check
git diff --stat
git diff --name-only
git add <wyłącznie-zatwierdzone-pliki-wersji>
git diff --cached --check
git commit -m "Prepare X.Y.Z test PPA candidate"
```

Nie pushuj go bez zgody. Po commicie ponownie sprawdź `git status` i `HEAD`.

## 4. Testy i kontrola publicznej zawartości

Uruchom pełne testy z katalogu głównego repozytorium:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src \
  python3 -m unittest discover -s tests -q
PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest discover -s tests/website -q
git diff --check
```

Nie uznawaj błędu środowiskowego za PASS. Zapisz jego dokładny zakres i, gdy
to możliwe, porównaj z tą samą próbą na bazowym commicie.

Przejrzyj cały zakres publikowany, nie tylko ostatni plik:

```bash
git status --short --branch
git diff --stat <zdalna-podstawa>..HEAD
git diff --name-only <zdalna-podstawa>..HEAD
git diff --check <zdalna-podstawa>..HEAD
```

Sprawdź, czy nie ma sekretów, prywatnych ścieżek i konfiguracji, plików audio,
modeli, wyników prywatnych, lokalnych artefaktów, kluczy ani przypadkowych
plików binarnych. Trafienia syntetycznych sekretów w testach oceń ręcznie;
sam skaner tekstowy nie rozstrzyga bezpieczeństwa.

## 5. Budowa i reprodukowalność

Użyj wąskich katalogów tymczasowych. Nie zapisuj artefaktów w katalogu
domowym ani w repozytorium:

```bash
CPB_SOURCE_ONE="$(mktemp -d /tmp/cpb-source-one.XXXXXX)"
CPB_SOURCE_TWO="$(mktemp -d /tmp/cpb-source-two.XXXXXX)"
CPB_BINARY_ONE="$(mktemp -d /tmp/cpb-binary-one.XXXXXX)"
CPB_BINARY_TWO="$(mktemp -d /tmp/cpb-binary-two.XXXXXX)"

CPB_DEB_SOURCE_DIST_DIR="$CPB_SOURCE_ONE" \
  ./packaging/deb/build-source-package.sh
CPB_DEB_SOURCE_DIST_DIR="$CPB_SOURCE_TWO" \
  ./packaging/deb/build-source-package.sh

CPB_DEB_DIST_DIR="$CPB_BINARY_ONE" ./packaging/deb/build-deb.sh
CPB_DEB_DIST_DIR="$CPB_BINARY_TWO" ./packaging/deb/build-deb.sh
```

Porównaj pary artefaktów przez `cmp` oraz zapisz `sha256sum`. Oczekiwane są:

- `copypastebin_X.Y.Z.orig.tar.gz`;
- `copypastebin_X.Y.Z-1~testN.debian.tar.xz`;
- `copypastebin_X.Y.Z-1~testN.dsc`;
- trzy pakiety `*_X.Y.Z-1~testN_all.deb`.

Sprawdź pola każdego DEB przez `dpkg-deb -f ... Package Version Architecture`
i potwierdź, że wszystkie trzy mają tę samą wersję oraz `Architecture: all`.
Testy `test_deb_packaging`, `test_offline_installer` i
`test_installation_migrations` są minimalnym obowiązkowym podzbiorem, ale nie
zastępują pełnego zestawu.

## 6. Sprawdzenie wolnej wersji w Launchpadzie

Przed podpisaniem sprawdź oficjalne API wybranego PPA. Publiczne endpointy:

- testowe: `https://api.launchpad.net/1.0/~annakozlowska/+archive/ubuntu/copypastebin-test`;
- stabilne: `https://api.launchpad.net/1.0/~annakozlowska/+archive/ubuntu/copypastebin`.

Przykład tylko do odczytu:

```bash
curl -fsS '<URL_ARCHIWUM>?ws.op=getPublishedSources&source_name=copypastebin&exact_match=true' \
  | jq -r '.entries[] | [.source_package_version, .status, (.date_published // "-")] | @tsv'
```

Jeżeli `jq` nie jest dostępny, nie instaluj go tylko dla tej kontroli; użyj
strony Launchpada lub odczytaj JSON dostępnym narzędziem. Jeżeli wersja była
już przyjęta albo opublikowana, nie wysyłaj jej ponownie.

## 7. Przygotowanie podpisywanego zestawu

Builder daje trzy niepodpisane, tylko-do-odczytu artefakty. Pracuj na kopii:

```bash
CPB_UPLOAD_DIR="$(mktemp -d /tmp/cpb-X.Y.Z-upload.XXXXXX)"
cp "$CPB_SOURCE_ONE/copypastebin_X.Y.Z.orig.tar.gz" \
   "$CPB_SOURCE_ONE/copypastebin_X.Y.Z-1~testN.debian.tar.xz" \
   "$CPB_SOURCE_ONE/copypastebin_X.Y.Z-1~testN.dsc" \
   "$CPB_UPLOAD_DIR/"
chmod 0644 \
  "$CPB_UPLOAD_DIR/copypastebin_X.Y.Z.orig.tar.gz" \
  "$CPB_UPLOAD_DIR/copypastebin_X.Y.Z-1~testN.debian.tar.xz" \
  "$CPB_UPLOAD_DIR/copypastebin_X.Y.Z-1~testN.dsc"
dpkg-source -x \
  "$CPB_UPLOAD_DIR/copypastebin_X.Y.Z-1~testN.dsc" \
  "$CPB_UPLOAD_DIR/copypastebin-X.Y.Z"
```

Zastąp symbole rzeczywistą wersją; nie wklejaj poleceń z dosłownym `X.Y.Z`.
Zmiana praw dotyczy wyłącznie kopii w nowym katalogu tymczasowym. Nie zmieniaj
oryginalnych artefaktów `0444`.

## 8. Podpisanie: moment interwencji właścicielki

Przed uruchomieniem podpisu uzyskaj wyraźną zgodę. Ustal pełny publiczny
fingerprint klucza wydawniczego „CopyPasteBin Release” w aktualnym,
zatwierdzonym kontekście GPG:

```bash
gpg --list-secret-keys --with-fingerprint 'CopyPasteBin Release'
```

Fingerprint nie jest hasłem, ale nie zapisuj lokalnej ścieżki keyringu ani
konfiguracji GPG w repozytorium. Użyj pełnego fingerprintu; długi key ID
wywołuje ostrzeżenie i nie jest preferowany.

W katalogu wyekstrahowanego źródła uruchom:

```bash
cd "$CPB_UPLOAD_DIR/copypastebin-X.Y.Z"
dpkg-buildpackage -S -sa -kFULL_PUBLIC_FINGERPRINT
```

Właścicielka wpisuje hasło wyłącznie w otwartym przez GPG oknie pinentry.
Agent nie prosi o hasło i go nie przepisuje. Jeżeli właścicielka prosi o
„wyświetlenie okna jak zwykle”, agent ma uruchomić powyższe polecenie w
zatwierdzonym kontekście GPG, a nie odsyłać ją automatycznie do ręcznego
odtwarzania całej procedury.

Jeżeli GPG zgłasza `No secret key`:

1. sprawdź publiczne metadane dostępnych kluczy;
2. podaj pełny fingerprint przez `-k`;
3. jeżeli agent działa poza keyringiem właścicielki, poproś o zgodę na użycie
   właściwego lokalnego kontekstu tylko dla tego procesu albo poproś
   właścicielkę o wykonanie dokładnie powyższego polecenia;
4. nie kopiuj kluczy, nie zmieniaj uprawnień i nie instaluj narzędzi.

`debsign` nie jest wymagany. Jeżeli go nie ma, nie instaluj go — sprawdzoną
ścieżką jest podpis w `dpkg-buildpackage`. Sukces tworzy i podpisuje `.dsc`,
`_source.buildinfo` oraz `_source.changes`.

## 9. Kontrola podpisów i próba bez wysyłania

W katalogu nadrzędnym zestawu wykonaj:

```bash
gpg --verify copypastebin_X.Y.Z-1~testN.dsc
gpg --verify copypastebin_X.Y.Z-1~testN_source.buildinfo
gpg --verify copypastebin_X.Y.Z-1~testN_source.changes
dput --check-only ppa:annakozlowska/copypastebin-test \
  copypastebin_X.Y.Z-1~testN_source.changes
```

Dla stabilnego PPA zamień cel na `ppa:annakozlowska/copypastebin` i użyj
stabilnej wersji `X.Y.Z-1`. Wszystkie podpisy muszą być `Good signature`, a
`dput --check-only` musi zakończyć się powodzeniem. Ostrzeżenie, że pełny
zestaw zawiera `.orig.tar.gz`, jest oczekiwane przy pierwszym pełnym uploadzie
nowej wersji upstream; nie ignoruj innych ostrzeżeń bez analizy.

Przed uploadem zapisz `sha256sum` wszystkich pięciu plików zestawu i przez
`cmp` potwierdź, że jego `.orig.tar.gz` jest identyczny z reprodukowalnym orig
z `$CPB_SOURCE_ONE`. Hashy zestawu podpisanego nie zastępuj hashami wcześniejszej
kopii roboczej.

## 10. Właściwy upload

Poproś o osobne, jednoznaczne zatwierdzenie po pokazaniu wyników testów,
hashy, podpisów, celu i wersji. Dopiero potem:

```bash
dput ppa:annakozlowska/copypastebin-test \
  copypastebin_X.Y.Z-1~testN_source.changes
```

Stabilne PPA:

```bash
dput ppa:annakozlowska/copypastebin \
  copypastebin_X.Y.Z-1_source.changes
```

Nie używaj `--force`. `Successfully uploaded packages` potwierdza transfer,
ale jeszcze nie akceptację, zbudowanie ani publikację.

## 11. Launchpad i dostępność przez APT

Po uploadzie rozróżnij cztery stany:

1. transfer FTP zakończony;
2. źródło zaakceptowane przez Launchpad;
3. źródło i trzy binaria zbudowane oraz `Published`;
4. wersja widoczna jako kandydat po odświeżeniu APT.

Brak wpisu w API bezpośrednio po uploadzie jest normalny. Nie wysyłaj ponownie
na ślepo. Sprawdź stronę PPA, wiadomość akceptacyjną i endpoint
`getPublishedSources`. Wiadomość „accepted” nie oznacza jeszcze `Published`.

Gdy Launchpad pokazuje zakończone budowy i `Published`, właścicielka wykonuje
na komputerze testowym:

```bash
sudo apt update
apt-cache policy \
  copypastebin \
  copypastebin-backend \
  gnome-shell-extension-copypastebin
apt-get -s install --only-upgrade \
  copypastebin \
  copypastebin-backend \
  gnome-shell-extension-copypastebin
```

Symulacja musi wskazywać dokładnie trzy zgodne pakiety CPB, bez nieoczekiwanych
instalacji lub usunięć. Rzeczywistą instalację z `sudo apt install` wykonuje
właścicielka dopiero po ocenie symulacji.

Po instalacji właścicielka przekazuje wyniki:

```bash
dpkg-query -W -f='${Package}\t${Version}\n' \
  copypastebin \
  copypastebin-backend \
  gnome-shell-extension-copypastebin
cpb bridge capabilities
gnome-extensions info copypastebin@kozlowska-anna.github.io
```

Jeżeli zmienił się kod rozszerzenia GNOME, pełne wylogowanie i ponowne
zalogowanie jest częścią testu. Samo disable/enable nie potwierdziło
wiarygodnie załadowania nowego kodu w teście 1.2.3.

## 12. Testowe a stabilne PPA

Testowe PPA służy kandydatom `~testN` i testom LIVE. Stabilne PPA służy tylko
zaakceptowanemu wydaniu `X.Y.Z-1`.

Przed promocją do stabilnego PPA:

- zamroź kod produktu;
- zapisz test LIVE i jego granice w dwujęzycznym raporcie wydania;
- upewnij się, że finalny payload produktu jest zgodny z testowanym;
- zmień wersję Debiana z `~testN` na `-1` i przygotuj finalny wpis changeloga;
- uruchom ponownie pełne testy i budowy reprodukowalne;
- podpisz i sprawdź nowy stabilny zestaw tą samą procedurą;
- uzyskaj osobną zgodę na upload do stabilnego PPA.

Zmiana kodu wykonywalnego po teście LIVE unieważnia promocję. Nadaj nową
wersję upstream i wróć do testowego PPA. Zmiany wyłącznie dokumentacyjne są
dopuszczalne dopiero po porównaniu payloadu i jawnym zapisaniu różnicy.

Po publikacji stabilnej wersji `apt-cache policy` powinien pokazać ją jako
zainstalowaną i kandydującą ze stabilnego PPA. Usunięcie testowego PPA z
komputera testowego jest osobną, wykonywaną przez właścicielkę decyzją.

## 13. Bezpieczne wznowienie

Po przerwaniu procedury najpierw ustal:

- repozytorium, gałąź, `HEAD` i czystość worktree;
- wersję z `debian/changelog`;
- czy commit jest na zdalnej gałęzi;
- jakie artefakty istnieją i z jakiego commita pochodzą;
- czy `.changes`, `.dsc` i `.buildinfo` mają poprawne podpisy;
- czy Launchpad już przyjął lub opublikował tę wersję.

Jeżeli upload mógł się zakończyć, sprawdź Launchpad przed ponowieniem. Gdy
pochodzenie katalogu tymczasowego jest niepewne, odbuduj artefakty z czystego,
zatwierdzonego commita zamiast ufać nazwom plików.

## 14. Znane problemy i sprawdzone rozwiązania

- **Builder łączy stare źródło z nowym pakowaniem:** zmiany wersji nie były w
  `HEAD`. Zacommituj kontrolowaną zmianę i powtórz testy.
- **Pakiety nie są reprodukowalne:** sprawdź, czy data `debian/changelog` nie
  wyprzedza commita oraz czy worktree jest czysty.
- **Launchpad odrzuca inne bajty istniejącego orig:** podnieś wersję upstream;
  nie wymuszaj uploadu.
- **Kopia artefaktu jest tylko do odczytu:** zmień na `0644` wyłącznie trzy
  jawnie skopiowane pliki w nowym katalogu tymczasowym.
- **Brak `debsign`:** użyj `dpkg-buildpackage -S -sa -k<pełny fingerprint>`;
  nie instaluj nowego narzędzia.
- **`No secret key`:** wybierz właściwy klucz „CopyPasteBin Release” pełnym
  fingerprintem i właściwy, zatwierdzony kontekst GPG. Nie kopiuj klucza.
- **API nie pokazuje wersji zaraz po uploadzie:** poczekaj na przetworzenie;
  sukces FTP nie oznacza publikacji.
- **APT nadal pokazuje starą wersję:** zaczekaj na `Published`, potem wykonaj
  `sudo apt update` i ponownie sprawdź `apt-cache policy`.
- **Nowe rozszerzenie nie zachowuje się jak kandydat:** wyloguj się i zaloguj;
  disable/enable może pozostawić niewiarygodny stan sesji.
- **Lintian kończy się błędem infrastrukturalnym:** opisz dokładny błąd i nie
  oznaczaj lintian jako PASS. Nie obchodź zabezpieczeń, aby uzyskać wynik.

## 15. Domknięcie i dokumentacja

Po testach zaktualizuj właściwy `docs/RELEASE_TESTS_X.Y.Z.md` i `.en.md`.
Zapisz co najmniej:

- pełny commit kandydata i commit uploadowy;
- wersję aplikacji, Debiana i rozszerzenia;
- liczbę oraz wynik testów automatycznych;
- SHA-256 lokalnych artefaktów kontrolnych;
- wynik weryfikacji podpisów i `dput --check-only`;
- stan Launchpada: accepted, build i Published jako osobne fakty;
- środowisko i dokładny zakres testu LIVE;
- różnicę między kandydatem a finalnym źródłem/payloadem;
- ograniczenia i elementy nietestowane.

Na końcu sprawdź `git diff --check`, stan Git i publiczną zawartość diffu.
GitHub Release, tag, strona internetowa i stabilne PPA są osobnymi operacjami,
każda wymagającą własnej zgody.

Jeżeli podczas kolejnego wydania pojawi się nowy powtarzalny problem lub
sprawdzone ulepszenie, zaproponuj małą aktualizację tej umiejętności. Nie
zamieniaj jednorazowej anomalii w trwałą zasadę bez potwierdzenia.

## Status dowodów

Potwierdzone praktycznie: budowa trzech pakietów i źródła, reprodukowalność,
podpis przez `dpkg-buildpackage` i pinentry, kontrola `gpg --verify`,
`dput --check-only`, upload do obu PPA, oczekiwanie na `Published`, kontrola
APT trzech zgodnych pakietów, test LIVE po przelogowaniu oraz promocja
`~testN` do `-1`.

Wymaga ponownej weryfikacji przy każdym wydaniu: aktualny codename Ubuntu,
dostępność wersji w docelowym archiwum, liczba testów, bieżący zestaw plików
wersjonowanych, stan narzędzi, dokładny zakres smoke testu i zgodność payloadu
finalnego z testowanym.

Niepotwierdzone jako obecny workflow: ponowne użycie starego orig po zmianach
wyłącznie w `debian/`, automatyczne przenoszenie binariów między PPA oraz
automatyczne podpisywanie bez udziału właścicielki. Nie stosuj tych dróg bez
osobnego projektu i weryfikacji.
