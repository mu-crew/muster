{
  description = "muster: Pick a tmux or Rex session or an agent on any machine murmur sees.";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";

  outputs =
    { self, nixpkgs }:
    let
      packageJson = builtins.fromJSON (builtins.readFile ./package.json);

      muster-package =
        {
          lib,
          stdenvNoCC,
          bash,
          python3,
        }:
        stdenvNoCC.mkDerivation {
          pname = "muster";
          version = packageJson.version;

          src = lib.fileset.toSource {
            root = ./.;
            fileset = lib.fileset.unions [
              ./bin/muster
              ./muster.tmux
              ./package.json
              ./README.md
              ./LICENSE
            ];
          };

          buildInputs = [
            bash
            python3
          ];

          installPhase = ''
            runHook preInstall
            mkdir -p $out/bin
            install -m 755 bin/muster $out/bin/muster
            install -m 755 muster.tmux $out/muster.tmux
            install -m 644 README.md LICENSE $out/
            runHook postInstall
          '';

          # Full unittest suite runs via `nix develop` in CI; smoke-test the
          # installed CLI here.
          doInstallCheck = true;
          installCheckPhase = ''
            runHook preInstallCheck
            $out/bin/muster --help >/dev/null
            runHook postInstallCheck
          '';

          meta = {
            description = "Pick a tmux or Rex session or an agent on any machine murmur sees";
            homepage = "https://github.com/mu-crew/muster";
            license = lib.licenses.mit;
            mainProgram = "muster";
            platforms = lib.platforms.unix;
          };
        };

      inherit (nixpkgs) lib;
      systems = lib.systems.flakeExposed;
      forAllSystems = lib.genAttrs systems;
      nixpkgsFor = forAllSystems (system: nixpkgs.legacyPackages.${system});
    in
    {
      checks = forAllSystems (system: {
        inherit (self.packages.${system}) muster;
      });

      devShells = forAllSystems (
        system:
        let
          pkgs = nixpkgsFor.${system};
        in
        {
          default = pkgs.mkShell {
            packages = [
              pkgs.python3
              pkgs.ruff
              pkgs.ty
              pkgs.git
              pkgs.tmux
              pkgs.fzf
            ];
          };
        }
      );

      formatter = forAllSystems (system: nixpkgsFor.${system}.nixfmt);

      packages = forAllSystems (
        system:
        let
          muster = nixpkgsFor.${system}.callPackage muster-package { };
        in
        {
          inherit muster;
          default = muster;
        }
      );

      overlays.default = final: _: {
        muster = final.callPackage muster-package { };
      };
    };
}
