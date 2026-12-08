{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.15-nightly.20261208.5887";
  srcHash = "sha512-fBK9nUtT4qgBh7eC1RUtGRkkovwjwZVqiuMezTt1FKWc7LXb3qHj2Pz6pZuwSNcQSlieLDKFa6HW1wsWjdKMKg==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
