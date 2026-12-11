{
  lib,
  stdenvNoCC,
  fetchurl,
  nodejs_24,
}:

# nix-openclaw stopped packaging the Codex runtime plugin at OpenClaw 2026.12.2,
# when the npm release stopped bundling its dependencies. This package is the
# plugin root for one OpenClaw release. Install it under that gateway's
# dist-runtime/extensions/codex and link node_modules/openclaw to the gateway.
# sources.json pins the runtime dependencies the release does not bundle,
# without their optional dependencies. OpenClaw requires @openai/codex to be
# installed, but its platform binaries are optional and left out: set
# plugins.entries.codex.config.appServer.command to a Codex binary instead.
let
  sources = lib.importJSON ./sources.json;
  npmTarball =
    name: version: integrity:
    fetchurl {
      url = "https://registry.npmjs.org/${name}/-/${lib.last (lib.splitString "/" name)}-${version}.tgz";
      hash = integrity;
    };
  dependencies = lib.mapAttrsToList (name: dependency: {
    inherit name;
    src = npmTarball name dependency.version dependency.integrity;
  }) sources.dependencies;
in
stdenvNoCC.mkDerivation {
  pname = "openclaw-codex-plugin";
  inherit (sources) version;

  src = npmTarball "@openclaw/codex" sources.version sources.integrity;

  dontConfigure = true;
  dontBuild = true;

  installPhase = ''
    runHook preInstall
    cp -R . "$out"
    ${lib.concatMapStrings (dependency: ''
      mkdir -p "$out/node_modules/${dependency.name}"
      tar -xzf ${dependency.src} -C "$out/node_modules/${dependency.name}" --strip-components=1
    '') dependencies}
    runHook postInstall
  '';

  doInstallCheck = true;
  nativeInstallCheckInputs = [ nodejs_24 ];
  installCheckPhase = ''
    runHook preInstallCheck
    # Import every runtime dependency from the plugin root. Several load only
    # through dynamic imports, so importing dist/index.js alone would miss them.
    # @openai/codex is a command launcher with nothing to import.
    (cd "$out" && node --input-type=module -e '
      import { readFileSync } from "node:fs";
      const { dependencies } = JSON.parse(readFileSync("package.json", "utf8"));
      for (const name of Object.keys(dependencies)) {
        if (name !== "@openai/codex") await import(name);
      }
    ')
    grep -q '"id": *"codex"' "$out/openclaw.plugin.json"
    grep -q '"version": *"${sources.version}"' "$out/package.json"
    test -s "$out/dist/index.js"
    ${lib.concatMapStrings (dependency: ''
      test -s "$out/node_modules/${dependency.name}/package.json"
    '') dependencies}
    runHook postInstallCheck
  '';

  # The OpenClaw gateway release this plugin must be installed into. Hotfix
  # gateways run plugins published at the base version.
  passthru.openclawVersion = sources.openclawVersion;

  meta = {
    description = "Codex runtime plugin for an OpenClaw gateway of the same version";
    homepage = "https://github.com/openclaw/openclaw";
    license = lib.licenses.mit;
    platforms = lib.platforms.unix;
    sourceProvenance = with lib.sourceTypes; [ binaryBytecode ];
  };
}
