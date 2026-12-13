{ callPackage }:

callPackage ./build.nix {
  pname = "t3code";
  version = "0.1.16";
  srcHash = "sha512-OYz0RAdFQosoufYy9wHMN/d2rR3T9KXPDolC/UJd5RwRe5HXElBNgWwXE9B+KSP0keJ6q+eDFi1gDRDxxZ1gSw==";
  releaseSourcesFile = ./release-sources.json;
  packageJsonFile = ./package.json;
  packageLockFile = ./package-lock.json;
}
