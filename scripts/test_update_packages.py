import base64
import importlib.util
import io
import json
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "update_packages", Path(__file__).with_name("update-packages.py")
)
updater = importlib.util.module_from_spec(spec)
spec.loader.exec_module(updater)


class PosthogCliReleaseTests(unittest.TestCase):
    package = """  version = "0.1.0";
  platform =
    {
      x86_64-linux = {
        target = "x86_64-unknown-linux-gnu";
        hash = "old";
      };
      aarch64-linux = {
        target = "aarch64-unknown-linux-gnu";
        hash = "old";
      };
      x86_64-darwin = {
        target = "x86_64-apple-darwin";
        hash = "old";
      };
      aarch64-darwin = {
        target = "aarch64-apple-darwin";
        hash = "old";
      };
    }
"""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        root_patch = patch.object(updater, "ROOT", root)
        root_patch.start()
        self.addCleanup(root_patch.stop)
        self.path = root / "packages/posthog-cli/package.nix"
        self.path.parent.mkdir(parents=True)
        self.path.write_text(self.package)

    def respond(self, release):
        refs = [
            {"ref": f"refs/tags/posthog-cli/v{version}"}
            for version in ("0.1.0", "0.10.0", "0.9.0")
        ]

        def urlopen(url, timeout):
            if url.endswith("/git/matching-refs/tags/posthog-cli/v"):
                return io.BytesIO(json.dumps(refs).encode())
            self.assertTrue(url.endswith("/releases/tags/posthog-cli%2Fv0.10.0"))
            if release is None:
                raise updater.urllib.error.HTTPError(url, 404, "Not Found", None, None)
            return io.BytesIO(json.dumps(release).encode())

        return patch.object(updater.urllib.request, "urlopen", side_effect=urlopen)

    def assets(self, digests):
        base = "https://github.com/PostHog/posthog/releases/download/posthog-cli/v0.10.0"
        return [
            {
                "name": f"posthog-cli-{target}.tar.gz",
                "browser_download_url": f"{base}/posthog-cli-{target}.tar.gz",
                "digest": digest,
            }
            for target, digest in zip(updater.POSTHOG_CLI_TARGETS.values(), digests)
        ]

    def test_release_updates_version_and_every_platform_hash(self):
        digests = [f"sha256:{byte * 32}" for byte in ("ab", "cd", "ef", "12")]
        with self.respond({"assets": self.assets(digests)}):
            changed, message = updater.update_posthog_cli()
        self.assertTrue(changed)
        self.assertIn("0.1.0 -> 0.10.0", message)
        text = self.path.read_text()
        self.assertEqual(updater.current_version(self.path), "0.10.0")
        for digest in digests:
            integrity = "sha256-" + base64.b64encode(bytes.fromhex(digest[7:])).decode()
            self.assertIn(f'hash = "{integrity}";', text)
        self.assertNotIn('"old"', text)

    def test_unpublished_or_unverifiable_release_leaves_package_untouched(self):
        for release in (
            None,
            {"prerelease": True, "assets": []},
            {"assets": self.assets(["sha256:" + "ab" * 32] * 3)},
            {"assets": self.assets(["sha256:bad"] * 4)},
        ):
            with self.subTest(release=release), self.respond(release):
                if release is None or release.get("prerelease"):
                    self.assertEqual(updater.update_posthog_cli(), (False, None))
                else:
                    with self.assertRaisesRegex(RuntimeError, "Missing posthog-cli"):
                        updater.update_posthog_cli()
            self.assertEqual(self.path.read_text(), self.package)


class T3ReleaseTests(unittest.TestCase):
    version = "0.1.1-nightly.20261016.3203"
    platforms = ("linux-x64", "linux-arm64", "darwin-arm64")

    def checksums(self, platforms=None):
        return "\r\n".join(
            f"{'ab' * 32}  *t3-{self.version}-{platform}.tar.gz"
            for platform in (self.platforms if platforms is None else platforms)
        ).encode()

    def test_release_sources_pin_all_supported_archives(self):
        with patch.object(
            updater.urllib.request, "urlopen", return_value=io.BytesIO(self.checksums())
        ) as request:
            sources = updater.t3code_release_sources(self.version)
        request.assert_called_once_with(
            f"https://github.com/pingdotgg/t3code/releases/download/v{self.version}/SHA256SUMS",
            timeout=60,
        )
        self.assertEqual(set(sources), set(self.platforms))
        for platform, source in sources.items():
            self.assertTrue(
                source["resolved"].endswith(f"/t3-{self.version}-{platform}.tar.gz")
            )
            self.assertEqual(
                source["integrity"],
                "sha256-" + base64.b64encode(bytes.fromhex("ab" * 32)).decode(),
            )

    def test_missing_platform_checksum_rejects_release(self):
        with (
            patch.object(
                updater.urllib.request,
                "urlopen",
                return_value=io.BytesIO(self.checksums(("linux-x64",))),
            ),
            self.assertRaisesRegex(RuntimeError, "Missing T3 release checksum"),
        ):
            updater.t3code_release_sources(self.version)

    def test_updater_repairs_same_version_without_release_sources(self):
        manifest = {
            "name": "t3",
            "version": self.version,
            "bin": {"t3": "./bin/t3.mjs"},
        }
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / "packages/t3code-nightly"
            package.mkdir(parents=True)
            (package / "package.json").write_text(json.dumps(manifest))
            (package / "package-lock.json").write_text("{}")
            (package / "package.nix").write_text(
                f'  version = "{self.version}";\n'
                '  srcHash = "old";\n'
                "  packageJsonFile = ./package.json;\n"
            )

            def run(cmd, **kwargs):
                if cmd[:2] == ["npm", "pack"]:
                    archive = Path(cmd[cmd.index("--pack-destination") + 1]) / "t3.tgz"
                    content = json.dumps(manifest).encode()
                    with tarfile.open(archive, "w:gz") as tar:
                        info = tarfile.TarInfo("package/package.json")
                        info.size = len(content)
                        tar.addfile(info, io.BytesIO(content))
                    return subprocess.CompletedProcess(cmd, 0, "t3.tgz\n")
                self.assertEqual(cmd[:2], ["npm", "install"])
                (kwargs["cwd"] / "package-lock.json").write_text("{}")
                return subprocess.CompletedProcess(cmd, 0, "")

            with (
                patch.object(updater, "ROOT", root),
                patch.object(updater, "npm_view", side_effect=[self.version, "new"]),
                patch.object(updater, "run", side_effect=run),
                patch.object(
                    updater.urllib.request,
                    "urlopen",
                    return_value=io.BytesIO(self.checksums()),
                ),
            ):
                changed, _ = updater.update_t3code_nightly()
            self.assertTrue(changed)
            self.assertEqual(
                set(json.loads((package / "release-sources.json").read_text())),
                set(self.platforms),
            )
            self.assertIn(
                "releaseSourcesFile = ./release-sources.json;",
                (package / "package.nix").read_text(),
            )
            with (
                patch.object(updater, "ROOT", root),
                patch.object(updater, "npm_view", return_value=self.version),
                patch.object(updater, "run") as run_again,
            ):
                self.assertEqual(updater.update_t3code_nightly(), (False, None))
                run_again.assert_not_called()


class T3DesktopNightlyTests(unittest.TestCase):
    version = "0.1.7-nightly.20261101.4035"

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        root_patch = patch.object(updater, "ROOT", self.root)
        root_patch.start()
        self.addCleanup(root_patch.stop)
        self.server = self.root / "packages/t3code-nightly/package.nix"
        self.desktop = self.root / "packages/t3code-desktop-nightly/package.nix"
        self.server.parent.mkdir(parents=True)
        self.desktop.parent.mkdir(parents=True)
        self.server.write_text(f'  version = "{self.version}";\n')
        self.desktop.write_text(
            '  version = "old";\n  src = fetchurl {\n    hash = "old-hash";\n  };\n'
        )
        self.asset_name = "T3-Code-Nightly-x86_64.AppImage"
        self.asset = {
            "name": self.asset_name,
            "browser_download_url": (
                f"https://github.com/pingdotgg/t3code/releases/download/v{self.version}/"
                f"{self.asset_name}"
            ),
            "digest": "sha256:" + "ab" * 32,
        }

    def release_response(self, assets):
        return io.BytesIO(json.dumps({"assets": assets}).encode())

    def test_desktop_tracks_pinned_server_without_querying_npm(self):
        with (
            patch.object(
                updater.urllib.request,
                "urlopen",
                return_value=self.release_response([self.asset]),
            ) as request,
            patch.object(updater, "npm_view") as npm,
        ):
            changed, message = updater.update_t3code_desktop_nightly()
        self.assertTrue(changed)
        self.assertIn(self.version, message)
        npm.assert_not_called()
        request.assert_called_once_with(
            f"https://api.github.com/repos/pingdotgg/t3code/releases/tags/v{self.version}",
            timeout=60,
        )
        self.assertEqual(updater.current_version(self.desktop), self.version)
        integrity = "sha256-" + base64.b64encode(bytes.fromhex("ab" * 32)).decode()
        self.assertIn(f'hash = "{integrity}";', self.desktop.read_text())
        with patch.object(updater.urllib.request, "urlopen") as request:
            self.assertEqual(updater.update_t3code_desktop_nightly(), (False, None))
            request.assert_not_called()

    def test_missing_or_unverifiable_asset_does_not_change_desktop(self):
        original = self.desktop.read_text()
        for assets in (
            [],
            [self.asset | {"digest": None}],
            [self.asset | {"digest": "sha256:bad"}],
            [self.asset | {"name": "stable.AppImage"}],
            [self.asset | {"browser_download_url": "https://example.com/wrong"}],
            [self.asset, self.asset],
        ):
            with self.subTest(assets=assets):
                with (
                    patch.object(
                        updater.urllib.request,
                        "urlopen",
                        return_value=self.release_response(assets),
                    ),
                    self.assertRaisesRegex(RuntimeError, "Missing T3 desktop"),
                ):
                    updater.update_t3code_desktop_nightly()
                self.assertEqual(self.desktop.read_text(), original)

    def test_main_updates_server_before_desktop(self):
        calls = []
        with (
            patch.object(updater, "update_t3code", return_value=(False, None)),
            patch.object(
                updater,
                "update_t3code_nightly",
                side_effect=lambda: (calls.append("server") or True, "server updated"),
            ),
            patch.object(
                updater,
                "update_t3code_desktop_nightly",
                side_effect=lambda: (
                    calls.append("desktop") or True,
                    "desktop updated",
                ),
            ),
            patch.object(updater, "update_portless", return_value=(False, None)),
            patch.object(updater, "update_posthog_cli", return_value=(False, None)),
            patch.object(
                updater, "update_openclaw_codex_plugin", return_value=(False, None)
            ),
            patch.dict(updater.os.environ, {}, clear=True),
            patch("sys.stdout", new_callable=io.StringIO),
        ):
            self.assertEqual(updater.main(), 0)
        self.assertEqual(calls, ["server", "desktop"])


class OpenclawCodexPluginTests(unittest.TestCase):
    def test_pins_unbundled_dependencies_without_optional_ones(self):
        packages = {
            "@openclaw/codex@2026.12.3": {
                "dist": {"integrity": "sha512-plugin"},
                "bundleDependencies": ["acorn"],
                "dependencies": {
                    "@openai/codex": "0.172.0",
                    "acorn": "8.19.0",
                    "zod": "4.6.7",
                    "@openclaw/fs-safe": "0.28.2",
                },
            },
            "zod@4.6.7": {"version": "4.6.7", "dist": {"integrity": "sha512-zod"}},
            "@openai/codex@0.172.0": {
                "version": "0.172.0",
                "dist": {"integrity": "sha512-codex"},
                "optionalDependencies": {"@openai/codex-linux-x64": "0.172.0"},
            },
            "@openclaw/fs-safe@0.28.2": {
                "version": "0.28.2",
                "dist": {"integrity": "sha512-fs"},
                "optionalDependencies": {"jszip": "^3.10.2"},
            },
        }

        sources = updater.openclaw_codex_plugin_sources(
            "2026.12.3", "2026.12.3-1", view=packages.__getitem__
        )

        self.assertEqual(
            sources,
            {
                "version": "2026.12.3",
                "openclawVersion": "2026.12.3-1",
                "integrity": "sha512-plugin",
                "dependencies": {
                    "@openai/codex": {"version": "0.172.0", "integrity": "sha512-codex"},
                    "@openclaw/fs-safe": {"version": "0.28.2", "integrity": "sha512-fs"},
                    "zod": {"version": "4.6.7", "integrity": "sha512-zod"},
                },
            },
        )

    def test_dependency_with_its_own_dependencies_is_rejected(self):
        packages = {
            "@openclaw/codex@2026.12.3": {
                "dist": {"integrity": "sha512-plugin"},
                "dependencies": {"ws": "8.22.0"},
            },
            "ws@8.22.0": {
                "version": "8.22.0",
                "dist": {"integrity": "sha512-ws"},
                "dependencies": {"other": "1.0.0"},
            },
        }

        with self.assertRaises(RuntimeError):
            updater.openclaw_codex_plugin_sources("2026.12.3", "2026.12.3-1", view=packages.__getitem__)


if __name__ == "__main__":
    unittest.main()
