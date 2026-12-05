{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.14-nightly.20261205.5772";
  srcHash = "sha512-Ckb9qfj9mmX6EnWn1Qm4HJelHOaycH5WRRMOl9hLlA/5ado5GoFY/mnWP1iXWw5KU4IQI493iD/4owOBOlKRPQ==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
