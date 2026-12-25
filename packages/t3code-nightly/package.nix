{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.18-nightly.20261225.6787";
  srcHash = "sha512-DHKUWExVvd9jH7Qnj0tZMUhkNj987fnuik5rNnZkGr+z7UTLmlnL6O8EZc3pkhb2yeOzPNeqPHwVNEXyfhvM2Q==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
