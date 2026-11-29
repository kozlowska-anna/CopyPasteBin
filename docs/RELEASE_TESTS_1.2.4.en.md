# CopyPasteBin 1.2.4 release tests

[Polski](RELEASE_TESTS_1.2.4.md) | **English**

This document records preparation and testing of the 1.2.4 corrective
release. It does not broaden the product's declared compatibility range.
The earlier 1.2.3 candidate and its broader LIVE test remain documented in a
[separate report](RELEASE_TESTS_1.2.3.en.md).

## Reason for the new version

After testing `1.2.3-1~test1`, review identified that the activation timer was
not cleared after the editor process ended. Commit
`3c6589e91ca100cfd5d8efe715e936f85b7506b9` added the fix and a regression
test. Because the extension code had changed and
`copypastebin_1.2.3.orig.tar.gz` had already been published in the test PPA,
the 1.2.3 upstream version was not reused. The refreshed candidate received
version 1.2.4.

## Candidate identity

- commit uploaded to the test PPA:
  `d61e6b7575893a61a4e775565f5f394fa515a61c`;
- stable PPA source commit from final `main`:
  `be0c49c46066691d864ed98a0982509f2d17a194`;
- application version: `1.2.4`;
- tested Debian package version: `1.2.4-1~test1`;
- stable Debian package version: `1.2.4-1`;
- GNOME extension version: `8`;
- branch: `codex/stability-ergonomics-m`.

## Automated tests — PASS

On 29 November 2026, the following were run on Linux:

- 295 product, integration, security, installation, and packaging tests;
- 26 static-site tests;
- 321 of 321 tests passed in total;
- `git diff --check` reported no errors.

The two source and package reproducibility tests were also repeated after the
`debian/changelog` timestamp was corrected; both passed. The full suite then
passed from the committed revision.

SHA-256 of the signed source set and local verification packages:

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

The binary packages are local verification artifacts, not files downloaded
from the PPA. The `.dsc`, `.buildinfo`, and `.changes` signatures passed GPG
verification, and the signed source set passed `dput --check-only` before
upload.

## LIVE test from the test PPA — PASS

On 29 November 2026, the user performed a controlled upgrade from
`1.2.3-1~test1` to `1.2.4-1~test1` on Ubuntu Resolute, GNOME Shell 50.1, and
Wayland. APT simulation selected exactly the three CPB packages for upgrade,
with no new package installation or package removal.

After installation and a complete logout and login, the following were
confirmed:

- exactly matched `1.2.4-1~test1` versions of `copypastebin`,
  `copypastebin-backend`, and `gnome-shell-extension-copypastebin`;
- the backend reported product version `1.2.4` and protocol version `2`;
- the system extension under `/usr/share/gnome-shell/extensions` reported
  version `8`, was enabled, and had state `ACTIVE`;
- the existing editor window was repeatedly brought to the front without
  closing it;
- closing and reopening the editor also worked correctly;
- both cycles were repeated several times without observed instability.

This test closes the non-blocking review comment about the final activation
timer change, which was not present in package `1.2.3-1~test1`.

## Stable PPA — PASS

On 29 November 2026, the `1.2.4-1` source and all three binary packages
reached `Published` status in the stable PPA for Ubuntu Resolute. The final
source was built from `main` commit
`be0c49c46066691d864ed98a0982509f2d17a194`. Two independent source builds
and two independent builds of all three DEB packages were byte-for-byte
identical within each pair.

SHA-256 of the final signed source set:

- `copypastebin_1.2.4.orig.tar.gz`:
  `a6d833eeccf1e3e121652efb0c402ce846e75efbbb8ea0e790643fe1df2a1dff`;
- `copypastebin_1.2.4-1.debian.tar.xz`:
  `6a6dc79bedecef83825c25c61fb39412c041c0b10dca0d0d11fb97dbabed182b`;
- `copypastebin_1.2.4-1.dsc`:
  `b264290ecb330f6cd58f1ca30d0e85c5f3b17de92cfc0d84e2b0de49a9d83399`.

SHA-256 of the local final verification packages:

- `copypastebin-backend_1.2.4-1_all.deb`:
  `4f2029bede46b7b440317396fe27807d8714ea69b1eed7e8a8ae0789a4d299cd`;
- `gnome-shell-extension-copypastebin_1.2.4-1_all.deb`:
  `273095833edd348d25fa5b5931fd8ba75bf4d10a7509a1124310acdf8ab14197`;
- `copypastebin_1.2.4-1_all.deb`:
  `a4fea51d9a81781a4abffaac9960df78e5a0a2e74b40281a5c4929aaf14bf515`.

Comparison with the `1.2.4-1~test1` packages confirmed an identical runtime
payload. Differences were limited to source documentation and the three
packaged `changelog.Debian.gz` files.

The user performed a controlled transition from `1.2.4-1~test1` to stable
`1.2.4-1`. APT simulation selected exactly the three CPB packages for upgrade,
with no new package installation or removal. After installation and a full
logout and login, the following were confirmed:

- exactly matched `1.2.4-1` versions of all three packages;
- backend product version `1.2.4` and protocol version `2`;
- system extension version `8`, enabled and in `ACTIVE` state;
- stable menu, pause, and resume behavior;
- repeated activation of the existing editor window to the foreground;
- correct closing and reopening of the editor.

## Evidence boundaries

- the source and all three binary packages for both `1.2.4-1~test1` and stable
  `1.2.4-1` reached `Published` status in their respective PPAs;
- the 1.2.4 LIVE test focused on the final editor-lifecycle change rather than
  repeating the complete 1.2.3 feature test;
- the full set of detection categories, image redaction, OCR, STT, and
  microphone access were not retested;
- the agent did not read real clipboard contents, history, or private data;
- GNOME interaction results are user-reported LIVE evidence;
- the stable release has not yet been tagged or published as a GitHub Release.
