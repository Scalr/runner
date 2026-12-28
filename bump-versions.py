#!/usr/bin/env python3
"""Bump tool versions in ./versions.json and refresh pinned SHA256 checksums.

For every tool that has a discoverable upstream version index, this script
fetches the latest release, updates the VERSIONS / VERSIONS_PY39 maps in
versions.json (a Docker Buildx Bake variable file), and refreshes the
per-arch SHA256 checksums the Dockerfile uses to verify each download.

Stdlib only — no pip dependencies.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

VERSIONS_FILE = Path("versions.json")
README_FILE = Path("README.md")
WORKFLOWS_DIR = Path(".github/workflows")

# Images that the workflows run, written there as `<image>@<digest>`.
WORKFLOW_IMAGES = ("moby/buildkit:buildx-stable-1", "tonistiigi/binfmt:latest")

# Top-level variable names in versions.json:
#   versions.json -> variable.<SECTION>.default.<KEY> = <value>
SECTION_BASE = "versions_base"
SECTION_FULL = "versions_full"
SECTION_PY39 = "versions_python39"
# Default section for the bump() helper — tool-version bumps live in `full`.
SECTION_DEFAULT = SECTION_FULL
UA = "bump-versions.py (https://github.com/Scalr/runner)"
# Optional auth — GitHub's unauthenticated API quota is 60/hour per IP;
# 5000/hour with any valid token. CI sets GITHUB_TOKEN automatically.
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("bump-versions")


# --- HTTP / hash helpers ----------------------------------------------------


def _request(url: str) -> urllib.request.Request:
    headers = {"User-Agent": UA}
    if GITHUB_TOKEN and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return urllib.request.Request(url, headers=headers)


def http_get_text(url: str) -> str:
    with urllib.request.urlopen(_request(url), timeout=60) as resp:
        return resp.read().decode()


def http_get_json(url: str):
    return json.loads(http_get_text(url))


def compute_sha256_url(url: str) -> str:
    """Stream URL through SHA256 without holding the whole file in memory."""
    h = hashlib.sha256()
    with urllib.request.urlopen(_request(url), timeout=300) as resp:
        for chunk in iter(lambda: resp.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_text_sha(url: str) -> str:
    """Sidecar .sha256 file (single hash, optional trailing filename)."""
    return http_get_text(url).strip().split()[0]


def fetch_sha_from_sumsfile(sums_url: str, asset: str) -> str:
    """SHA256SUMS-style file: '<hash>  <filename>' lines."""
    for line in http_get_text(sums_url).splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] == asset:
            return parts[0]
    raise RuntimeError(f"{asset} not found in {sums_url}")


# --- versions.json I/O ------------------------------------------------------


def _load() -> dict:
    return json.loads(VERSIONS_FILE.read_text())


def _dump(data: dict) -> None:
    VERSIONS_FILE.write_text(json.dumps(data, indent=2) + "\n")


def read_versions(section: str = SECTION_DEFAULT) -> dict[str, str]:
    try:
        return dict(_load()["variable"][section]["default"])
    except (FileNotFoundError, KeyError):
        return {}


def write_value(key: str, value: str, section: str = SECTION_DEFAULT) -> None:
    """Update or append KEY in the given top-level variable and rewrite the file."""
    data = _load()
    data.setdefault("variable", {}).setdefault(section, {}).setdefault("default", {})[
        key
    ] = value
    _dump(data)


# --- README pretty-section updaters -----------------------------------------


def _readme_sub(pattern: str, replacement: str) -> None:
    content = README_FILE.read_text()
    new, n = re.subn(pattern, replacement, content, count=1)
    if n == 0:
        log.warning(f"README: no match for /{pattern}/")
        return
    README_FILE.write_text(new)


def update_readme_python(version: str) -> None:
    no_dots = version.replace(".", "")
    _readme_sub(
        r"Python \(\[v[0-9.]+\]\(https://www\.python\.org/downloads/release/python-[0-9]+/\)\)",
        f"Python ([v{version}](https://www.python.org/downloads/release/python-{no_dots}/))",
    )


def update_readme_aws_cli(version: str) -> None:
    _readme_sub(
        r"AWS CLI \(\[[0-9.]+\]\(https://github\.com/aws/aws-cli/releases/tag/[0-9.]+\)\)",
        f"AWS CLI ([{version}](https://github.com/aws/aws-cli/releases/tag/{version}))",
    )


def update_readme_azure_cli(version: str) -> None:
    _readme_sub(
        r"Azure CLI \(\[[0-9.]+\]\(https://github\.com/Azure/azure-cli/releases/tag/azure-cli-[0-9.]+\)\)",
        f"Azure CLI ([{version}](https://github.com/Azure/azure-cli/releases/tag/azure-cli-{version}))",
    )


def update_readme_gcloud(version: str) -> None:
    no_dots = version.replace(".", "")
    _readme_sub(
        r"Google Cloud SDK \(\[[0-9.]+\]\(https://cloud\.google\.com/sdk/docs/release-notes#[^)]+\)\)",
        f"Google Cloud SDK ([{version}](https://cloud.google.com/sdk/docs/release-notes#{no_dots}))",
    )


def update_readme_kubectl(version: str) -> None:
    # version is "v1.36.1"; kubectl repo uses "0.36.1" matching k8s minor.
    repo_ver = version.replace("v1.", "0.", 1)
    _readme_sub(
        r"Kubectl \(\[[0-9.]+\]\(https://github\.com/kubernetes/kubectl/releases/tag/v[0-9.]+\)\)",
        f"Kubectl ([{repo_ver}](https://github.com/kubernetes/kubectl/releases/tag/v{repo_ver}))",
    )


def update_readme_scalr_cli(version: str) -> None:
    _readme_sub(
        r"Scalr CLI \(\[[0-9.]+\]\(https://github\.com/Scalr/scalr-cli/releases/tag/v[0-9.]+\)\)",
        f"Scalr CLI ([{version}](https://github.com/Scalr/scalr-cli/releases/tag/v{version}))",
    )


# --- upstream version fetchers ----------------------------------------------


def get_latest_kubectl() -> str:
    return http_get_text("https://dl.k8s.io/release/stable.txt").strip()


def get_latest_gcloud() -> str:
    html = http_get_text("https://cloud.google.com/sdk/docs/release-notes")
    m = re.search(r"(\d+\.\d+\.\d+)", html)
    return m.group(1) if m else ""


def get_latest_aws_cli() -> str:
    tags = http_get_json("https://api.github.com/repos/aws/aws-cli/tags")
    for t in tags:
        if t["name"].startswith("2."):
            return t["name"]
    return ""


def get_latest_azure_cli() -> str:
    rel = http_get_json("https://api.github.com/repos/Azure/azure-cli/releases/latest")
    return rel["tag_name"].removeprefix("azure-cli-")


def get_latest_scalr_cli() -> str:
    rel = http_get_json("https://api.github.com/repos/Scalr/scalr-cli/releases/latest")
    return rel["tag_name"].removeprefix("v")


def get_latest_aws_ssm_plugin() -> str:
    # Use the latest GitHub release, not the VERSION file on mainline — it is
    # bumped before the release is published to S3.
    rel = http_get_json(
        "https://api.github.com/repos/aws/session-manager-plugin/releases/latest"
    )
    return rel["tag_name"]


def _latest_python_version(series: str) -> tuple[str, str]:
    """Latest (version, release) for the given series (e.g. '3.15' or '3.9').

    Walks recent releases newest-first — python-build-standalone ships
    different CPython series per release, and older series (e.g. 3.9) appear
    only in some releases, so the "latest" release may not carry every series.
    """
    # per_page>10 routinely 504s here — the response is large because each
    # release lists ~100 assets. 10 is plenty: 3.9 appears in most releases.
    releases = http_get_json(
        "https://api.github.com/repos/astral-sh/python-build-standalone/releases?per_page=10"
    )
    pat = re.compile(rf"cpython-({re.escape(series)}\.\d+)")
    for rel in releases:
        for asset in rel.get("assets", []):
            m = pat.search(asset["name"])
            if m:
                return m.group(1), rel["tag_name"]
    return "", ""


def get_image_digest(image_ref: str) -> str:
    """Resolve a Docker Hub image reference (e.g. "debian:trixie-slim") to
    its current manifest digest. Uses Docker Hub's anonymous v2 registry API.
    """
    name, _, tag = image_ref.partition(":")
    repo = name if "/" in name else f"library/{name}"
    tag = tag or "latest"
    token = http_get_json(
        f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{repo}:pull"
    )["token"]
    req = urllib.request.Request(
        f"https://registry-1.docker.io/v2/{repo}/manifests/{tag}",
        method="HEAD",
        headers={
            "Authorization": f"Bearer {token}",
            # Accept both multi-arch index formats — debian:trixie-slim returns the OCI form.
            "Accept": (
                "application/vnd.docker.distribution.manifest.list.v2+json,"
                "application/vnd.oci.image.index.v1+json"
            ),
        },
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.headers["Docker-Content-Digest"]


def get_latest_python_info() -> tuple[str, str]:
    """Return (version, release), e.g. ('3.15.2', '20261026')."""
    return _latest_python_version("3.15")


def get_latest_python39_info() -> tuple[str, str]:
    """Return (version, release) for the latest 3.9.x in python-build-standalone."""
    return _latest_python_version("3.9")


def bump_workflow_image(image_ref: str, changes: list[tuple[str, str, str]]) -> None:
    """Refresh the digest that the workflows pin for image_ref."""
    latest = get_image_digest(image_ref)
    pattern = re.compile(rf"(?<={re.escape(image_ref)}@)sha256:[0-9a-f]{{64}}")
    pinned: set[str] = set()
    for path in sorted(WORKFLOWS_DIR.glob("*.yaml")):
        content = path.read_text()
        pinned.update(pattern.findall(content))
        path.write_text(pattern.sub(latest, content))
    if not pinned:
        log.warning(f"{image_ref}: no pinned digest found in {WORKFLOWS_DIR}")
    for current in sorted(pinned - {latest}):
        log.info(f"{image_ref}: {current} -> {latest}")
        changes.append((image_ref, current, latest))


# --- per-tool SHA refresh ---------------------------------------------------


def refresh_kubectl_shas(version: str) -> None:
    write_value(
        "KUBECTL_SHA256_AMD64",
        fetch_text_sha(
            f"https://dl.k8s.io/release/{version}/bin/linux/amd64/kubectl.sha256"
        ),
    )
    write_value(
        "KUBECTL_SHA256_ARM64",
        fetch_text_sha(
            f"https://dl.k8s.io/release/{version}/bin/linux/arm64/kubectl.sha256"
        ),
    )


def refresh_python_shas(
    version: str, release: str, section: str = SECTION_DEFAULT
) -> None:
    sums = (
        "https://github.com/astral-sh/python-build-standalone/releases/download/"
        f"{release}/SHA256SUMS"
    )
    write_value(
        "PYTHON_SHA256_AMD64",
        fetch_sha_from_sumsfile(
            sums,
            f"cpython-{version}+{release}-x86_64-unknown-linux-gnu-pgo+lto-full.tar.zst",
        ),
        section,
    )
    write_value(
        "PYTHON_SHA256_ARM64",
        fetch_sha_from_sumsfile(
            sums,
            f"cpython-{version}+{release}-aarch64-unknown-linux-gnu-pgo+lto-full.tar.zst",
        ),
        section,
    )


def refresh_gcloud_shas(version: str) -> None:
    base = (
        "https://dl.google.com/dl/cloudsdk/channels/rapid/downloads/"
        f"google-cloud-sdk-{version}-linux-"
    )
    write_value("GCLOUD_SHA256_AMD64", compute_sha256_url(f"{base}x86_64.tar.gz"))
    write_value("GCLOUD_SHA256_ARM64", compute_sha256_url(f"{base}arm.tar.gz"))


def refresh_aws_cli_shas(version: str) -> None:
    base = "https://awscli.amazonaws.com/awscli-exe-linux-"
    write_value(
        "AWS_CLI_SHA256_AMD64", compute_sha256_url(f"{base}x86_64-{version}.zip")
    )
    write_value(
        "AWS_CLI_SHA256_ARM64",
        compute_sha256_url(f"{base}aarch64-{version}.zip"),
    )


def refresh_scalr_cli_shas(version: str) -> None:
    sums = (
        f"https://github.com/Scalr/scalr-cli/releases/download/v{version}/"
        f"scalr-cli_{version}_SHA256SUMS"
    )
    write_value(
        "SCALR_CLI_SHA256_AMD64",
        fetch_sha_from_sumsfile(sums, f"scalr-cli_{version}_linux_amd64.zip"),
    )
    write_value(
        "SCALR_CLI_SHA256_ARM64",
        fetch_sha_from_sumsfile(sums, f"scalr-cli_{version}_linux_arm64.zip"),
    )


def refresh_aws_ssm_plugin_shas(version: str) -> None:
    base = f"https://s3.amazonaws.com/session-manager-downloads/plugin/{version}"
    write_value(
        "AWS_SSM_PLUGIN_SHA256_AMD64",
        compute_sha256_url(f"{base}/ubuntu_64bit/session-manager-plugin.deb"),
    )
    write_value(
        "AWS_SSM_PLUGIN_SHA256_ARM64",
        compute_sha256_url(f"{base}/ubuntu_arm64/session-manager-plugin.deb"),
    )


# --- main flow --------------------------------------------------------------


def bump(
    label: str,
    key: str,
    latest: str,
    current: str,
    changes: list[tuple[str, str, str]],
    refresh_shas: Callable[[str], None] | None = None,
    update_readme: Callable[[str], None] | None = None,
    section: str = SECTION_DEFAULT,
) -> bool:
    if latest and current != latest:
        log.info(f"{label}: {current} -> {latest}")
        write_value(key, latest, section)
        if refresh_shas:
            refresh_shas(latest)
        if update_readme:
            update_readme(latest)
        changes.append((label, current, latest))
        return True
    log.info(f"{label}: {current} (up to date)")
    return False


def main() -> int:
    if not VERSIONS_FILE.exists():
        log.error(f"{VERSIONS_FILE} not found (run from repo root)")
        return 1

    log.info("Fetching latest versions...")
    vs = read_versions()
    base = read_versions(SECTION_BASE)
    changes: list[tuple[str, str, str]] = []

    # DEBIAN_BASE_IMAGE is read-only here — the base image (e.g. debian:trixie-slim)
    # is a deliberate human choice and must not be auto-bumped. We only refresh the
    # digest pinning for whatever image is currently configured.
    debian_image = base.get("DEBIAN_BASE_IMAGE", "")
    if not debian_image:
        log.error(f"DEBIAN_BASE_IMAGE missing from {VERSIONS_FILE} ({SECTION_BASE})")
        return 1
    bump(
        "debian_base_digest",
        "DEBIAN_BASE_DIGEST",
        get_image_digest(debian_image),
        base.get("DEBIAN_BASE_DIGEST", ""),
        changes,
        section=SECTION_BASE,
    )

    # Same rule for the image that compiles git-lfs: refresh the digest, keep the tag.
    golang_image = base.get("GOLANG_BUILD_IMAGE", "")
    if not golang_image:
        log.error(f"GOLANG_BUILD_IMAGE missing from {VERSIONS_FILE} ({SECTION_BASE})")
        return 1
    bump(
        "golang_build_digest",
        "GOLANG_BUILD_DIGEST",
        get_image_digest(golang_image),
        base.get("GOLANG_BUILD_DIGEST", ""),
        changes,
        section=SECTION_BASE,
    )
    for workflow_image in WORKFLOW_IMAGES:
        bump_workflow_image(workflow_image, changes)
    bump(
        "kubectl",
        "KUBECTL_VERSION",
        get_latest_kubectl(),
        vs.get("KUBECTL_VERSION", ""),
        changes,
        refresh_kubectl_shas,
        update_readme_kubectl,
    )
    bump(
        "gcloud",
        "GCLOUD_VERSION",
        get_latest_gcloud(),
        vs.get("GCLOUD_VERSION", ""),
        changes,
        refresh_gcloud_shas,
        update_readme_gcloud,
    )
    bump(
        "aws_cli",
        "AWS_CLI_VERSION",
        get_latest_aws_cli(),
        vs.get("AWS_CLI_VERSION", ""),
        changes,
        refresh_aws_cli_shas,
        update_readme_aws_cli,
    )
    bump(
        "azure_cli",
        "AZURE_CLI_VERSION",
        get_latest_azure_cli(),
        vs.get("AZURE_CLI_VERSION", ""),
        changes,
        None,
        update_readme_azure_cli,
    )
    bump(
        "scalr_cli",
        "SCALR_CLI_VERSION",
        get_latest_scalr_cli(),
        vs.get("SCALR_CLI_VERSION", ""),
        changes,
        refresh_scalr_cli_shas,
        update_readme_scalr_cli,
    )

    # Python has two coupled fields (version + release) and one SHA refresh.
    cur_v = vs.get("PYTHON_VERSION", "")
    cur_r = vs.get("PYTHON_RELEASE", "")
    lat_v, lat_r = get_latest_python_info()
    py_changed = False
    if lat_v and cur_v != lat_v:
        log.info(f"python: {cur_v} -> {lat_v}")
        write_value("PYTHON_VERSION", lat_v)
        update_readme_python(lat_v)
        changes.append(("python", cur_v, lat_v))
        py_changed = True
    else:
        log.info(f"python: {cur_v} (up to date)")
    if lat_r and cur_r != lat_r:
        log.info(f"python_release: {cur_r} -> {lat_r}")
        write_value("PYTHON_RELEASE", lat_r)
        changes.append(("python_release", cur_r, lat_r))
        py_changed = True
    else:
        log.info(f"python_release: {cur_r} (up to date)")
    if py_changed:
        refresh_python_shas(lat_v, lat_r)

    # Python 3.9 variant — same upstream as 3.15, override block with plain PYTHON_* keys.
    vs39 = read_versions(SECTION_PY39)
    cur_v39 = vs39.get("PYTHON_VERSION", "")
    cur_r39 = vs39.get("PYTHON_RELEASE", "")
    lat_v39, lat_r39 = get_latest_python39_info()
    if not (lat_v39 and lat_r39):
        log.warning(
            "python39: no 3.9 build found in recent python-build-standalone releases; skipping"
        )
    else:
        py39_changed = False
        if cur_v39 != lat_v39:
            log.info(f"python39: {cur_v39} -> {lat_v39}")
            write_value("PYTHON_VERSION", lat_v39, SECTION_PY39)
            changes.append(("python39", cur_v39, lat_v39))
            py39_changed = True
        else:
            log.info(f"python39: {cur_v39} (up to date)")
        if cur_r39 != lat_r39:
            log.info(f"python39_release: {cur_r39} -> {lat_r39}")
            write_value("PYTHON_RELEASE", lat_r39, SECTION_PY39)
            changes.append(("python39_release", cur_r39, lat_r39))
            py39_changed = True
        else:
            log.info(f"python39_release: {cur_r39} (up to date)")
        if py39_changed:
            refresh_python_shas(lat_v39, lat_r39, SECTION_PY39)

    bump(
        "aws_ssm_plugin",
        "AWS_SSM_PLUGIN_VERSION",
        get_latest_aws_ssm_plugin(),
        vs.get("AWS_SSM_PLUGIN_VERSION", ""),
        changes,
        refresh_aws_ssm_plugin_shas,
    )

    if changes:
        log.info("Summary of changes:")
        for label, old, new in changes:
            log.info(f"  - {label}: {old} -> {new}")
    else:
        log.info("All versions are up to date.")

    log.info("Done!")

    if changes:
        print()
        for label, old, new in changes:
            print(f"- {label}: {old} -> {new}")

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except urllib.error.URLError as e:
        log.error(f"network error: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)
