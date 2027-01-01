import base64
import email.message
import email.utils
import http.client
import http.server
import importlib.util
import io
import json
import os
import ssl
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

spec = importlib.util.spec_from_file_location(
    "update_packages", Path(__file__).with_name("update-packages.py")
)
updater = importlib.util.module_from_spec(spec)
spec.loader.exec_module(updater)


def http_error(code, reason="", headers=None, body=b""):
    message = email.message.Message()
    for name, value in (headers or {}).items():
        message[name] = value
    return updater.urllib.error.HTTPError(
        "https://example.com/", code, reason, message, io.BytesIO(body)
    )


class FetchTests(unittest.TestCase):
    api_url = "https://api.github.com/repos/owner/repo"

    def setUp(self):
        for patcher in (
            patch.object(updater, "GITHUB_TOKEN", "test-token"),
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        sleep = patch.object(updater.time, "sleep")
        self.sleep = sleep.start()
        self.addCleanup(sleep.stop)

    def fetch(self, *responses, url=api_url):
        """Fetch url against the given responses; return the body and waits."""
        self.sleep.reset_mock()
        with patch.object(
            updater.urllib.request, "urlopen", side_effect=responses
        ) as self.urlopen:
            body = updater.fetch(url)
        return body, [call.args[0] for call in self.sleep.call_args_list]

    def request_for(self, url):
        self.fetch(io.BytesIO(b"ok"), url=url)
        return self.urlopen.call_args.args[0]

    def test_token_goes_only_to_the_github_api(self):
        self.assertEqual(
            self.request_for(self.api_url).get_header("Authorization"),
            "Bearer test-token",
        )
        for url in (
            updater.NIX_OPENCLAW_REPORT,
            "https://github.com/owner/repo/releases/download/v1/SHA256SUMS",
            "http://api.github.com/repos/owner/repo",
            "https://api.github.com.example.com/",
            "https://api.github.com@example.com/",
            "https://api.github.com:8443/",
        ):
            with self.subTest(url=url):
                self.assertFalse(self.request_for(url).has_header("Authorization"))

    def test_redirect_drops_the_token(self):
        request = self.request_for(self.api_url)
        redirected = updater.urllib.request.HTTPRedirectHandler().redirect_request(
            request, None, 302, "Found", {}, "https://example.com/elsewhere"
        )
        self.assertFalse(redirected.has_header("Authorization"))

    def test_works_without_a_token(self):
        with patch.object(updater, "GITHUB_TOKEN", None):
            self.assertFalse(
                self.request_for(self.api_url).has_header("Authorization")
            )

    def test_child_processes_do_not_inherit_the_token(self):
        script = (
            "import os, runpy, sys; "
            "module = runpy.run_path(sys.argv[1]); "
            "assert module['GITHUB_TOKEN'] == 'test-token'; "
            "assert 'GITHUB_TOKEN' not in os.environ"
        )
        subprocess.run(
            [sys.executable, "-c", script, updater.__file__],
            env=os.environ | {"GITHUB_TOKEN": "test-token"},
            check=True,
        )

    def test_retries_temporary_failures_with_backoff(self):
        for failure, expected_waits in (
            (lambda: http_error(403, "rate limit exceeded"), [60, 60]),
            (
                lambda: http_error(403, "Forbidden", {"X-RateLimit-Remaining": "0"}),
                [60, 60],
            ),
            (
                lambda: http_error(403, "Forbidden", body=b"a secondary rate limit"),
                [60, 60],
            ),
            (lambda: http_error(429), [60, 60]),
            (lambda: http_error(503, "Backend.max_conn reached"), [5, 10]),
            (lambda: updater.urllib.error.URLError(ConnectionRefusedError()), [5, 10]),
            (lambda: TimeoutError(), [5, 10]),
            (lambda: http.client.IncompleteRead(b"partial"), [5, 10]),
        ):
            with self.subTest(failure=repr(failure())):
                body, waits = self.fetch(failure(), failure(), io.BytesIO(b"ok"))
                self.assertEqual(body, b"ok")
                self.assertEqual(waits, expected_waits)

    def test_rate_limit_after_other_failures_is_still_retried(self):
        body, waits = self.fetch(
            http_error(503), http_error(503), http_error(429), io.BytesIO(b"ok")
        )
        self.assertEqual((body, waits), (b"ok", [5, 10, 60]))

    def test_connection_lost_while_reading_is_retried(self):
        broken = MagicMock()
        broken.__enter__.return_value.read.side_effect = ConnectionResetError
        broken.__exit__.return_value = False
        self.assertEqual(self.fetch(broken, io.BytesIO(b"ok")), (b"ok", [5]))

    def test_connection_lost_while_reading_a_refusal_is_retried(self):
        refusal = http_error(403, "Forbidden")
        with patch.object(refusal, "read", side_effect=TimeoutError):
            self.assertEqual(self.fetch(refusal, io.BytesIO(b"ok")), (b"ok", [60]))

    def test_every_attempt_uses_a_new_authenticated_request(self):
        self.fetch(http_error(503), http_error(503), io.BytesIO(b"ok"))
        requests = [call.args[0] for call in self.urlopen.call_args_list]
        self.assertEqual(len({id(request) for request in requests}), 3)
        for request in requests:
            self.assertEqual(request.get_header("Authorization"), "Bearer test-token")

    def test_last_attempt_still_follows_a_repeated_redirect(self):
        statuses = [503] * (updater.FETCH_ATTEMPTS - 1) + [200]

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/release":
                    self.send_response(302)
                    self.send_header("Location", "/asset")
                else:
                    self.send_response(statuses.pop(0))
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *args):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        with patch.dict(os.environ, {"no_proxy": "127.0.0.1"}):
            updater.fetch(f"http://127.0.0.1:{server.server_port}/release")
        self.assertEqual(statuses, [])

    def test_gives_up_after_bounded_attempts(self):
        failures = [http_error(503) for _ in range(updater.FETCH_ATTEMPTS + 1)]
        with self.assertRaises(updater.urllib.error.HTTPError):
            self.fetch(*failures)
        self.assertEqual(self.urlopen.call_count, updater.FETCH_ATTEMPTS)
        self.assertEqual(self.sleep.call_count, updater.FETCH_ATTEMPTS - 1)

    def test_real_errors_fail_at_once(self):
        for failure in (
            http_error(401),
            http_error(403, "Forbidden", {"X-RateLimit-Remaining": "59"}),
            http_error(404),
            updater.urllib.error.URLError(ssl.SSLCertVerificationError()),
        ):
            with self.subTest(failure=repr(failure)):
                with self.assertRaises(type(failure)):
                    self.fetch(failure, io.BytesIO(b"ok"))
                self.assertEqual(self.urlopen.call_count, 1)
                self.sleep.assert_not_called()

    def test_waits_as_long_as_the_server_asks(self):
        now = time.time()
        for headers in (
            {"Retry-After": "60"},
            {"Retry-After": email.utils.formatdate(now + 60, usegmt=True)},
            {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": str(int(now + 60))},
        ):
            with self.subTest(headers=headers):
                _, waits = self.fetch(http_error(429, headers=headers), io.BytesIO())
                self.assertEqual(len(waits), 1)
                self.assertAlmostEqual(waits[0], 60, delta=5)
        _, waits = self.fetch(
            http_error(503, headers={"Retry-After": "soon"}), io.BytesIO()
        )
        self.assertEqual(waits, [5])

    def test_gives_up_when_asked_to_wait_too_long(self):
        with self.assertRaises(updater.urllib.error.HTTPError) as caught:
            self.fetch(http_error(429, headers={"Retry-After": "3600"}), io.BytesIO())
        self.sleep.assert_not_called()
        self.assertEqual(
            caught.exception.__notes__,
            [f"URL: {self.api_url}", "Gave up: the server asked to wait 3600s"],
        )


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

        def urlopen(request, timeout):
            url = request.full_url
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
        request.assert_called_once()
        self.assertEqual(
            request.call_args.args[0].full_url,
            f"https://github.com/pingdotgg/t3code/releases/download/v{self.version}/SHA256SUMS",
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
        request.assert_called_once()
        self.assertEqual(
            request.call_args.args[0].full_url,
            f"https://api.github.com/repos/pingdotgg/t3code/releases/tags/v{self.version}",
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
