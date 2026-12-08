{ callPackage }:

callPackage ./build.nix {
  pname = "t3code";
  version = "0.1.15";
  srcHash = "sha512-qezH9xspj+PUAGBbyTN1cljxkw4U94NLW9zaz1nPXEThjYOrJEqKKHszIPy+h0alQxpXFqv+YNZNo3Aj2mZrAQ==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
