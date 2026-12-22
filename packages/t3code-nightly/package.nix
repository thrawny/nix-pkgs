{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.18-nightly.20261222.6627";
  srcHash = "sha512-jVcpY7d6wc2Fo81Pti5zkAf9ZVdkoamPw2GDxVNPmxgo8loqOp/YaTKC91LnrSutk8ke8+hxXb8392RxzMyO1Q==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
