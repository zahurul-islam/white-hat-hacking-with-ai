# The yard: one invented company and more than 20 tools

This folder belongs to Chapters 22 to 26. Larkspur Mugs is invented, and so are its people, its orders and its attacker.

**The portal is vulnerable on purpose.** It listens only on 127.0.0.1. Never run it on a server, and never point these tools at a system that you do not own, unless you have written permission.

You can do all exercises without installing anything. Our own results are in `results/`.

| Path | What it is |
|---|---|
| `portal.py` | The staff portal on port 8088 and a small inner service on 8089, with six planted flaws. Start: `python3 -m yard.portal`, stop: Ctrl+C. Accounts: mara / tulip-41 and nils / anchor-77. [PORTAL.md](PORTAL.md) shows how to find by hand the two flaws that no tool found, marks your repair and has a sample report |
| `shop_app.py` and the other `shop_` files | The shop of the workshop "Secure the App That AI Wrote for You", vulnerable on purpose, with its checker and our repair. Start with [SHOP.md](SHOP.md) |
| `project/` | A small code project with bad habits, for the scanners of Chapter 24. Do not install or run it |
| `evidence/` | Two logs and a network recording of one night, a file from an infected desk, and the description of a server |
| `rules/` | Our own rules for Opengrep, Nuclei, Suricata, Sigma and YARA-X, and a small word list for ffuf |
| `results/` | What the tools reported on 27 December 2026. For 21 of the 23 tools, so you can follow without installing anything. The table below says which files we shortened. Your numbers for the package scanners will be higher, because their databases grow |
| `incident.py` | A night with an attacker chosen by chance, with a marker: `python3 -m yard.incident new` |
| `make_evidence.py` | Writes `evidence/` again. Change it to build a case of your own |

## Install

Take each tool from the page of its project, and check it first, as Chapter 24 shows: checksum, then signature. Put the files into one folder of your own. On Linux your distribution also has Nmap, tshark, Suricata and Lynis. On a Mac, `brew install` has nearly all of them. On Windows, use WSL.

| Tool | Version we used | Page |
|---|---|---|
| Nmap | 7.98 | https://nmap.org |
| httpx, Nuclei | 1.13.1, 3.11.1 | https://github.com/projectdiscovery |
| ffuf | 2.3.0 | https://github.com/ffuf/ffuf |
| ZAP (needs Java) | 2.17.1 | https://www.zaproxy.org |
| Trivy | 0.77.0 | https://github.com/aquasecurity/trivy |
| Syft, Grype | 1.58.0, 0.124.0 | https://github.com/anchore |
| OSV-Scanner | 2.8.1 | https://github.com/google/osv-scanner |
| Cosign | 3.1.7 | https://github.com/sigstore/cosign |
| Opengrep | 2.2.0 | https://github.com/opengrep/opengrep |
| Gitleaks | 8.30.1 | https://github.com/gitleaks/gitleaks |
| TruffleHog | 3.101.0 | https://github.com/trufflesecurity/trufflehog |
| Suricata, tshark | 8.0.3, 4.6.4 | https://suricata.io, https://www.wireshark.org |
| YARA-X | 1.25.0 | https://github.com/VirusTotal/yara-x |
| Lynis | 3.1.6 | https://cisofy.com/lynis |

The tools that are written in Python get an environment of their own. On
28 December 2026 their package pages asked for Python 3.11 or newer
(sigma-cli, Fickling) and for 3.10 to 3.12 (ModelScan), so take Python 3.11
or 3.12 for all of them:

```
python3.12 -m venv ../scan
../scan/bin/pip install bandit==1.9.4 zizmor==1.33.1 sigma-cli==4.2.0
../scan/bin/pip install pysigma-backend-sqlite==2.4.0
../scan/bin/pip install modelscan==0.8.8 fickling==0.1.13
```

## Run each tool, and read what it said

Start the portal in one terminal, and work in a second one, in the main
folder. Write new results into `work/`, which stays on your computer
(`mkdir -p work`). Each row below has one command and the file in
`results/` that holds what the tool said here. The last
column says how our file differs from what you will see on your screen.
"Same" means the same command, apart from the time and the place of the
new file.

Five tools need the portal running: Nmap, httpx, ffuf, Nuclei and ZAP.
Lynis and `ss` look at your own computer. The rest read files.

| Tool | Command | Result | Our file |
|---|---|---|---|
| Nmap | `nmap -sT -sV -p 8000-8100 -oX work/nmap.xml 127.0.0.1` | `results/nmap.xml` | same |
| httpx | `httpx -u http://127.0.0.1:8088 -title -status-code -web-server -duc` | `results/httpx.txt` | with `-silent` |
| ffuf | `ffuf -u http://127.0.0.1:8088/FUZZ -w yard/rules/words.txt -rate 20` | `results/ffuf.txt` | with `-noninteractive`, without the messages of the program |
| Nuclei (official) | `nuclei -u http://127.0.0.1:8088 -duc -ni -jsonl -o work/nuclei.jsonl` | `results/nuclei.json` | shortened: five fields for each finding |
| Nuclei (our rule) | `nuclei -u http://127.0.0.1:8088 -t yard/rules/settings-copy.yaml -duc -ni` | `results/nuclei-own.txt` | with `-silent -nc` |
| ZAP (needs Java) | `zap.sh -cmd -autorun "$PWD/yard/zap.yaml"` | `results/zap.json` | shortened: one entry for each finding, six fields |
| Cosign | `cosign verify-blob --certificate work/opengrep.cert --signature work/opengrep.sig --certificate-identity-regexp 'https://github.com/opengrep/.*' --certificate-oidc-issuer https://token.actions.githubusercontent.com work/opengrep` | `results/cosign.txt` | other file names, and a second run with a wrong name. Without two warnings about old options |
| Opengrep | `opengrep scan --config yard/rules/larkspur.yaml yard/project` | `results/opengrep.txt` | the findings only, without the messages of the program |
| Bandit | `bandit -r yard/project` | `results/bandit.txt` | with `-q -f custom` and a template: one line for each finding |
| Gitleaks | `gitleaks dir yard/project` | `results/gitleaks.txt` | with `-v --no-banner --no-color` |
| TruffleHog | `trufflehog filesystem yard/project --no-verification` | `results/trufflehog.txt` | shortened, with `--no-update` |
| Syft | `syft yard/project -o cyclonedx-json=work/sbom.json` | `results/sbom.json` | shortened: names, versions and addresses of the packages |
| Grype | `grype sbom:work/sbom.json` | `results/grype.json` | shortened: seven fields for each finding |
| OSV-Scanner | `osv-scanner scan source -r yard/project` | `results/osv-scanner.txt` | same, with the path of the folder shortened |
| Trivy (packages) | `trivy fs yard/project` | `results/trivy.txt` | with `--quiet` and a template: one line for each finding |
| Trivy (build file) | `trivy config yard/project` | `results/trivy-config.txt` | with `--quiet` and a template: one line for each finding |
| zizmor | `../scan/bin/zizmor --offline yard/project` | `results/zizmor.txt` | same |
| ModelScan | `modelscan -p work/models` | `results/modelscan.txt` | shortened: the summary and the finding |
| Fickling | `fickling --check-safety -p FILE.pkl` | `results/fickling.txt` | four runs, one for each file, with the exit number added |
| tshark | `tshark -r yard/evidence/traffic.pcap -Y "http.request"` | `results/tshark.txt` | the first five lines. See also `results/calls.txt` below |
| Suricata | `suricata -r yard/evidence/traffic.pcap -S yard/rules/larkspur.rules -l work -k none` | `results/suricata.txt` | same: Suricata writes it to `work/fast.log` |
| YARA-X | `yr scan yard/rules/larkupd.yar yard/evidence` | `results/yara-x.txt` | same |
| Sigma | `../scan/bin/sigma check yard/rules/login_error.yml` | `results/sigma.txt` | same |
| Sigma (query) | `../scan/bin/sigma convert -t sqlite --without-pipeline yard/rules/login_error.yml` | `results/sigma-query.txt` | same |
| Lynis | `lynis audit system --quick` | none kept, see below | none |
| ss | `ss -ltn` | none kept, see below | none |

The two rows without a result file read your own computer, so we keep
nothing: `ss -ltn` lists your own open ports for Chapter 22, and Lynis
checks the settings of your own machine. Run them yourself and read the
answer on your screen.

**Files for Cosign.** The command checks the program Opengrep, as Chapter
24 does. Load its three files first. The program is about 160 MB, and
these addresses are for Linux on a common PC:

```
from=https://github.com/opengrep/opengrep/releases/download/v2.2.0
curl -L -o work/opengrep "$from/opengrep_linux_x86"
curl -L -o work/opengrep.sig "$from/opengrep_linux_x86.sig"
curl -L -o work/opengrep.cert "$from/opengrep_linux_x86.cert"
```

**Files for ModelScan and Fickling.** Both read model files in the pickle
format. The folder `work/models` is not in the repository. This makes the
four small, harmless files of Chapter 24. It writes them and does not
load them:

```
python3 - <<'EOF'
import builtins, linecache, os, pathlib, pickle

class Call:                       # a pickle can say: call this function
    def __init__(self, function, word):
        self.order = function, (word,)
    def __reduce__(self):
        return self.order

folder = pathlib.Path("work/models")
folder.mkdir(parents=True, exist_ok=True)
for name, thing in {"numbers": [0.1, 0.2],
                    "system": Call(os.system, "echo hello"),
                    "print": Call(builtins.print, "hello"),
                    "linecache": Call(linecache.getlines, "x")}.items():
    (folder / f"{name}.pkl").write_bytes(pickle.dumps(thing))
EOF
```

For Fickling, write one of these names in the place of `FILE.pkl`, for
example `work/models/system.pkl`.

**`results/calls.txt`** is a second result of tshark. It has one line for
each web request in the recording: the time in seconds, who asked, and
who was asked. The function `beats` from Chapter 25 needs exactly this,
and `python3 -m live.run25` reads the file. This command makes it:

```
tshark -r yard/evidence/traffic.pcap -Y http.request -T fields \
    -e frame.time_epoch -e ip.src -e ip.dst > work/calls.txt
```

**The report of ZAP** arrives beside its plan, in `yard/zap.json`. Move it
to `work/` when ZAP has finished.

Some programs answer with an error number when they find something, for example Gitleaks and OSV-Scanner. This is on purpose: it stops a build. Kali Linux calls httpx `httpx-toolkit`, because a Python package has the same name.

Nuclei downloads its templates when it runs for the first time. Grype, Trivy and OSV-Scanner ask the internet for lists of known flaws. Those lists grow, so your numbers will be higher than ours. TruffleHog asks the service behind a key whether the key still works, unless you add `--no-verification`. Decide that before you run it on the code of a customer.

The reports of your own scan of your own computer say where it is weak. Do not send them to a model on the internet, and do not commit them to a shared repository.
