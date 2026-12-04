{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.14-nightly.20261204.5719";
  srcHash = "sha512-YByRLi7Dgo9HMH9zb9iMUNiiyS7MrsT30+ld/mUWB0lTFgoyHRT5GOAUkO61ufYp5oKtgnvrU72DQEmD65212Q==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
