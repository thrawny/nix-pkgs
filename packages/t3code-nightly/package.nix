{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.17-nightly.20261215.6253";
  srcHash = "sha512-cDrs1RFc7SO4Wlnp6Ij7wvVq/1QRsUDWXc7ME+YWuQ8Of18ZiRP4pyTgjFwlGLZsOr/Mdc2p62kdYTUxTzbeXg==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
