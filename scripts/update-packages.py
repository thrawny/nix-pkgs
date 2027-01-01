#!/usr/bin/env python3
"""Package updater for thrawny-pkgs.

The script follows stable releases except for packages that explicitly expose a
nightly output. It updates local derivations but never follows moving branches
like main, except openclaw-codex-plugin, which follows the OpenClaw version
nix-openclaw's main branch pins.
"""

from __future__ import annotations

import base64
import email.utils
import http.client
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Removed from the environment so that npm and other children never see it.
GITHUB_TOKEN = os.environ.pop("GITHUB_TOKEN", None)

FETCH_ATTEMPTS = 5
FETCH_BACKOFF = 5  # seconds, doubled after each failed attempt
RATE_LIMIT_WAIT = 60  # GitHub's minimum when it names no wait
FETCH_MAX_WAIT = 120  # give up at once when a server asks for a longer wait


def requested_wait(headers) -> float:
    """Return how many seconds the server asked us to wait, or 0."""
    retry_after = (headers.get("Retry-After") or "").strip()
    if retry_after.isdecimal():
        return int(retry_after)
    if retry_after:
        try:
            until = email.utils.parsedate_to_datetime(retry_after).timestamp()
        except ValueError:
            return 0
        return max(0, until - time.time())
    reset = headers.get("X-RateLimit-Reset") or ""
    if headers.get("X-RateLimit-Remaining") == "0" and reset.isdecimal():
        return max(0, int(reset) - time.time())
    return 0


def is_rate_limit(error: urllib.error.HTTPError) -> bool:
    # GitHub answers 403, not only 429, when a rate limit is exceeded. Any
    # other 403 is a real refusal.
    if error.code != 403:
        return error.code == 429
    if (
        "Retry-After" in error.headers
        or error.headers.get("X-RateLimit-Remaining") == "0"
        or "rate limit" in str(error.reason).lower()
    ):
        return True
    try:
        return b"rate limit" in error.read().lower()
    except (OSError, http.client.HTTPException):
        return True  # lost the connection before the reason was known


def build_request(url: str) -> urllib.request.Request:
    request = urllib.request.Request(url)
    parts = urllib.parse.urlsplit(url)
    if GITHUB_TOKEN and (parts.scheme, parts.netloc) == ("https", "api.github.com"):
        # urllib copies ordinary headers to whatever host a redirect names.
        request.add_unredirected_header("Authorization", f"Bearer {GITHUB_TOKEN}")
    return request


def fetch(url: str) -> bytes:
    """Download url, retrying rate limits, server errors and lost connections."""
    for attempt in range(1, FETCH_ATTEMPTS + 1):
        wait = FETCH_BACKOFF * 2 ** (attempt - 1)
        # urllib records proxies and redirects on the request. Reusing one would
        # send the token in cleartext through a proxy and trip its loop guard.
        request = build_request(url)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            error.add_note(f"URL: {url}")
            limited = is_rate_limit(error)
            if error.code < 500 and not limited:
                raise
            requested = requested_wait(error.headers)
            wait = max(wait, requested or (RATE_LIMIT_WAIT if limited else 0))
            if wait > FETCH_MAX_WAIT:
                error.add_note(f"Gave up: the server asked to wait {wait:.0f}s")
                raise
            if attempt == FETCH_ATTEMPTS:
                raise
            reason = f"HTTP {error.code} {error.reason}"
            error.close()
        except (OSError, http.client.HTTPException) as error:
            error.add_note(f"URL: {url}")
            cause = getattr(error, "reason", error)
            if attempt == FETCH_ATTEMPTS or isinstance(
                cause, ssl.SSLCertVerificationError
            ):
                raise
            reason = repr(cause)
        print(f"{url}: {reason}; retrying in {wait:.0f}s", file=sys.stderr)
        time.sleep(wait)
    raise AssertionError("unreachable")


def run(
    cmd: list[str], *, cwd: Path = ROOT, check: bool = True
) -> subprocess.CompletedProcess[str]:
    print(f"$ {' '.join(cmd)}", file=sys.stderr)
    return subprocess.run(
        cmd,
        cwd=cwd,
        check=check,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )


def npm_view(package: str, field: str) -> str:
    result = run(["npm", "view", package, field, "--json"])
    return json.loads(result.stdout)


def read(path: Path) -> str:
    return path.read_text()


def write(path: Path, text: str) -> None:
    path.write_text(text)


def current_version(path: Path) -> str:
    match = re.search(r'\bversion = "([^"]+)";', read(path))
    if not match:
        raise RuntimeError(f"Could not find version in {path}")
    return match.group(1)


def set_version(text: str, version: str) -> str:
    return re.sub(r'\bversion = "[^"]+";', f'version = "{version}";', text, count=1)


def remove_overrides(package_json: dict) -> dict:
    cleaned = dict(package_json)
    cleaned.pop("overrides", None)
    return cleaned


def semver_tuple(version: str) -> tuple[int, int, int]:
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
    if not match:
        raise RuntimeError(f"Unsupported semver: {version}")
    return tuple(map(int, match.groups()))


def update_t3code_channel(
    name: str, dist_tag: str, package_dir: str
) -> tuple[bool, str | None]:
    package_root = ROOT / f"packages/{package_dir}"
    package_path = package_root / "package.nix"
    package_json_path = package_root / "package.json"
    package_lock_path = package_root / "package-lock.json"
    release_sources_path = package_root / "release-sources.json"

    current = current_version(package_path)
    latest = npm_view("t3", f"dist-tags.{dist_tag}")

    if (
        current == latest
        and package_json_path.exists()
        and package_lock_path.exists()
        and (
            json.loads(package_json_path.read_text()).get("bin", {}).get("t3")
            != "./bin/t3.mjs"
            or release_sources_path.exists()
        )
    ):
        print(f"{name} already up to date ({current})")
        return False, None

    integrity = npm_view(f"t3@{latest}", "dist.integrity")
    print(f"{name}: {current} -> {latest}")

    with tempfile.TemporaryDirectory() as tmpdir_str:
        tmpdir = Path(tmpdir_str)
        pack = run(
            [
                "npm",
                "pack",
                f"t3@{latest}",
                "--pack-destination",
                str(tmpdir),
                "--silent",
            ]
        )
        tarball = tmpdir / pack.stdout.strip().splitlines()[-1]
        extract_dir = tmpdir / "extract"
        extract_dir.mkdir()
        with tarfile.open(tarball, "r:gz") as archive:
            archive.extractall(extract_dir, filter="data")

        upstream_package_json = json.loads(
            (extract_dir / "package/package.json").read_text()
        )
        if upstream_package_json.get("bin", {}).get("t3") == "./bin/t3.mjs":
            release_sources = t3code_release_sources(latest)
            release_sources_path.write_text(
                json.dumps(release_sources, indent=2) + "\n"
            )
        else:
            release_sources_path.unlink(missing_ok=True)
        package_json_path.write_text(json.dumps(upstream_package_json, indent=2) + "\n")

        lock_dir = tmpdir / "lock"
        lock_dir.mkdir()
        (lock_dir / "package.json").write_text(
            json.dumps(remove_overrides(upstream_package_json), indent=2) + "\n"
        )
        run(["npm", "install", "--package-lock-only", "--ignore-scripts"], cwd=lock_dir)
        shutil.copyfile(lock_dir / "package-lock.json", package_lock_path)

    text = set_version(read(package_path), latest)
    text, replacements = re.subn(
        r'\bsrcHash = "[^"]+";',
        f'srcHash = "{integrity}";',
        text,
        count=1,
    )
    if replacements != 1:
        raise RuntimeError(f"Could not update source hash for {name}")
    text = re.sub(r"^  releaseSourcesFile = .*;\n", "", text, flags=re.MULTILINE)
    if release_sources_path.exists():
        text = text.replace(
            "  packageJsonFile =",
            "  releaseSourcesFile = ./release-sources.json;\n  packageJsonFile =",
            1,
        )
    write(package_path, text)
    return True, f"{name}: {current} -> {latest}"


def t3code_release_sources(version: str) -> dict:
    base_url = f"https://github.com/pingdotgg/t3code/releases/download/v{version}"
    checksums = fetch(f"{base_url}/SHA256SUMS").decode("utf-8")
    hashes = {
        match.group(2): match.group(1)
        for match in re.finditer(
            r"^([0-9a-fA-F]{64})\s+\*?(\S+)\r?$", checksums, re.MULTILINE
        )
    }
    sources = {}
    for platform in ("linux-x64", "linux-arm64", "darwin-arm64"):
        archive = f"t3-{version}-{platform}.tar.gz"
        if archive not in hashes:
            raise RuntimeError(f"Missing T3 release checksum for {archive}")
        sources[platform] = {
            "resolved": f"{base_url}/{archive}",
            "integrity": "sha256-"
            + base64.b64encode(bytes.fromhex(hashes[archive])).decode("ascii"),
        }
    return sources


def update_portless() -> tuple[bool, str | None]:
    package_path = ROOT / "packages/portless/package.nix"
    current = current_version(package_path)
    latest = npm_view("portless", "dist-tags.latest")
    if current == latest:
        print(f"portless already up to date ({current})")
        return False, None
    integrity = npm_view(f"portless@{latest}", "dist.integrity")
    text = set_version(read(package_path), latest)
    text, replacements = re.subn(
        r'(src = fetchurl \{.*?\n\s*hash = )"[^"]+";',
        rf'\1"{integrity}";',
        text,
        count=1,
        flags=re.DOTALL,
    )
    if replacements != 1:
        raise RuntimeError("Could not update portless source hash")
    write(package_path, text)
    return True, f"portless: {current} -> {latest}"


def update_t3code() -> tuple[bool, str | None]:
    return update_t3code_channel("t3code", "latest", "t3code")


def update_t3code_nightly() -> tuple[bool, str | None]:
    return update_t3code_channel("t3code-nightly", "nightly", "t3code-nightly")


def update_t3code_desktop_nightly() -> tuple[bool, str | None]:
    package_path = ROOT / "packages/t3code-desktop-nightly/package.nix"
    current = current_version(package_path)
    # Follow the server's pinned version, not a second moving nightly lookup.
    latest = current_version(ROOT / "packages/t3code-nightly/package.nix")
    if current == latest:
        print(f"t3code-desktop-nightly already up to date ({current})")
        return False, None

    # Nightly releases publish the AppImage under a version-less name.
    asset_name = "T3-Code-Nightly-x86_64.AppImage"
    asset_url = (
        f"https://github.com/pingdotgg/t3code/releases/download/v{latest}/{asset_name}"
    )
    release = github_api(f"repos/pingdotgg/t3code/releases/tags/v{latest}")
    assets = [
        asset
        for asset in release["assets"]
        if asset["name"] == asset_name and asset["browser_download_url"] == asset_url
    ]
    if len(assets) != 1 or not re.fullmatch(
        r"sha256:[0-9a-fA-F]{64}", assets[0].get("digest") or ""
    ):
        raise RuntimeError(
            f"Missing T3 desktop release asset or SHA256 digest: {asset_name}"
        )
    integrity = "sha256-" + base64.b64encode(
        bytes.fromhex(assets[0]["digest"].removeprefix("sha256:"))
    ).decode("ascii")
    text = set_version(read(package_path), latest)
    text, replacements = re.subn(
        r'(src = fetchurl \{.*?\n\s*hash = )"[^"]+";',
        rf'\1"{integrity}";',
        text,
        count=1,
        flags=re.DOTALL,
    )
    if replacements != 1:
        raise RuntimeError("Could not update t3code-desktop-nightly source hash")
    write(package_path, text)
    return True, f"t3code-desktop-nightly: {current} -> {latest}"


NIX_OPENCLAW_REPORT = (
    "https://raw.githubusercontent.com/openclaw/nix-openclaw/main/"
    "nix/generated/openclaw-runtime-plugins/report.json"
)


def npm_package(spec: str) -> dict:
    # Keep npm's warnings on stderr out of the JSON.
    print(f"$ npm view {spec} --json", file=sys.stderr)
    result = subprocess.run(
        ["npm", "view", spec, "--json"],
        cwd=ROOT,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
    )
    return json.loads(result.stdout)


def openclaw_codex_plugin_sources(
    version: str, openclaw_version: str, view=npm_package
) -> dict:
    """Pin the Codex plugin and the runtime dependencies it does not bundle.

    OpenClaw refuses to load the plugin unless every declared dependency is
    installed, so @openai/codex is pinned too. Optional dependencies of those
    packages, such as Codex's platform binaries and fs-safe's native helpers,
    are not installed; the gateway config names a Codex binary instead.
    """
    plugin = view(f"@openclaw/codex@{version}")
    bundled = set(plugin.get("bundleDependencies") or [])
    dependencies = {}
    for name, spec in sorted(plugin.get("dependencies", {}).items()):
        if name in bundled:
            continue
        if not re.fullmatch(r"\d+\.\d+\.\d+", spec):
            raise RuntimeError(f"Codex plugin dependency {name} is not pinned: {spec}")
        dependency = view(f"{name}@{spec}")
        if dependency.get("dependencies"):
            raise RuntimeError(f"Codex plugin dependency {name} has its own dependencies")
        dependencies[name] = {
            "version": dependency["version"],
            "integrity": dependency["dist"]["integrity"],
        }
    return {
        "version": version,
        "openclawVersion": openclaw_version,
        "integrity": plugin["dist"]["integrity"],
        "dependencies": dependencies,
    }


def update_openclaw_codex_plugin() -> tuple[bool, str | None]:
    sources_path = ROOT / "packages/openclaw-codex-plugin/sources.json"
    current = json.loads(sources_path.read_text())
    # Follow the gateway nix-openclaw ships, not npm's latest plugin. A hotfix
    # gateway such as 2026.7.1-2 runs plugins published at 2026.7.1.
    report = json.loads(fetch(NIX_OPENCLAW_REPORT))
    latest = report["runtimePluginVersion"]
    openclaw_version = report["openclawVersion"]
    if (current["version"], current.get("openclawVersion")) == (latest, openclaw_version):
        print(f"openclaw-codex-plugin already up to date ({latest})")
        return False, None
    sources = openclaw_codex_plugin_sources(latest, openclaw_version)
    sources_path.write_text(json.dumps(sources, indent=2) + "\n")
    return True, f"openclaw-codex-plugin: {current['version']} -> {latest}"


POSTHOG_CLI_TARGETS = {
    "x86_64-linux": "x86_64-unknown-linux-gnu",
    "aarch64-linux": "aarch64-unknown-linux-gnu",
    "x86_64-darwin": "x86_64-apple-darwin",
    "aarch64-darwin": "aarch64-apple-darwin",
}


def github_api(path: str):
    return json.loads(fetch(f"https://api.github.com/{path}"))


def update_posthog_cli() -> tuple[bool, str | None]:
    package_path = ROOT / "packages/posthog-cli/package.nix"
    current = current_version(package_path)
    # PostHog publishes many monorepo releases, so list the CLI's tags instead
    # of paging through releases.
    refs = github_api("repos/PostHog/posthog/git/matching-refs/tags/posthog-cli/v")
    versions = [
        ref["ref"].removeprefix("refs/tags/posthog-cli/v")
        for ref in refs
        if re.fullmatch(r"refs/tags/posthog-cli/v\d+\.\d+\.\d+", ref["ref"])
    ]
    if not versions:
        raise RuntimeError("Found no posthog-cli release tags")
    latest = max(versions, key=semver_tuple)
    if latest == current:
        print(f"posthog-cli already up to date ({current})")
        return False, None

    tag = f"posthog-cli%2Fv{latest}"
    try:
        release = github_api(f"repos/PostHog/posthog/releases/tags/{tag}")
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        print(f"posthog-cli {latest} is tagged but not released yet")
        return False, None
    if release.get("draft") or release.get("prerelease"):
        print(f"posthog-cli {latest} is not a stable release yet")
        return False, None

    text = set_version(read(package_path), latest)
    for system, target in POSTHOG_CLI_TARGETS.items():
        asset_name = f"posthog-cli-{target}.tar.gz"
        asset_url = (
            "https://github.com/PostHog/posthog/releases/download/"
            f"posthog-cli/v{latest}/{asset_name}"
        )
        assets = [
            asset
            for asset in release["assets"]
            if asset["name"] == asset_name
            and asset["browser_download_url"] == asset_url
        ]
        if len(assets) != 1 or not re.fullmatch(
            r"sha256:[0-9a-fA-F]{64}", assets[0].get("digest") or ""
        ):
            raise RuntimeError(
                f"Missing posthog-cli release asset or SHA256 digest: {asset_name}"
            )
        integrity = "sha256-" + base64.b64encode(
            bytes.fromhex(assets[0]["digest"].removeprefix("sha256:"))
        ).decode("ascii")
        text, replacements = re.subn(
            rf'(\b{system} = \{{\s*target = "{target}";\s*hash = )"[^"]+";',
            rf'\1"{integrity}";',
            text,
            count=1,
        )
        if replacements != 1:
            raise RuntimeError(f"Could not update posthog-cli hash for {system}")
    write(package_path, text)
    return True, f"posthog-cli: {current} -> {latest}"


def main() -> int:
    changed: list[str] = []
    for updater in (
        update_t3code,
        update_t3code_nightly,
        update_t3code_desktop_nightly,
        update_portless,
        update_posthog_cli,
        update_openclaw_codex_plugin,
    ):
        did_change, message = updater()
        if did_change and message:
            changed.append(message)

    if len(changed) == 0:
        needs_update = "false"
        commit_message = "packages: no updates"
    elif len(changed) == 1:
        needs_update = "true"
        commit_message = changed[0]
    else:
        needs_update = "true"
        commit_message = "packages: update releases"

    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(f"needs_update={needs_update}\n")
            handle.write(f"commit_message={commit_message}\n")
            handle.write("changed_packages<<EOF\n")
            handle.write("\n".join(changed))
            handle.write("\nEOF\n")

    print(
        json.dumps(
            {
                "needs_update": needs_update,
                "commit_message": commit_message,
                "changed_packages": changed,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
