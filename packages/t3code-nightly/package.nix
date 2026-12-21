{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.18-nightly.20261221.6587";
  srcHash = "sha512-AB0NUPduFtHqwInwxrB0Vz/MfhZyoR7kRa3ZXlrztDdIgWhqR2K4JpsFk7R6Bg48nt55q+ntura5F3T0FQPuvA==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
