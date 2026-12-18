{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.17-nightly.20261218.6418";
  srcHash = "sha512-ZRz+qDddymK4p/Zuf1sKYJyljk3NKTTSPK+SwjPszAsQpMEH+kMGcysGnzAmxlw98SSP8TH/pP6w3m+NXDDXwQ==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
