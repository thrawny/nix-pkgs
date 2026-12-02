{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.14-nightly.20261202.5597";
  srcHash = "sha512-id9mVqPNGoiIOEPmDnScbkJzVeAcN2Uit6Y/i1hZD7QNjuM8TEDKeV7Ja/A8XPf7inCpPsDIXEOCYibjrXYoMw==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
