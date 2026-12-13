{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.17-nightly.20261212.6133";
  srcHash = "sha512-e+XwoVlmawRfjAI5plbsff22zl942topLt9p2+5xGg4RuopC98if9HcyxOBB4bdEIFGA0F6QZQBOXd0gn6fXog==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
