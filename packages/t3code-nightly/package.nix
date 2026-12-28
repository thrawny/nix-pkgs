{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.19-nightly.20261228.6939";
  srcHash = "sha512-VY1yo4UD1+mRcbohbbBLdgfGWDgHzY3lCxz/AlwQ1qHmGQOZzBs5juwdXRlJiPj7yg4/u1WntvxQquh285LgQg==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
