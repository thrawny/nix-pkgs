{ callPackage }:

callPackage ./build.nix {
  pname = "t3code";
  version = "0.1.17";
  srcHash = "sha512-nGpyzbhKXSThCnyObcOZ20DWXEImUH9oJ2lvw4pMS3xISaGOCdAsUWEKaHdI7/MQwFpUGC2BQnvMVP+tjrL/Mw==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
