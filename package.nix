# Adapted from Nixpkgs' floorp-bin-unwrapped (MIT, see LICENSE).
{
  lib, stdenv, fetchurl, wrapGAppsHook3, autoPatchelfHook, patchelfUnstable,
  alsa-lib, curl, dbus-glib, gtk3, libxtst, libva, pciutils, pipewire,
  adwaita-icon-theme,
}:
let
  inherit (lib.importJSON ./sources.json) version sources;
  libName = "floorp-bin-${version}";
in
stdenv.mkDerivation {
  pname = "floorp-bin-unwrapped";
  inherit version;
  src = fetchurl sources.${stdenv.hostPlatform.system};

  nativeBuildInputs = [ wrapGAppsHook3 autoPatchelfHook patchelfUnstable ];
  buildInputs = [ gtk3 adwaita-icon-theme alsa-lib dbus-glib libxtst ];
  runtimeDependencies = [ curl pciutils libva.out ];
  appendRunpaths = [ "${pipewire}/lib" ];
  # Gecko's relrhack expects relocation data at fixed offsets.
  patchelfFlags = [ "--no-clobber-old-sections" ];

  installPhase = ''
    runHook preInstall
    cut -d@ -f1 application.ini | grep -Fx "Version=${version}"
    rm -f updater icons/updater.png updater.ini update-settings.ini
    dest="$out/lib/${libName}"
    mkdir -p "$out/bin" "$dest/distribution"
    cp -r . "$dest/"
    ln -s "$dest/floorp" "$out/bin/floorp"
    echo '{"policies":{"DisableAppUpdate":true}}' > "$dest/distribution/policies.json"
    runHook postInstall
  '';

  passthru = {
    inherit libName gtk3;
    binaryName = "floorp";
    applicationName = "Floorp";
    withFFmpeg = true;
    withGSSAPI = true;
  };

  meta = {
    description = "Floorp Stable browser";
    homepage = "https://floorp.app/";
    license = with lib.licenses; [ mpl20 mit ];
    platforms = builtins.attrNames sources;
    mainProgram = "floorp";
    sourceProvenance = [ lib.sourceTypes.binaryNativeCode ];
  };
}
