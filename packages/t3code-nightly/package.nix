{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.14-nightly.20261130.5508";
  srcHash = "sha512-LUeBSbe0NCDojthbWsihIIKvafnFSTLTa1AUPHgIZmgNiti+5//gpEH/jTkCzQzAtEQs9ZA4gNT2/rYQALqmlg==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
