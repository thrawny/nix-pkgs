{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.15-nightly.20261206.5825";
  srcHash = "sha512-S7r3H24P3Ge9rWy9j5llFhi4DdYghyYAyXdaaWoTPTu/mpiKZvrKwD8+FASCLItADDxtcKiGSqweszGu/Yh3tQ==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
