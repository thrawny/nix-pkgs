{ callPackage }:

callPackage ../t3code/build.nix {
  pname = "t3code-nightly";
  version = "0.1.19-nightly.20270101.7137";
  srcHash = "sha512-76Fq4I+d1OoxQ/7Jpde/xQQdIsyF0FhGdX0HwLeFbyNX3cMyiJ1WQW60NV0TUiVHI8rEfmOxcs0G+wDzzom/3w==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
