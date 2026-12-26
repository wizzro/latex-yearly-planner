# latex-yearly-planner

PDF planner designed for e-ink devices.

See [discussions](https://github.com/kudrykv/latex-yearly-planner/discussions) for available planners and their variations.

### Documentation work in progress
I am planning to write more documentation on how to use it and build it on your own.
Spoiler alert: it won't be easy.
Anyhow, more info on this will come.

## Quick Start Guide
Here are the steps to quickly get the project up and running.

* Note: if you are here just for the planners you can find pre-generated
 planners in [2022-2032 Planners Discussions](https://github.com/kudrykv/latex-yearly-planner/discussions/57).

For the tinkerers, read on.

The following was tested with [POP_OS 22.04.1 LTS](https://pop.system76.com/) under [Virtualbox](https://www.virtualbox.org/) version 6.1

### Install Dependencies
1. [Go Language](https://go.dev/dl/)
2. [LaTex](https://miktex.org/download) & [PDFLaTeX](https://www.latex-project.org/get/)
3. From the project directory, run the following command after updating
 'PLANNER_YEAR' below. This should generate the PDF in the 'out' directory.
<code>PLANNER_YEAR=2022 \
PASSES=1 \
CFG="cfg/base.yaml,cfg/template_breadcrumb.yaml,cfg/sn_a5x.breadcrumb.default.yaml" \
NAME="sn_a5x.breadcrumb.default" \
./single.sh</code> 

[Source](https://github.com/kudrykv/latex-yearly-planner/discussions/34#discussioncomment-3128344)

4. Check the "out" directory for the 'pdf' planner. To move it to your device
, follow the manufacturer's instructions on how to load a PDF on your device.

If you encounter any problems related to '.sty' files you likely need to
 install some Latex related dependencies. Copying the error and search using
  your favorite search engine should get you on track to resolving the
   dependency issues. All the best!

### Translation

Set `TRANSLATION` to the name of a file in `translations`, without its extension: `czech`, `french`, `german`, `spanish`
or `turkish`. The script needs Python 3.9 or newer.

### Calendar events

`single.sh` can print the events of iCalendar (`.ics`) calendars on the daily, weekly and monthly pages.

1. Install the Python modules, or enter `nix develop`, which has them:

   ```bash
   pip install icalendar recurring-ical-events
   ```

2. Create `calendars.txt` in the project directory, with the address of one calendar per line. In Google Calendar, it is the
   "Secret address in iCal format" in the settings of the calendar. Anyone holding that address can read the calendar, so
   Git ignores this file.

3. Build the planner. This one is for the reMarkable 2, in French, with the events in Paris time:

   ```bash
   PLANNER_ICS="$(cat calendars.txt)" \
   TZ=Europe/Paris \
   PLANNER_YEAR=2027 \
   PASSES=2 \
   TRANSLATION=french \
   CFG="cfg/base.yaml,cfg/rm2.base.yaml,cfg/template_months_on_side.yaml,cfg/rm2.mos.default.yaml,cfg/rm2.mos.default.dailycal.yaml" \
   NAME="rm2.mos.default.dailycal.francais.2027" \
   ./single.sh
   ```

   The planner is `rm2.mos.default.dailycal.francais.2027.pdf`, in the project directory.

To try it without a calendar of your own, use `PLANNER_ICS=examples/calendar/demo.ics`, which has events in 2027.

| Variable | Meaning |
|---|---|
| `PLANNER_ICS` | Addresses or files of the calendars, separated by commas or whitespace. Leave it out for a planner without events. |
| `TZ` | Time zone of the events. Defaults to the one of the machine. |
| `PLANNER_YEAR` | Year of the planner. |
| `PASSES` | LaTeX passes. The layouts with the months on the side (`mos`) need 2. |
| `TRANSLATION` | Language. Leave it out for English. |
| `CFG` | Configuration files of the device and layout. `release.sh` lists the combinations. |
| `NAME` | Name of the PDF, without its extension. |

The build stops if a calendar cannot be read. Events are drawn over the page and never move anything else on it, so the
layout is the same after an update.

### Update the planner on a reMarkable

`update.sh` builds the planner with the events of `calendars.txt`, and replaces its PDF on the reMarkable. It keeps the
handwriting, which the reMarkable stores apart from the PDF. It goes through the reMarkable cloud, so the tablet needs no change.

1. Set up the calendar events as described above.
2. Enter `nix develop`, or install `pdfinfo`, from the `poppler-utils` package, and
   [rmapi](https://github.com/ddvk/rmapi/releases), an unofficial client for the reMarkable cloud. Old versions of rmapi lack
   `put --content-only`, which this needs.
3. Pair rmapi once with the code from <https://my.remarkable.com/device/remarkable>:

   ```bash
   rmapi
   ```

   It keeps a token that gives access to all your documents, so protect that machine.
4. Try it with a separate document. Write something in it on the tablet, let it sync, change an event and run this again:

   ```bash
   PLANNER_YEAR=2027 NAME=trial ./update.sh
   ```

5. Then update the real one. `NAME` and `FOLDER` must be the name and the folder of the planner on the tablet. By default they
   are `rm2.mos.default.dailycal.francais.<year>` and the top folder:

   ```bash
   PLANNER_YEAR=2027 ./update.sh
   ```

If it seems stuck, look at the last step it printed. `RMAPI_TRACE=1 rmapi -ni ls` tells whether rmapi itself reaches the cloud.
A step of `rmapi` is stopped after 10 minutes; `RMAPI_TIMEOUT` sets another number of seconds.

To run it every hour, add this to the crontab of a machine that stays on. Cron has a short `PATH`: set it so that it finds
Go, XeLaTeX, Python, `pdfinfo` and `rmapi`.

```
17 * * * * cd /path/to/latex-yearly-planner && PLANNER_YEAR=2027 ./update.sh
```

Close and reopen the planner on the tablet to see the new version. Let the tablet sync first if you wrote in it offline.

`update.sh` builds for the reMarkable 2, in French and in Paris time. Set `CFG`, `TRANSLATION` and `TZ` for something else.

Before replacing a planner, `sync.py` checks that its pages, their size and their link targets are the same, and refuses it otherwise. It keeps
the last 30 versions, handwriting included, in `backups/`, and downloads the planner again to check the upload.
Once you have written in a planner, do not change its layout: that check does not see every change, such as a moved line.

### Update the planner from a NixOS server

The flake has a NixOS module that runs `update.sh` from a systemd timer, every hour by default.

1. Add the flake to the configuration of the server, and import the module. Replace `myserver` with the name of the server:

   ```nix
   {
     inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
     inputs.remarkable-planner.url = "github:wizzro/latex-yearly-planner";

     outputs = { nixpkgs, remarkable-planner, ... }: {
       nixosConfigurations.myserver = nixpkgs.lib.nixosSystem {
         system = "x86_64-linux";
         modules = [
           ./configuration.nix
           remarkable-planner.nixosModules.default
           {
             services.remarkable-planner = {
               enable = true;
               calendarsFile = "/var/lib/secrets/calendars";
               # A separate document, to try it first. Remove it to update the real planner.
               name = "trial";
               year = 2027;
             };
           }
         ];
       };
     };
   }
   ```

2. On the server, create the file with the address of one calendar per line, readable by root only. A secret from sops-nix or
   agenix works too. Never write these addresses in the configuration: every user can read the Nix store.

   ```bash
   sudo install -D -m 600 /dev/null /var/lib/secrets/calendars && sudoedit /var/lib/secrets/calendars
   ```

3. Apply the configuration, then pair rmapi once with the code from <https://my.remarkable.com/device/remarkable>:

   ```bash
   sudo remarkable-planner-rmapi
   ```

4. Run it now, and read its log:

   ```bash
   sudo systemctl start remarkable-planner
   ```

   ```bash
   journalctl -u remarkable-planner -e
   ```

`systemctl list-timers remarkable-planner` shows the next run. The options are described in `nixos-module.nix`: `interval`,
`folder`, `timeZone`, `translation`, `configFiles` and more. `name` and `folder` must match the planner on the tablet.

`/var/lib/remarkable-planner` holds the token of rmapi, which gives access to all your documents, and the last 30 versions of
the planner in `backups`, handwriting included.

### Alternative install

Instead of installing the dependencies manually, this repository is defined as a Nix flake which specifies fixed versions of all the required dependencies. 

1. [Install Nix](https://nixos.org/download.html)
2. Build a planner pdf using `nix build`
3. Or, if you want to develop the code, enter a shell with all the dependencies present using `nix develop`
   
# Preview examples
<img src="https://github.com/kudrykv/latex-yearly-planner/blob/main/examples/pictures/sn_a5x.planner/01_annual.png" width="419"><img src="https://github.com/kudrykv/latex-yearly-planner/blob/main/examples/pictures/sn_a5x.planner/02_quarter.png" width="419"><img src="https://github.com/kudrykv/latex-yearly-planner/blob/main/examples/pictures/sn_a5x.planner/03_month.png" width="419"><img src="https://github.com/kudrykv/latex-yearly-planner/blob/main/examples/pictures/sn_a5x.planner/04_week.png" width="419"><img src="https://github.com/kudrykv/latex-yearly-planner/blob/main/examples/pictures/sn_a5x.planner/05_day.png" width="419"><img src="https://github.com/kudrykv/latex-yearly-planner/blob/main/examples/pictures/sn_a5x.planner/06_day_notes.png" width="419"><img src="https://github.com/kudrykv/latex-yearly-planner/blob/main/examples/pictures/sn_a5x.planner/07_day_reflect.png" width="419"><img src="https://github.com/kudrykv/latex-yearly-planner/blob/main/examples/pictures/sn_a5x.planner/08_todos_index.png" width="419"><img src="https://github.com/kudrykv/latex-yearly-planner/blob/main/examples/pictures/sn_a5x.planner/09_todos_page.png" width="419"><img src="https://github.com/kudrykv/latex-yearly-planner/blob/main/examples/pictures/sn_a5x.planner/10_notes_index.png" width="419"><img src="https://github.com/kudrykv/latex-yearly-planner/blob/main/examples/pictures/sn_a5x.planner/11_notes_page.png" width="419">
