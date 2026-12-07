{
  lib,
  stdenvNoCC,
  fetchurl,
  makeWrapper,
  nodejs_24,
  openssl,
  lsof,
  procps,
  tailscaleCommand ? "tailscale",
  proxyPortCommand ? null,
  extraEnvironment ? { },
}:

stdenvNoCC.mkDerivation (finalAttrs: {
  pname = "portless";
  version = "0.19.0";

  # Published JavaScript bundles all runtime dependencies. No npm installation
  # or lifecycle scripts are needed.
  src = fetchurl {
    url = "https://registry.npmjs.org/portless/-/portless-${finalAttrs.version}.tgz";
    hash = "sha512-jZA0QywbnspCb6oer17k1HGKUfzT35eWnSSWvBD7bpO9d4UQkJZ6rnjzHrmocFGC/pdi5rn4rdzPjXeDoT9Jig==";
  };

  nativeBuildInputs = [ makeWrapper ];
  dontBuild = true;

  installPhase = ''
    runHook preInstall
    mkdir -p "$out/lib/portless" "$out/bin"
    cp -r dist package.json "$out/lib/portless/"
    # A restricted adapter can replace the CLI on multi-user hosts without
    # granting every account full Tailscale operator privileges. The bundler
    # puts the Tailscale code in a chunk whose name changes each release, so
    # find it by content.
    tailscaleModules=$(grep -lF 'var TAILSCALE_BINARY = "tailscale";' "$out"/lib/portless/dist/*.js || true)
    if [ "$(printf '%s\n' "$tailscaleModules" | grep -c .)" -ne 1 ]; then
      echo "expected exactly one portless module defining TAILSCALE_BINARY, found: $tailscaleModules" >&2
      exit 1
    fi
    substituteInPlace "$tailscaleModules" \
      --replace-fail 'var TAILSCALE_BINARY = "tailscale";' 'var TAILSCALE_BINARY = ${builtins.toJSON tailscaleCommand};' \
      --replace-fail 'const maxAttempts = options.preferredPort === void 0 ? 3 : 1;' 'const maxAttempts = options.preferredPort === void 0 ? 32 : 1;'
    makeWrapper ${lib.getExe nodejs_24} "$out/bin/portless" \
      --add-flags "$out/lib/portless/dist/cli.js" \
      --prefix PATH : ${
        lib.makeBinPath (
          [
            openssl
            lsof
          ]
          ++ lib.optional stdenvNoCC.hostPlatform.isLinux procps
        )
      } \
      ${
        lib.concatStringsSep " \\\n      " (
          lib.mapAttrsToList (
            name: value: "--set-default ${lib.escapeShellArg name} ${lib.escapeShellArg value}"
          ) extraEnvironment
        )
      } \
      ${lib.optionalString (proxyPortCommand != null)
        "--run ${lib.escapeShellArg ''export PORTLESS_PORT="''${PORTLESS_PORT:-$(${proxyPortCommand})}"''}"
      }
    runHook postInstall
  '';

  doInstallCheck = true;
  installCheckPhase = ''
    runHook preInstallCheck
    export HOME="$TMPDIR/portless-home"
    export PORTLESS_PORT=21355 PORTLESS_TAILSCALE=0 PORTLESS_HTTPS=0 PORTLESS_SYNC_HOSTS=0
    mkdir -p "$HOME"
    "$out/bin/portless" --version | grep -Fx '${finalAttrs.version}'
    "$out/bin/portless" --help | grep -F -- '--tailscale'
    runHook postInstallCheck
  '';

  meta = {
    description = "Stable, named development URLs for humans and coding agents";
    homepage = "https://github.com/vercel-labs/portless";
    license = lib.licenses.asl20;
    mainProgram = "portless";
    platforms = lib.platforms.unix;
    sourceProvenance = with lib.sourceTypes; [ binaryBytecode ];
  };
})
