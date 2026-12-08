{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.16-nightly.20261208.5927";
  srcHash = "sha512-jjjqc5sNZ5xpqeVCjGZ9eGKY2FZ45AHw0sEVYtqyRydAeZxARxKFgPmbaLh1u35mBUXVepSIAEiqXMX4TggDxQ==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
