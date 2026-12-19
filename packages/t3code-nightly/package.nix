{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.18-nightly.20261219.6478";
  srcHash = "sha512-rBaN3ltmoddJlMIen47q4ZG/XeOvdnLZO7epPb1B94E4UlH0Lid1GYHPI1EgFmI2kvBemJDNKgRRrAdBa7LUTg==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
