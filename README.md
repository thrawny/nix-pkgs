# thrawny-pkgs

Personal Nix package set for small or finicky packages that do not belong in dotfiles.

## Packages

- `t3code` / `t3` - Stable T3 Code CLI/server from the published npm artifact.
- `t3code-nightly` / `t3-nightly` - T3 Code CLI/server following npm's `nightly` tag.
- `t3code-desktop` - Pinned stable T3 Code desktop app (Linux x86_64).
- `t3code-desktop-nightly` - T3 Code desktop AppImage matching our nightly CLI/server release (Linux x86_64), with a separate launcher and icon. Updates are managed by Nix, not the app's self-updater.
- `posthog-cli` - PostHog CLI from the official release binaries.
- `portless` - Named development URLs with optional Tailscale sharing, using Node 24.
- `openclaw-codex-plugin` - OpenClaw's Codex runtime plugin, which nix-openclaw stopped packaging at 2026.12.2. Its version follows the gateway nix-openclaw ships, and it installs inside that gateway's extensions directory.

## Usage

```bash
nix build .#t3code
nix run .#t3code-nightly -- --version
nix run .#t3code-desktop-nightly
nix run .#posthog-cli -- --help
```

The nightly desktop and CLI/server can be installed together; the desktop package
only exports `t3code-desktop-nightly`, leaving `t3` to the CLI/server package.
Desktop execution uses an FHS environment and requires unprivileged user namespaces.
