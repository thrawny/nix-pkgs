{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.19-nightly.20261230.7045";
  srcHash = "sha512-WPxNAM4TbO9tvZH2WRI3R6e4JOwmaPduyvTlnWWqE9IYNOiWr5RNvd1KmQNVPQ5WZHrdUUydqcNgSr08KvYXMA==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
