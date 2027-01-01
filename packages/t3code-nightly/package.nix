{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.19-nightly.20270101.7146";
  srcHash = "sha512-3UzNL/kAICz5WQAs33YOe5zZjpdyZH61BOrfNy9ft2Xpk8RBNJDj4MzcASWZ8PWVnHJbqnvYJlGXYxG3hgtlDQ==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
