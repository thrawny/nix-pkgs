{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.16-nightly.20261211.6042";
  srcHash = "sha512-UQM1DT3veodTIXXNSDiiUjZMXqz+Px37iYx6JYq+j2ecZAtN2x9D+3bs2b+JvL/rGFa8VfeQ8k48jTqGOXN4hA==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
