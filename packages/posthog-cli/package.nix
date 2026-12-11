{
  lib,
  stdenv,
  fetchurl,
  autoPatchelfHook,
  cacert,
  makeWrapper,
  nodejs_24,
  zlib,
}:

let
  version = "0.20.2";
  platform =
    {
      x86_64-linux = {
        target = "x86_64-unknown-linux-gnu";
        hash = "sha256-hQ8oyXcBGRUwqzh0/1YdwAGZgQBF1oOIv6gxKO52RGE=";
      };
      aarch64-linux = {
        target = "aarch64-unknown-linux-gnu";
        hash = "sha256-F8Yl4LHcomntJSiZ/qrOqsGXFUi9yLIKsAG8MujQyZg=";
      };
      x86_64-darwin = {
        target = "x86_64-apple-darwin";
        hash = "sha256-kchJrZHIy6fUMaO4mGFWvZZ7hSS4rzy1m3jucrQptgc=";
      };
      aarch64-darwin = {
        target = "aarch64-apple-darwin";
        hash = "sha256-bFxt2k1087H8qpI0Fa1L05iz7PeBqQEX4B8Ks2eg4FY=";
      };
    }
    .${stdenv.hostPlatform.system};
in
stdenv.mkDerivation {
  pname = "posthog-cli";
  inherit version;

  src = fetchurl {
    url = "https://github.com/PostHog/posthog/releases/download/posthog-cli%2Fv${version}/posthog-cli-${platform.target}.tar.gz";
    inherit (platform) hash;
  };

  sourceRoot = "posthog-cli-${platform.target}";

  nativeBuildInputs = [
    makeWrapper
  ]
  ++ lib.optionals stdenv.hostPlatform.isLinux [ autoPatchelfHook ];
  buildInputs = lib.optionals stdenv.hostPlatform.isLinux [
    stdenv.cc.cc
    zlib
  ];

  installPhase = ''
    runHook preInstall

    install -Dm755 posthog-cli "$out/bin/posthog-cli"
    cp -r lib "$out/lib"

    wrapProgram "$out/bin/posthog-cli" \
      --set-default POSTHOG_API_CLI_PATH "$out/lib/posthog-api-cli.mjs" \
      --prefix PATH : ${lib.makeBinPath [ nodejs_24 ]}

    runHook postInstall
  '';

  doInstallCheck = true;
  installCheckPhase = ''
    runHook preInstallCheck
    SSL_CERT_FILE=${cacert}/etc/ssl/certs/ca-bundle.crt \
      "$out/bin/posthog-cli" api --agent-help >/dev/null
    runHook postInstallCheck
  '';

  meta = {
    description = "Command-line interface for PostHog";
    homepage = "https://github.com/PostHog/posthog/tree/master/cli";
    license = lib.licenses.mit;
    mainProgram = "posthog-cli";
    platforms = [
      "x86_64-linux"
      "aarch64-linux"
      "x86_64-darwin"
      "aarch64-darwin"
    ];
    sourceProvenance = with lib.sourceTypes; [ binaryNativeCode ];
  };
}
