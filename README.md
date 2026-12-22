# GrowthBrief

<p align="center"><img src="docs/banner.svg" alt="GrowthBrief banner"></p>

**Status** · v0.1.0, first public release.

**Plan 30 days of growth work without inventing proof.** Fill in one JSON brief and GrowthBrief writes a ranked plan, page-field checks, an ad draft and a claim ledger. A claim with missing or mismatched evidence is marked **UNPROVEN**. It doesn't measure rankings or traffic.

## Quick install

```bash
npx skills add QidarSarhan/growthbrief
```

[![skills.sh](https://skills.sh/b/QidarSarhan/growthbrief)](https://skills.sh/QidarSarhan/growthbrief)

GrowthBrief v0.1.0 is a tool that turns a manually transcribed growth brief into a GrowthBrief report, a
ranked 30-day plan, a supplied-page SEO check, a supplied-excerpt competitor
brief, an ad draft, a Claim Ledger, and a manual scorecard.

[العربية](README.ar.md)

## Quick Start

CI configures Python 3.11 through 3.13 on Ubuntu and Windows. Run these commands from the checkout:

```sh
python3 -I skills/growthbrief/scripts/growthbrief.py validate examples/synthetic-brief.json
python3 -I skills/growthbrief/scripts/growthbrief.py plan examples/synthetic-brief.json -o sample-plan
python3 -I skills/growthbrief/scripts/growthbrief.py demo -o sample-demo
```

On Windows, replace `python3 -I` with `py -3 -I`. Choose new output directory
names with existing parents. Use workspace-relative paths and `/` on Linux.
Linux rejects backslashes to avoid selecting a different file.

Linux reads require `O_PATH` and access to `/proc/self/fd`. Publishing requires
libc `renameat2` and filesystem support for `RENAME_NOREPLACE`. The effective
user must own the workspace and every output parent below it. Group or other
write permission on any of these directories causes `untrusted_directory`.

Briefs are limited to 256 KiB (`too_large`, exit 2). Text output escapes path characters the active
encoding cannot represent. Add `--format json` for structured results.
Exit 0 means validation or report generation succeeded. The Claim Ledger can still flag missing or mismatched evidence with `UNPROVEN`. Exit 2 indicates a usage, validation, or I/O error.
If stdout fails, check for already published reports before retrying.

Open `30-day-plan.md` for the first move and weekly checklist, `ad-copy.md` for
the human-review draft, and `claim-ledger.md` or `claim-ledger.json` for
provenance and each claim's source-matching result. `scorecard.csv` leaves
measurement cells blank for manual entry. `growthbrief.md`, `seo-audit.md`, and `competitor-brief.md` provide
the working context and supplied-data checks. The [synthetic excerpt](docs/demo/growthbrief-output.txt)
shows the expected excerpt. The builder compares it with the synthetic fixture's rendered output. Time `demo` with a fresh output directory to measure a first run.

## Use the skill

Invoke `$growthbrief Create my 30-day growth plan from <brief-path>`.
Transcribe only approved facts from a legacy workflow. Remove credentials
and sensitive records before sharing anything with an agent. Review the
[brief format](skills/growthbrief/references/input-format.md) and
[limits](skills/growthbrief/references/limits.md) before generating reports.

The checkout CLI tests cover synthetic reports. To check your host, install the skill and ask it to plan from `examples/synthetic-brief.json`, then compare the reports with the terminal run.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the build commands and
[SECURITY.md](SECURITY.md) for workspace assumptions.
Apache-2.0 licensed.

## Install

Build `dist/growthbrief-skill.zip` with `python3 -I tools/build.py --dist --expect-tag v0.1.0`. The archive contains the standalone `growthbrief/` skill folder.

Copy the full `skills/growthbrief/` directory from the checkout to the matching project location. Each path below ends at the installed skill directory.

| Host | Project location |
| --- | --- |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | `.agents/skills/growthbrief/` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.gemini/skills/growthbrief/` |
| [GitHub Copilot](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills) | `.github/skills/growthbrief/` |
| [Cursor](https://cursor.com/docs/context/skills) | `.cursor/skills/growthbrief/` |
| [OpenCode](https://opencode.ai/docs/skills/) | `.opencode/skills/growthbrief/` |

For hosts that install skills by upload, use the ZIP with `growthbrief/` at
the archive root and `growthbrief/SKILL.md` inside it.

Ask the host to use growthbrief explicitly. Check discovery with a synthetic example before supplying your own inputs. CI covers the terminal workflow and package checks.

The installed skill uses `validate` and `plan`. Run `demo` from the checkout with its bundled fixture.

## Verified

These checks are configured in CI. See the workflow runs for results by commit.

| Check | CI command and scope | Runner and Python |
| --- | --- | --- |
| Unit tests | `python -I -W error -m unittest discover -s tests`. Brief validation, report content, synthetic CLI and workspace cases. | Ubuntu and Windows on 3.11, 3.12 and 3.13 |
| Package check | `python -I tools/build.py --check` | Ubuntu and Windows on 3.11, 3.12 and 3.13 |
| Build archive | `python -I tools/build.py --dist --expect-tag v0.1.0` | Ubuntu and Windows on 3.11, 3.12 and 3.13 |

[CI workflow runs](https://github.com/QidarSarhan/growthbrief/actions/workflows/ci.yml)
