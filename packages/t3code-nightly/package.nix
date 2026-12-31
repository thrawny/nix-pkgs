{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.19-nightly.20261231.7085";
  srcHash = "sha512-VyMLzQrBGe9IJH2H8PA1SWLJmoIOIeARxspKjXo3IRxeGKTOElxiYOD1bcUBCud/C0ukmtDwMIsGszv3wnUseA==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
