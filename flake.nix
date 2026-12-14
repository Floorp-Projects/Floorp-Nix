{
  description = "Floorp Stable for Linux";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { nixpkgs, ... }: {
    packages = nixpkgs.lib.genAttrs [ "x86_64-linux" "aarch64-linux" ] (system:
      let
        pkgs = nixpkgs.legacyPackages.${system};
        unwrapped = pkgs.callPackage ./package.nix { };
      in rec {
        floorp = pkgs.wrapFirefox unwrapped {
          pname = "floorp";
          extraPolicies.DisableAppUpdate = true;
        };
        default = floorp;
      });
  };
}
