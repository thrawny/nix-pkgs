{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.18-nightly.20261223.6683";
  srcHash = "sha512-IssE7axoClFJlHadc0iXLXFVUVB3A9ic5ouBYQJsMlsmnjdQYWd9Tn7teaxuhjy5N+IJyxp4S6cnCAX1oMd8eg==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
