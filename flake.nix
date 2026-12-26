{
  description = "Install latex reqs";

  inputs.flake-utils.url = "github:numtide/flake-utils";

  outputs = { self, nixpkgs, flake-utils }:
    flake-utils.lib.eachDefaultSystem (system:
      let
        pkgs = nixpkgs.legacyPackages.${system};

        # Build the plannergen as a binary using fixed input versions
        # This means that the subsequent pdf generation does not need internet access
        # and is therefore a "pure" nix output
        plannergen = pkgs.buildGoModule {
          src = self;
          name = "plannergen";
          vendorHash = "sha256:F3cln/CPSAonLTCvjSCMHhrzEQgWIOWw0vWwb6BG+pI=";
        };

        # Go is packaged into the devShell for developing the package, 
        # but is not used for the "nix build" outputs - these use the pre-built
        # binary instead
        goDeps = [
          pkgs.go
        ];

        # Dependencies for building the latex files
        texDeps = with pkgs; [
          libuuid # for the "rev" utility
          ps # Used by build.sh
          # used in the build scripts; events.py needs the modules
          (python3.withPackages (ps: with ps; [
            icalendar
            recurring-ical-events
          ]))
          (texliveSmall.withPackages (ps: with ps; [
            metafont
            xcolor
            pgf
            wrapfig
            makecell
            multirow
            leading
            marginnote
            adjustbox
            multido
            varwidth
            blindtext
            setspace
            ifmtarg
            extsizes
            dashrule
          ]))
        ];

        # Dependencies of sync.py
        syncDeps = [
          pkgs.poppler-utils # pdfinfo
          pkgs.rmapi
        ];
      in
      rec
      {
        devShell = pkgs.mkShell {
          shellHook = ''
            unset GOPATH
            unset GOROOT
            unset GO_VERSION
          '';
          buildInputs = [
            pkgs.nixpkgs-fmt # utility for pretty formatting of .nix files
          ] ++ syncDeps ++ goDeps ++ texDeps;
        };

        defaultPackage = pdfs;

        # update.sh with everything it needs, for the NixOS module.
        # The scripts write next to themselves, so each run works on a temporary copy.
        packages.remarkable-planner = pkgs.writeShellApplication {
          name = "remarkable-planner";
          passthru = { inherit (pkgs) rmapi; };
          runtimeInputs = texDeps ++ syncDeps ++ [ plannergen pkgs.bash pkgs.coreutils pkgs.util-linux ];
          text = ''
            work="$(mktemp -d)"
            trap 'rm -rf "$work"' EXIT
            cp -r ${self}/. "$work"
            chmod -R u+w "$work"
            mkdir -p "$work/out"
            export PLANNERGEN_BINARY=plannergen
            export BACKUP_DIR="''${BACKUP_DIR:-$PWD/backups}"
            bash "$work/update.sh"
          '';
        };

        pdfs = pkgs.stdenv.mkDerivation
          {
            name = "pdfs";
            # Minimal set of dependencies to build the pdfs
            # Latex, "rev" and the built plannergen binary
            buildInputs = texDeps ++ [ plannergen ];
            PLANNER_YEAR = 2023;
            src = "${self}";
            buildCommand = ''
              cp -r $src/* .
              patchShebangs .
              chmod -R 770 *
              chmod +x *.sh
              PLANNERGEN_BINARY=plannergen eval $PWD/build.sh
              mkdir $out
              cp *.pdf $out/.
            '';
          };

      }
    ) // {
      nixosModules.default = import ./nixos-module.nix self;
    };
}
