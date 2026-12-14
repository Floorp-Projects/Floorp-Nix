# Floorp Stable for Nix

This flake packages the official Floorp Linux binaries for `x86_64-linux` and
`aarch64-linux`. Enable `nix-command` and `flakes` in Nix. Browser updates
are disabled by policy. Upgrade through Nix and restart Floorp to apply updates.

## Run or install

From a checkout, run `nix run .`. Once published under Floorp-Projects/Floorp-Nix,
use the following commands.

```sh
nix run github:Floorp-Projects/Floorp-Nix
nix profile install github:Floorp-Projects/Floorp-Nix#floorp
nix profile list
nix profile upgrade floorp
```

Use the name from `nix profile list` if Nix assigned a different name.

## NixOS and Home Manager

Add the input to your configuration flake and include `floorp` in its outputs
arguments. Pass it through `specialArgs = { inherit floorp; };` in
`nixpkgs.lib.nixosSystem` or `extraSpecialArgs = { inherit floorp; };` in
`home-manager.lib.homeManagerConfiguration`.

```nix
inputs.floorp.url = "github:Floorp-Projects/Floorp-Nix";
```

For NixOS, add a module like this.

```nix
{ pkgs, floorp, ... }:
{
  environment.systemPackages = [ floorp.packages.${pkgs.stdenv.hostPlatform.system}.default ];
}
```

For Home Manager, use this module.

```nix
{ pkgs, floorp, ... }:
{
  home.packages = [ floorp.packages.${pkgs.stdenv.hostPlatform.system}.default ];
}
```

Run `nix flake update floorp` in your configuration directory, then apply with
`sudo nixos-rebuild switch --flake .#HOST` or `home-manager switch --flake .#USER`.
Replace HOST or USER with your configuration name.

## Release automation

Use `main` as the default branch. Enable GitHub Actions, native Linux x64 and
Arm64 runners, and allow the publish job to push to main. Subscribe maintainers
to failed Actions runs in GitHub notification settings.

After both Stable archives have been published, Floorp dispatches
`build.yml` on `main` with the exact version (e.g. `12.21.5`).
Floorp passes the same `UPDATE_SERVER_TOKEN` used for Updates and Portable
as the reusable workflow input `NIX_ACTIONS_TOKEN`. The shared token needs
Actions read and write access to Floorp-Projects/Floorp-Nix.
The caller waits for the
returned run ID in parallel with Portable. PPA does not depend on Nix.
To retry manually, use the Actions tab or run

```sh
gh workflow run build.yml -R Floorp-Projects/Floorp-Nix --ref main -f version=12.21.5
```

The updater fetches the matching public tag and validates both
URLs and GitHub SHA-256 digests. Each native runner builds the same candidate
with Nix hash verification and tests headless rendering. Only after both pass
does the publish job commit sources.json. A concurrent change to main prevents
a stale push. Re-run via Actions after resolving failures. Downgrades and
replaced assets at an existing version require manual review. Require both
verify jobs for human pull requests. Review nixpkgs lock updates separately.

## Local checks

```sh
python3 -B -m unittest
python3 update.py 12.21.5  # replace with the requested Stable version
nix flake check --all-systems --no-update-lock-file
nix build -L
./smoke.sh ./result
```

The smoke test uses Bash, coreutils, grep and file. Run the build and smoke
test on each supported architecture.

## Attribution

package.nix adapts the MIT-licensed Nixpkgs floorp-bin-unwrapped derivation
removed in [Nixpkgs PR 594421](https://github.com/NixOS/nixpkgs/pull/594421).
See LICENSE for the original notice. The downloaded browser retains its
[upstream licenses](https://github.com/Floorp-Projects/Floorp#license).
