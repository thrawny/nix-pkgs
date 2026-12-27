{ callPackage }:

callPackage ./build.nix {
  pname = "t3code";
  version = "0.1.18";
  srcHash = "sha512-7jGE8L5rCxCWah6BTGIokRDrneA1VL1w4cry8Tvb/kyMCYXuUmW5sURiNn2VYvtj/z3Gz/vSFL53VqtuShbpxg==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
