{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.16-nightly.20261210.5992";
  srcHash = "sha512-gSijrv0HaQc2cqfS7v6w/PD7PjJH+H7m4FBgW8N/ODVOXbgyx4pIVi3KLKgzZ/CEQXJd0XNEcYQ2VcmVF2Wy7w==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
