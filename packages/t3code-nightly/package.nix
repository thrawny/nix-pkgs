{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.18-nightly.20261220.6517";
  srcHash = "sha512-bJjY3SAsbV3aEtHwQQkWnFCJSwDE6Qj0fWY+ovUHBWiXUpfWGFUM1EVKro26W2/QqMUPv9oYh8j5cT7+f0ZY+A==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
