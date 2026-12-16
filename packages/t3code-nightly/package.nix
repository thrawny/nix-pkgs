{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.17-nightly.20261216.6303";
  srcHash = "sha512-K7l0sOAOkHX5kWUGla+sC3XzwRlllQYMJ+YHWkYYNUiVgEaoLQW7P8J1sbLd2+b388wrGZm6HcBbbyI8un/ZNw==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
