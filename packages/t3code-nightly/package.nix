{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.17-nightly.20261214.6183";
  srcHash = "sha512-CsfNwQqfjUBj9uPubMEL8ac25M1kVe/fDdJIn29FXeAH/0d1nS0ZdtFy9TknOJAsYVrQGp2q4fIsP2c0u0m7WQ==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
