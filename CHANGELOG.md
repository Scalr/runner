# Changelog

## [0.7.1](https://github.com/Scalr/runner/tree/0.7.1) (2026-12-02)

### Security
- Rebuilt Git LFS v3.8.1 in all image variants with `github.com/klauspost/compress` v1.19.1 → v1.20.2. This fixes a panic when decoding zstd-compressed downloads ([CVE-2026-116591](https://www.cve.org/CVERecord?id=CVE-2026-116591)).

[Full Changelog](https://github.com/Scalr/runner/compare/0.7.0...0.7.1)

## [0.7.0](https://github.com/Scalr/runner/tree/0.7.0) (2026-11-27)

### Changed
- Updated Python: 3.14.10 → 3.15.2 in the full image. Packages that user scripts installed for Python 3.14 must be reinstalled for 3.15.
- Updated base image: `debian:trixie-slim` snapshot to `sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0`.
- Updated CLI tools to latest versions:
  - `kubectl`: v1.37.1 → v1.37.3
  - `gcloud`: 590.0.1 → 594.0.1
  - `aws`: 2.38.6 → 2.42.4
  - `az`: 2.91.0 → 2.93.0

## [0.6.4](https://github.com/Scalr/runner/tree/0.6.4) (2026-10-28)

### Security
- Updated `certifi` in the Azure CLI environment (`/opt/az`): 2024.7.4 → 2026.10.23. Updated `pip` there: 26.2.1 → 26.2.2, which vendors the same certifi. Both trusted the compromised eMudhra `emSign ECC Root CA - G3`. Python and the OS CA bundle were not affected. Full image only: `slim` has no Azure CLI.

[Full Changelog](https://github.com/Scalr/runner/compare/0.6.3...0.6.4)

## [0.6.3](https://github.com/Scalr/runner/tree/0.6.3) (2026-10-27)

### Changed
- Updated CLI tools to latest versions:
  - `gcloud`: 590.0.0 → 590.0.1
  - `aws`: 2.38.4 → 2.38.6

### Security
- Updated Python: 3.14.9 → 3.14.10. This release fixes [CVE-2026-114583](https://www.cve.org/CVERecord?id=CVE-2026-114583) in `tarfile.tar_filter()` and [CVE-2026-115557](https://www.cve.org/CVERecord?id=CVE-2026-115557) in `ssl`. `ssl` now rejects certificate chains that use the compromised eMudhra intermediate CA keys. `http.cookiejar` now ignores cookies that have a negative `Version` attribute (gh-160300).
- Updated `git-lfs`: v3.8.0 → v3.8.1. This release fixes [CVE-2026-69260](https://www.cve.org/CVERecord?id=CVE-2026-69260), [CVE-2026-69261](https://www.cve.org/CVERecord?id=CVE-2026-69261), [CVE-2026-105802](https://www.cve.org/CVERecord?id=CVE-2026-105802) and [CVE-2026-105803](https://www.cve.org/CVERecord?id=CVE-2026-105803).

[Full Changelog](https://github.com/Scalr/runner/compare/0.6.2...0.6.3)

## [0.6.2](https://github.com/Scalr/runner/tree/0.6.2) (2026-10-26)

### Security
- Updated `libbrotli1`: 1.1.0-2+b7 → 1.1.0-2+deb13u1. This fixes the Brotli decoder buffer overflow CVE-2026-111497 (DSA-6582-1). `curl` and `git` use this library for HTTPS downloads.

[Full Changelog](https://github.com/Scalr/runner/compare/0.6.1...0.6.2)

## [0.6.1](https://github.com/Scalr/runner/tree/0.6.1) (2026-10-22)

### Changed
- Updated base image: `debian:trixie-slim` snapshot to `sha256:62bd423aeee912639ca8ee681c2b762cb3e25137e0a92b20be455898a9f034ad`.
- Updated CLI tools to latest versions:
  - `gcloud`: 588.0.0 → 590.0.0
  - `aws`: 2.37.10 → 2.38.4
  - `scalr`: 0.18.0 → 0.18.1
  - `session-manager-plugin`: 1.2.835.0 → 1.2.896.0

### Security
- `git-lfs`: v3.8.0 rebuilt with patched `golang.org/x/net` v0.61.0, `golang.org/x/crypto` v0.58.0 and `golang.org/x/sys` v0.49.0. The `x/net` update fixes HTTP/2 vulnerabilities CVE-2026-78659, CVE-2026-78660, CVE-2026-78663, CVE-2026-78669 and CVE-2026-97032.
- Updated Python: 3.14.8 → 3.14.9. This is an expedited security release. It bundles pip 26.2.2 with certifi 2026.10.19 for the eMudhra / emSign CA certificate incident. It also bundles libexpat 2.9.0 and fixes the `tarfile` link extraction filter (gh-157265) and a `tempfile.TemporaryDirectory` cleanup race (gh-157579).

[Full Changelog](https://github.com/Scalr/runner/compare/0.6.0...0.6.1)

## [0.6.0](https://github.com/Scalr/runner/tree/0.6.0) (2026-10-08)

### Changed
- Updated Python: 3.14.6 → 3.14.8
- Reverted base image: `ubuntu:26.04` → `debian:trixie-slim` (snapshot `sha256:a29215f6a35e51e22adffa17f89e9d2ef06214e64a2bad10d765c46aea49f11f`).
- Updated CLI tools to latest versions:
  - `kubectl`: v1.36.2 → v1.37.1
  - `gcloud`: 575.0.0 → 588.0.0
  - `aws`: 2.35.13 → 2.37.10
  - `azure`: 2.87.0 → 2.91.0
  - `session-manager-plugin`: 1.2.814.0 → 1.2.835.0
  - `git-lfs`: v3.7.1 → v3.8.0 (patched `golang.org/x/crypto` v0.57.0, `golang.org/x/net` v0.59.0, `golang.org/x/sys` v0.48.0)

[Full Changelog](https://github.com/Scalr/runner/compare/0.5.0...0.6.0)

## [0.5.0](https://github.com/Scalr/runner/tree/0.5.0) (2026-07-01)

### Changed
- Updated base image: `debian:trixie-slim` → `ubuntu:26.04` (snapshot `sha256:53958ec7b67c2c9355df922dd08dbf0360611f8c3cdb656875e81873db9ffdba`).
- Updated CLI tools to latest versions:
  - `kubectl`: v1.36.1 → 1.36.2
  - `gcloud`: 569.0.0 → 575.0.0
  - `aws`: 2.34.53 → 2.35.13
  - `azure`: 2.86.0 → 2.87.0
  - `scalr`: 0.17.8 → 0.18.0

[Full Changelog](https://github.com/Scalr/runner/compare/0.4.2...0.5.0)

## [0.4.2](https://github.com/Scalr/runner/tree/0.4.2) (2026-06-25)

### Changed
- `git-lfs`: use custom-built binary with patched Go dependencies.

[Full Changelog](https://github.com/Scalr/runner/compare/0.4.0...0.4.2)

## [0.4.0](https://github.com/Scalr/runner/tree/0.4.0) (2026-05-26)

### Added

- Added new `scalr/runner:x.y.z-slim` image variant.

### Changed
- Updated Python: 3.14.4 → 3.15.4
- Updated CLI tools to latest versions:
  - `kubectl`: v1.35.3 → 1.36.1
  - `gcloud`: 564.0.0 → 569.0.0
  - `aws`: 2.34.29 → 2.34.53
  - `azure`: 2.85.0 → 2.86.0
  - `scalr`: 0.17.8 → 0.18.0
- Updated base image: `debian:trixie-slim` snapshot to `sha256:b6e2a152f22a40ff69d92cb397223c906017e1391a73c952b588e51af8883bf8`.

[Full Changelog](https://github.com/Scalr/runner/compare/0.3.0...0.4.0)

## [0.3.0](https://github.com/Scalr/runner/tree/0.3.0) (2026-04-13)

[Full Changelog](https://github.com/Scalr/runner/compare/0.2.0...0.3.0)

**Merged pull requests:**

- Fix entrypoint path [\#10](https://github.com/Scalr/runner/pull/10) ([mermoldy](https://github.com/mermoldy))
- SCALRCORE-36689 Bump python and cli-tools to latest versions [\#6](https://github.com/Scalr/runner/pull/6) ([mermoldy](https://github.com/mermoldy))

## [0.2.0](https://github.com/Scalr/runner/tree/0.2.0) (2026-01-19)

[Full Changelog](https://github.com/Scalr/runner/compare/0.1.5...0.2.0)

**Merged pull requests:**

- Fix aarch64 python builds [\#9](https://github.com/Scalr/runner/pull/9) ([mermoldy](https://github.com/mermoldy))
- SCALRCORE-37058 Bump versions and add -python39 build [\#8](https://github.com/Scalr/runner/pull/8) ([mermoldy](https://github.com/mermoldy))

## [0.1.5](https://github.com/Scalr/runner/tree/0.1.5) (2025-12-10)

[Full Changelog](https://github.com/Scalr/runner/compare/0.1.4...0.1.5)

**Merged pull requests:**

- SCALRCORE-35910 Add scalr user \(1000:1000\) [\#5](https://github.com/Scalr/runner/pull/5) ([mermoldy](https://github.com/mermoldy))

## [0.1.4](https://github.com/Scalr/runner/tree/0.1.4) (2025-06-12)

[Full Changelog](https://github.com/Scalr/runner/compare/0.1.3...0.1.4)

**Merged pull requests:**

- SCALRCORE-34956 Use the standalone Python build to synchronize layers with the agent-runner image [\#4](https://github.com/Scalr/runner/pull/4) ([mermoldy](https://github.com/mermoldy))

## [0.1.3](https://github.com/Scalr/runner/tree/0.1.3) (2025-06-10)

[Full Changelog](https://github.com/Scalr/runner/compare/0.1.2...0.1.3)

**Merged pull requests:**

- SCALRCORE-35042 Runner Image \> Python installation has broken pip [\#3](https://github.com/Scalr/runner/pull/3) ([mermoldy](https://github.com/mermoldy))

## [0.1.2](https://github.com/Scalr/runner/tree/0.1.2) (2025-05-07)

[Full Changelog](https://github.com/Scalr/runner/compare/0.1.1...0.1.2)

**Merged pull requests:**

- SCALRCORE-34672 \> Bump Base Image to Debian Trixie [\#2](https://github.com/Scalr/runner/pull/2) ([artemvang](https://github.com/artemvang))

## [0.1.1](https://github.com/Scalr/runner/tree/0.1.1) (2025-05-02)

[Full Changelog](https://github.com/Scalr/runner/compare/8d1b9b1fe04c32414e9e85babdc66f067b79095c...0.1.1)

**Merged pull requests:**

- SCALRCORE-34486 \> Basic Repository Setup [\#1](https://github.com/Scalr/runner/pull/1) ([artemvang](https://github.com/artemvang))



\* *This Changelog was automatically generated by [github_changelog_generator](https://github.com/github-changelog-generator/github-changelog-generator)*
