{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.14-nightly.20261203.5651";
  srcHash = "sha512-yC4VJzzvIe0T+mj/i7K+zz4jyFwpfyEonKou37otO/a8Q+h1ySpxg5HCW44roHjajjarjYLi9DfUHdHWJB97mA==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
