{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.17-nightly.20261217.6373";
  srcHash = "sha512-BtnQ+kS0xrmK0SSCgEo3efur5uMlJOMG4YSMH9WWR8dPStEYQkxZGRsxaFKLqLeiSO0yv90CMNyMa6LRrJIweA==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
