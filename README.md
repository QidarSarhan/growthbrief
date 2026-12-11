# GrowthBrief

GrowthBrief v0.1.0 is a tool that turns a manually transcribed growth brief into a GrowthBrief report, a
ranked 30-day plan, a supplied-page SEO check, a supplied-excerpt competitor
brief, an ad draft, a Claim Ledger, and a manual scorecard.

## Run from a checkout

Target runtimes are Python 3.11 through 3.13 on Windows and Linux. Runtime
compatibility is **UNPROVEN**. With the checkout as the working directory:

```sh
python3 -I skills/growthbrief/scripts/growthbrief.py validate examples/synthetic-brief.json
python3 -I skills/growthbrief/scripts/growthbrief.py plan examples/synthetic-brief.json -o sample-plan
python3 -I skills/growthbrief/scripts/growthbrief.py demo -o sample-demo
```

On Windows, replace `python3 -I` with `py -3 -I`. Choose new output directory
names with existing parents. Text output escapes path characters the active
encoding cannot represent. Add `--format json` for structured results.
Exit 0 means completion, including UNPROVEN findings. Exit 2 indicates a usage,
validation, or I/O error.

Open `30-day-plan.md` for the first move and weekly checklist, `ad-copy.md` for
the human-review draft, and `claim-ledger.md` or `claim-ledger.json` for
provenance and UNPROVEN claims. `scorecard.csv` leaves unknown measurements
blank. `growthbrief.md`, `seo-audit.md`, and `competitor-brief.md` provide
the working context and supplied-data checks. The [synthetic excerpt](docs/demo/growthbrief-output.txt)
shows expected results. First-run timing and executed demo parity are **UNPROVEN**.

## Use the skill

Invoke `$growthbrief Create my 30-day growth plan from <brief-path>`.
Transcribe only approved facts from a legacy workflow. Remove credentials
and sensitive records before sharing anything with an agent. Review the
[brief format](skills/growthbrief/references/input-format.md) and
[limits](skills/growthbrief/references/limits.md) before generating reports.

The skill ZIP contains the `growthbrief/` directory. The portable skill
supports `validate` and `plan`. The checkout provides the fixture for `demo`.
Live host invocation and installation are **UNPROVEN**.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the build commands and
[SECURITY.md](SECURITY.md) for workspace assumptions.
Repository: https://github.com/QidarSarhan/growthbrief. Apache-2.0 licensed. Name clearance is **UNPROVEN**; this is not a trademark search.
