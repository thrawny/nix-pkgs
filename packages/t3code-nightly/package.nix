{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.17-nightly.20261216.6329";
  srcHash = "sha512-pvhYl/oJlVeMfkZYZdQxlqextfcbW1GJPLINXWVhIKY54bX4o2NViPxbrcPGc+ogKYgEISGvM2vfGNBtUMZGSQ==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
