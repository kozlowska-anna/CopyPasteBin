# CopyPasteBin 1.2.3 candidate tests

[Polski](RELEASE_TESTS_1.2.3.md) | **English**

This document records preparation and testing of the 1.2.3 corrective
candidate. It does not broaden the product's declared compatibility range.

## Candidate identity

- commit uploaded to the test PPA:
  `3afcafa6d557fe2ace88b61a99a49cc4e35078a9`;
- application version: `1.2.3`;
- tested Debian package version: `1.2.3-1~test1`;
- GNOME extension version: `8`;
- branch: `codex/stability-ergonomics-m`.

The candidate contains three fixes: detecting an email address before
sentence-final punctuation, reporting GNOME's global user-extension disable
setting, and bringing an already open clipboard editor to the front.

## Automated tests — PASS

On 28 November 2026, the following were run on Linux:

- 295 product, integration, security, installation, and packaging tests;
- 26 static-site tests;
- 321 of 321 tests passed in total;
- `git diff --check` reported no errors.

Packaging coverage included the offline bundle, three split DEB packages,
installation migration, and reproducible Debian source-package builds from
the committed revision. Two independent source builds were byte-for-byte
identical.

SHA-256 of the local verification artifacts:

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

These are local verification artifacts, not files downloaded from the PPA.
The signed source set passed signature validation and `dput --check-only`.
Lintian encountered an internal temporary-directory cleanup error, so its run
is not reported as PASS.

## LIVE test from the test PPA — PASS

On 29 November 2026, the user performed a controlled upgrade from stable
`1.2.2-1` to `1.2.3-1~test1` on Ubuntu Resolute, GNOME Shell 50.1, and Wayland.
APT simulation selected exactly the three CPB packages for upgrade, with no
new package installation or removal. After installation, the following were
confirmed:

- exactly matched `1.2.3-1~test1` versions of `copypastebin`,
  `copypastebin-backend`, and `gnome-shell-extension-copypastebin`;
- the backend reported product version `1.2.3` and protocol version `2`;
- the system extension under `/usr/share/gnome-shell/extensions` reported
  version `8`, was enabled, and had state `ACTIVE`;
- the menu remained stable;
- a synthetic email address immediately before a sentence-final period
  produced the expected banner;
- after a complete logout and login, the existing editor window was repeatedly
  brought to the front without creating a second window.

Disabling and re-enabling the extension after the package upgrade was not a
sufficient way to confirm that GNOME Shell had loaded the new code. Before
logging back in, the editor did not come to the front and the interface showed
contradictory messages. After starting a new GNOME session, the same test
passed repeatedly. The installation instructions therefore require logging
back in after an extension-package update as well as after installation.

## Evidence boundaries

- the source and all three `1.2.3-1~test1` binary packages reached `Published`
  status in the test PPA;
- the installer's `disable-user-extensions=true` warning is covered by
  automated tests but was not separately LIVE-tested by changing GNOME's
  global setting;
- OCR, STT, microphone access, and new desktop environments were not tested;
- no real clipboard, history, or private data was read;
- GNOME interaction results are user-reported LIVE evidence;
- the candidate has not yet been published in the stable PPA or as a GitHub
  Release.
