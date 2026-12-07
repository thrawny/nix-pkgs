{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.15-nightly.20261207.5851";
  srcHash = "sha512-YUT7pUCprF9TLchDOfFwkXf2gQ3KCZNNdXaYZ2eS/ShzQFF35fMjRw0YM/0/Ccgk3HzSSumE6CsRjCzFCfvgQg==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
