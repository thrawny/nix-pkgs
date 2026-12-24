{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.18-nightly.20261224.6733";
  srcHash = "sha512-JGUY9xBEYkaUVrda0HF8sSM9KFqa2byyX/9dlCibym5EaRilXm1VITWc5n3GaSHqMawTjdT6r3YsjOQ42NTabA==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
