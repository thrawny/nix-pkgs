{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.19-nightly.20261227.6885";
  srcHash = "sha512-ToyTCxd/woFQfBTu1NQkRvz9sxaE15I+E1JNz58DQnpl9D6M5M2nJK44nhd5q80ceZMej+rws8n51+iJr0jHpQ==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
