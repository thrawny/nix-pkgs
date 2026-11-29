{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.14-nightly.20261129.5452";
  srcHash = "sha512-GtLlNNZaQToPpOMImTCJ4hw0uNpyv403bPhEyYmmF+CRQCgrarBtpcCvUtNOnc/SQiNrj+Yr4ec82u3oimMx4g==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
