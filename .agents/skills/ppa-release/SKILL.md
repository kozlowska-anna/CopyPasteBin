---
name: ppa-release
description: Przygotuj, podpisz, opublikuj i zweryfikuj wydanie CopyPasteBin w testowym lub stabilnym PPA Launchpada. Używaj przy każdej pracy dotyczącej wersjonowania pakietów PPA, budowy źródła, GPG, dput albo promocji testowego kandydata; sama umiejętność nie stanowi zgody na publikację.
---

# CopyPasteBin PPA release

Ta umiejętność utrwala projektowy workflow CopyPasteBin: od wyboru czystego
commita, przez wersjonowanie i reprodukowalne pakiety, po ręcznie autoryzowany
podpis GPG, upload oraz test APT/LIVE.

Przed wykonaniem jakiegokolwiek kroku przeczytaj w całości
[references/procedure.md](references/procedure.md). Jest to jedyne pełne źródło
procedury; nie odtwarzaj workflow z pamięci ani z ogólnych poradników
Launchpada.

## Niezmienne granice

- Sama umiejętność nie daje zgody na podpis, upload, push, merge, instalację
  ani publikację wydania.
- Uzyskaj osobną, wyraźną zgodę bezpośrednio przed podpisaniem i ponownie przed
  każdym uploadem do testowego lub stabilnego PPA.
- Właścicielka wpisuje hasło wyłącznie w systemowym oknie GPG/pinentry i sama
  wykonuje polecenia wymagające `sudo` na komputerze testowym.
- Nie zapisuj sekretów ani prywatnej konfiguracji GPG. Nie instaluj brakujących
  narzędzi i nie obchodź braku klucza lub uprawnień.
- Nie mieszaj instalacji PPA/DEB z instalacją tar.gz i nie używaj
  `dput --force`.
- Jeżeli aktualny kod, narzędzia lub Launchpad różnią się od procedury,
  zatrzymaj się, pokaż dowody i zaproponuj małą aktualizację umiejętności.

## Źródła bieżącego stanu

Procedura jest oparta na skryptach `packaging/deb/`, testach pakowania,
`debian/changelog` i raportach `docs/RELEASE_TESTS_*.md`. Zawsze czytaj ich
aktualne wersje; zapis umiejętności nie zastępuje kontroli bieżącego commita.
