# NixOS module: updates the planner on a reMarkable on a schedule. See the README.
self:
{ config, lib, pkgs, ... }:
let
  cfg = config.services.remarkable-planner;
  user = "remarkable-planner";
  stateDir = "/var/lib/remarkable-planner";

  # rmapi with the account of the service, to pair it and to look at the documents.
  rmapi = pkgs.writeShellScriptBin "remarkable-planner-rmapi" ''
    if [ "$(id -u)" -ne 0 ]; then
      echo "Run this as root" >&2
      exit 1
    fi
    cd ${stateDir}
    exec ${pkgs.util-linux}/bin/runuser -u ${user} -- env \
      HOME=${stateDir} XDG_CACHE_HOME=${stateDir}/cache RMAPI_CONFIG=${stateDir}/rmapi.conf \
      ${cfg.package.rmapi}/bin/rmapi "$@"
  '';
in
{
  options.services.remarkable-planner = {
    enable = lib.mkEnableOption "the scheduled update of a planner on a reMarkable";

    package = lib.mkOption {
      type = lib.types.package;
      default = self.packages.${pkgs.stdenv.hostPlatform.system}.remarkable-planner;
      defaultText = lib.literalExpression "remarkable-planner from this flake";
      description = "Package that builds and uploads the planner.";
    };

    calendarsFile = lib.mkOption {
      type = lib.types.str;
      example = "/run/secrets/calendars";
      description = ''
        File on the server with the address of one calendar per line. These addresses are secrets, so this is a string:
        a Nix path would be copied to the store, which every user can read. Only root needs to be able to read the file.
      '';
    };

    year = lib.mkOption {
      type = lib.types.nullOr lib.types.ints.positive;
      default = null;
      example = 2027;
      description = "Year of the planner. With null, the current one: a new planner is added every January 1st.";
    };

    name = lib.mkOption {
      type = lib.types.nullOr lib.types.str;
      default = null;
      example = "trial";
      description = "Name of the planner on the tablet. With null, rm2.mos.default.dailycal.francais.<year>.";
    };

    folder = lib.mkOption {
      type = lib.types.str;
      default = "/";
      example = "/Planner";
      description = "Folder of the planner on the tablet.";
    };

    interval = lib.mkOption {
      type = lib.types.str;
      default = "hourly";
      example = "*-*-* 06..22:00:00";
      description = "When to update the planner, as a systemd calendar expression (see systemd.time(7)).";
    };

    timeZone = lib.mkOption {
      type = lib.types.str;
      default = "Europe/Paris";
      description = "Time zone of the events.";
    };

    translation = lib.mkOption {
      type = lib.types.str;
      default = "french";
      description = "Language, as the name of a file in translations. Empty for English.";
    };

    configFiles = lib.mkOption {
      type = lib.types.listOf lib.types.str;
      default = [
        "cfg/base.yaml"
        "cfg/rm2.base.yaml"
        "cfg/template_months_on_side.yaml"
        "cfg/rm2.mos.default.yaml"
        "cfg/rm2.mos.default.dailycal.yaml"
      ];
      description = "Configuration of the device and layout. Do not change it for a planner you have written in.";
    };
  };

  config = lib.mkIf cfg.enable {
    users.users.${user} = {
      isSystemUser = true;
      group = user;
      home = stateDir;
    };
    users.groups.${user} = { };

    # Before the first run too, to pair rmapi.
    systemd.tmpfiles.rules = [ "d ${stateDir} 0700 ${user} ${user} -" ];

    environment.systemPackages = [ rmapi ];

    systemd.services.remarkable-planner = {
      description = "Update the planner on the reMarkable";
      wants = [ "network-online.target" ];
      after = [ "network-online.target" ];

      environment = {
        HOME = stateDir;
        XDG_CACHE_HOME = "${stateDir}/cache";
        RMAPI_CONFIG = "${stateDir}/rmapi.conf";
        BACKUP_DIR = "${stateDir}/backups";
        PLANNER_VERBOSE = "1";
        TZ = cfg.timeZone;
        TRANSLATION = cfg.translation;
        CFG = lib.concatStringsSep "," cfg.configFiles;
        FOLDER = cfg.folder;
      }
      // lib.optionalAttrs (cfg.year != null) { PLANNER_YEAR = toString cfg.year; }
      // lib.optionalAttrs (cfg.name != null) { NAME = cfg.name; };

      script = ''
        PLANNER_ICS="$(cat "$CREDENTIALS_DIRECTORY/calendars")"
        export PLANNER_ICS
        exec ${lib.getExe cfg.package}
      '';

      serviceConfig = {
        Type = "oneshot";
        User = user;
        Group = user;
        LoadCredential = "calendars:${cfg.calendarsFile}";
        StateDirectory = "remarkable-planner";
        StateDirectoryMode = "0700";
        TimeoutStartSec = "1h";
        Nice = 10;
        IOSchedulingClass = "idle";

        CapabilityBoundingSet = "";
        LockPersonality = true;
        NoNewPrivileges = true;
        PrivateDevices = true;
        PrivateTmp = true;
        ProtectClock = true;
        ProtectControlGroups = true;
        ProtectHome = true;
        ProtectHostname = true;
        ProtectKernelLogs = true;
        ProtectKernelModules = true;
        ProtectKernelTunables = true;
        ProtectProc = "invisible";
        ProtectSystem = "strict";
        RestrictAddressFamilies = [ "AF_INET" "AF_INET6" "AF_UNIX" ];
        RestrictNamespaces = true;
        RestrictRealtime = true;
        RestrictSUIDSGID = true;
        SystemCallArchitectures = "native";
        UMask = "0077";
      };
    };

    systemd.timers.remarkable-planner = {
      description = "Update the planner on the reMarkable on a schedule";
      wantedBy = [ "timers.target" ];
      timerConfig = {
        OnCalendar = cfg.interval;
        RandomizedDelaySec = "5min";
        # Catch up after the server was off.
        Persistent = true;
      };
    };
  };
}
