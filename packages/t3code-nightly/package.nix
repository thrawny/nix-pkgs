{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.16-nightly.20261212.6093";
  srcHash = "sha512-cUZPXy1S5gpI5gpCpklKUXiXe355I8MC0modVKjU/Rj8vuYesjI9nZM/vvfktaE5KT3qzYvlJIqwTeZhC4ESKg==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
