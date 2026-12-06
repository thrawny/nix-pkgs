{ callPackage }:

callPackage ./build.nix {
  pname = "t3code";
  version = "0.1.14";
  srcHash = "sha512-laiVR50veJUfu1LDAHEhiBZQ2tfqdW5cw2ypCOM/w62VCUHTW8G9t8W6UYZBUlXfjKUHynpTguJ+890L4tfRLQ==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
