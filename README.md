# Repo-Badges

[![Group](https://raw.githubusercontent.com/Deovandski/Repo-Badges/badges/group.svg)](#who-uses-it) [![Tests](https://raw.githubusercontent.com/Deovandski/Repo-Badges/badges/tests.svg)](https://github.com/Deovandski/Repo-Badges/actions/workflows/checks.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/Repo-Badges/badges/coverage.svg)](https://github.com/Deovandski/Repo-Badges/actions/workflows/checks.yml)

Badges for the top of your README: how many tests passed, how much of the code they run (code coverage) and, if you like, which project the repository belongs to. One step in GitHub Actions draws them again after every merge.

- **No outside service and no secret key.** The pictures live in your own repository, on a small branch called `badges`.
- **Any language.** It reads JUnit and LCOV files, which nearly every test tool can write.
- **An honest number.** Code that no test touches can count as 0%, where many tools leave it out.
- **Small enough to read.** One Python script with nothing to install.

## Setup

In these lines, `OWNER/REPO` is your own repository.

1. Let your tests write their results:

   | Language | How |
   |---|---|
   | TypeScript, JavaScript (Node 22) | `node --test --experimental-test-coverage --test-reporter=junit --test-reporter-destination=tests.xml --test-reporter=lcov --test-reporter-destination=coverage.lcov` |
   | Python | `python -m coverage run -m pytest --junitxml=tests.xml`, then `python -m coverage lcov` |
   | .NET | `dotnet test --logger "junit;LogFilePath=$PWD/tests.xml" --collect "XPlat Code Coverage;Format=lcov" --results-directory TestResults` with the packages `JunitXml.TestLogger` and `coverlet.collector`. The coverage is then `TestResults/*/coverage.info` |
   | Anything else | A count: `--tests "41/42"`. Godot can't measure coverage by itself. My [Sinoi-the-fisherman](https://github.com/Deovandski/Sinoi-the-fisherman) has a script that does it while the game's tests run, and writes LCOV: [`gd_coverage.py`](https://github.com/Deovandski/Sinoi-the-fisherman/blob/main/tools/gd_coverage.py) |

2. In the workflow, publish them after a merge. Only this job may write to the repository:

   ```yaml
   badges:
     name: Badges for the README
     needs: site                       # the job that ran the tests and uploaded the two files as "test-results"
     if: ${{ !cancelled() && github.event_name == 'push' }}
     runs-on: ubuntu-latest
     timeout-minutes: 5
     permissions:
       contents: write
     concurrency:
       group: badges
     steps:
       - uses: actions/checkout@v7
       - uses: actions/download-artifact@v8
         with:
           name: test-results
       - uses: Deovandski/Repo-Badges@v1
         with:
           tests: tests.xml
           coverage: coverage.lcov
           source: |
             src/**/*.ts
             !src/**/*.test.ts
   ```

   With many repositories, add `group: My Website` under `with:` for a third badge, `group.svg`, that says which project this one belongs to.

3. Put the badges in the README. They show up after the first merge:

   ```markdown
   [![Tests](https://raw.githubusercontent.com/OWNER/REPO/badges/tests.svg)](https://github.com/OWNER/REPO/actions)
   [![Coverage](https://raw.githubusercontent.com/OWNER/REPO/badges/coverage.svg)](https://github.com/OWNER/REPO/actions)
   ```

`@v1` takes every improvement that keeps working the same way. To stay on exactly one version, put its number there (`@v1.0.0`) or, safest of all, the commit it was made from.

## What it does / what it touches

- **Tests** come from JUnit XML files, or from a count such as `41/42`. Skipped tests are left out of the badge, and in the summary.
- **Coverage** comes from LCOV files. It is the share of lines that ran, rounded down, so 100% means all of them.
- **Code that no test touches counts as 0%** when you say which files count (`--source`). Many tools leave such files out, which makes the number look better than it is.
- **Tests that try the code in a copy of the repository** (in the temp folder) count for the real file, also with `--source`.
- **The group** is whatever name you give it. Mine is the Claude project that looks after the repository, its orchestration group.
- It writes `tests.svg`, `coverage.svg`, `group.svg` and `pills.json` (the numbers) into a folder.
- With `--publish` it also puts those on a branch called `badges`. Your open files and the branch you are on stay as they are. It only pushes when a number changed, and refuses a branch that holds something else.
- It only reports. A low number doesn't stop anything.

## Requirements

- Python 3.8 or newer. Nothing to install. `--publish` needs git.
- Tested on Windows and Linux at every change, and on macOS once a week, on small made-up files ([`tests/`](tests/)).

## Files

| File | What it is |
|---|---|
| [`Update-RepoPills.py`](Update-RepoPills.py) | The script |
| [`action.yml`](action.yml) | Makes this repository a step you can use in GitHub Actions |
| [`tests/`](tests/) | Its tests |

## How to run it

**Option A: in GitHub Actions**, as above. With `publish: "false"` it only writes the numbers into the run's summary, which is handy on pull requests.

**Option B: on your computer** (safe: it only writes to the folder `pills`)

```bash
python3 Update-RepoPills.py --tests tests.xml --coverage coverage.lcov --source "src/**/*.ts"
```

**Option C: on your computer, and push them**

```bash
python3 Update-RepoPills.py --tests tests.xml --coverage coverage.lcov --publish
```

## Parameters / options

| Option | In the action | Default | What it does |
|---|---|---|---|
| `--tests FILE` | `tests` | none | JUnit XML files, or `passed/total` |
| `--coverage FILE` | `coverage` | none | LCOV files |
| `--source PATTERN` | `source` | every file in the LCOV | Which files count. `!PATTERN` takes some out again |
| `--coverage-label TEXT` | `coverage-label` | `coverage` | What the coverage badge says on the left |
| `--group NAME` | `group` | none | The project the repository belongs to, for a badge with its name |
| `--publish` | `publish` | off (on in the action) | Push the badges to their branch |
| `--branch NAME` | `branch` | `badges` | Which branch |
| `--remote NAME` | | `origin` | Which remote |
| `--out FOLDER` | | `pills` | Where the files go |

`--tests`, `--coverage` and `--source` can be given more than once, or hold one pattern per line.

## Reading the results

- It prints the numbers and a table of the files, the least covered first. In GitHub Actions the same goes into the run's summary.
- The coverage badge is green from 80%, olive from 60%, amber from 40% and red below that.
- Exit code 1 when a file is missing or can't be read, or git refuses; 0 otherwise, also when tests failed: then the badge says so.

## How to modify it

- **Colours and limits:** `COLOURS`, and `GROUP` for the group. The text is white, so keep them dark.
- **The look of a badge:** `pill()`.
- **Another result format:** `count_tests()` or `read_lcov()`.

## Who uses it

| Repository | Group | Badges |
|---|---|---|
| [Deo-keyboard-tester](https://github.com/Deovandski/Deo-keyboard-tester) | Deovandski Website | [![Tests](https://raw.githubusercontent.com/Deovandski/Deo-keyboard-tester/badges/tests.svg)](https://github.com/Deovandski/Deo-keyboard-tester/actions/workflows/ci.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/Deo-keyboard-tester/badges/coverage.svg)](https://github.com/Deovandski/Deo-keyboard-tester/actions/workflows/ci.yml) |
| [Deo-s-Framework16-LED-Matrix-Manager](https://github.com/Deovandski/Deo-s-Framework16-LED-Matrix-Manager) | Deovandski Website | [![Tests](https://raw.githubusercontent.com/Deovandski/Deo-s-Framework16-LED-Matrix-Manager/badges/tests.svg)](https://github.com/Deovandski/Deo-s-Framework16-LED-Matrix-Manager/actions/workflows/ci.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/Deo-s-Framework16-LED-Matrix-Manager/badges/coverage.svg)](https://github.com/Deovandski/Deo-s-Framework16-LED-Matrix-Manager/actions/workflows/ci.yml) |
| [Deo-Scripts](https://github.com/Deovandski/Deo-Scripts) | Deovandski Website | [![Tests](https://raw.githubusercontent.com/Deovandski/Deo-Scripts/badges/tests.svg)](https://github.com/Deovandski/Deo-Scripts/actions/workflows/checks.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/Deo-Scripts/badges/coverage.svg)](https://github.com/Deovandski/Deo-Scripts/actions/workflows/checks.yml) |
| [Deovandski](https://github.com/Deovandski/Deovandski) | Deovandski Website | [![Tests](https://raw.githubusercontent.com/Deovandski/Deovandski/badges/tests.svg)](https://github.com/Deovandski/Deovandski/actions/workflows/badges.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/Deovandski/badges/coverage.svg)](https://github.com/Deovandski/Deovandski/actions/workflows/badges.yml) |
| [Deovandski-repo-template](https://github.com/Deovandski/Deovandski-repo-template) | Deovandski Website | [![Tests](https://raw.githubusercontent.com/Deovandski/Deovandski-repo-template/badges/tests.svg)](https://github.com/Deovandski/Deovandski-repo-template/actions/workflows/ci.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/Deovandski-repo-template/badges/coverage.svg)](https://github.com/Deovandski/Deovandski-repo-template/actions/workflows/ci.yml) |
| [gassy-donkey](https://github.com/Deovandski/gassy-donkey) | Deovandski Website | [![Tests](https://raw.githubusercontent.com/Deovandski/gassy-donkey/badges/tests.svg)](https://github.com/Deovandski/gassy-donkey/actions/workflows/ci.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/gassy-donkey/badges/coverage.svg)](https://github.com/Deovandski/gassy-donkey/actions/workflows/ci.yml) |
| [HusbandOutWorld](https://github.com/Deovandski/HusbandOutWorld) | HusbandOutWorld Project | [![Tests](https://raw.githubusercontent.com/Deovandski/HusbandOutWorld/badges/tests.svg)](https://github.com/Deovandski/HusbandOutWorld/actions/workflows/check.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/HusbandOutWorld/badges/coverage.svg)](https://github.com/Deovandski/HusbandOutWorld/actions/workflows/check.yml) |
| [HusbandOutWorld-SoundAlike](https://github.com/Deovandski/HusbandOutWorld-SoundAlike) | HusbandOutWorld Project | [![Tests](https://raw.githubusercontent.com/Deovandski/HusbandOutWorld-SoundAlike/badges/tests.svg)](https://github.com/Deovandski/HusbandOutWorld-SoundAlike/actions/workflows/ci.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/HusbandOutWorld-SoundAlike/badges/coverage.svg)](https://github.com/Deovandski/HusbandOutWorld-SoundAlike/actions/workflows/ci.yml) |
| [Repo-Badges](https://github.com/Deovandski/Repo-Badges) | Deovandski Website | [![Tests](https://raw.githubusercontent.com/Deovandski/Repo-Badges/badges/tests.svg)](https://github.com/Deovandski/Repo-Badges/actions/workflows/checks.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/Repo-Badges/badges/coverage.svg)](https://github.com/Deovandski/Repo-Badges/actions/workflows/checks.yml) |
| [Sinoi-the-fisherman](https://github.com/Deovandski/Sinoi-the-fisherman) | Sinoi The Fisherman | [![Tests](https://raw.githubusercontent.com/Deovandski/Sinoi-the-fisherman/badges/tests.svg)](https://github.com/Deovandski/Sinoi-the-fisherman/actions/workflows/pages.yml) [![Game coverage](https://raw.githubusercontent.com/Deovandski/Sinoi-the-fisherman/badges-game/coverage.svg)](https://github.com/Deovandski/Sinoi-the-fisherman/actions/workflows/game-coverage.yml) [![Python coverage](https://raw.githubusercontent.com/Deovandski/Sinoi-the-fisherman/badges/coverage.svg)](https://github.com/Deovandski/Sinoi-the-fisherman/actions/workflows/pages.yml) |
| [Superb-Hawk](https://github.com/Deovandski/Superb-Hawk) | Deovandski Website | [![Tests](https://raw.githubusercontent.com/Deovandski/Superb-Hawk/badges/tests.svg)](https://github.com/Deovandski/Superb-Hawk/actions/workflows/ci.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/Superb-Hawk/badges/coverage.svg)](https://github.com/Deovandski/Superb-Hawk/actions/workflows/ci.yml) |
| [The-League-of-Stench](https://github.com/Deovandski/The-League-of-Stench) | Deovandski Website | [![Tests](https://raw.githubusercontent.com/Deovandski/The-League-of-Stench/badges/tests.svg)](https://github.com/Deovandski/The-League-of-Stench/actions/workflows/ci.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/The-League-of-Stench/badges/coverage.svg)](https://github.com/Deovandski/The-League-of-Stench/actions/workflows/ci.yml) |
| [The-Lenders-of-Vraki](https://github.com/Deovandski/The-Lenders-of-Vraki) | The Lenders of Vraki | [![Tests](https://raw.githubusercontent.com/Deovandski/The-Lenders-of-Vraki/badges/tests.svg)](https://github.com/Deovandski/The-Lenders-of-Vraki/actions/workflows/ci.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/The-Lenders-of-Vraki/badges/coverage.svg)](https://github.com/Deovandski/The-Lenders-of-Vraki/actions/workflows/ci.yml) |
| [Vocaloid-Radio-Legacy](https://github.com/Deovandski/Vocaloid-Radio-Legacy) | Deovandski Website | [![Tests](https://raw.githubusercontent.com/Deovandski/Vocaloid-Radio-Legacy/badges/tests.svg)](https://github.com/Deovandski/Vocaloid-Radio-Legacy/actions/workflows/ci.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/Vocaloid-Radio-Legacy/badges/coverage.svg)](https://github.com/Deovandski/Vocaloid-Radio-Legacy/actions/workflows/ci.yml) |
| [vraki-atlas](https://github.com/Deovandski/vraki-atlas) | HusbandOutWorld Project | [![Tests](https://raw.githubusercontent.com/Deovandski/vraki-atlas/badges/tests.svg)](https://github.com/Deovandski/vraki-atlas/actions/workflows/ci.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/vraki-atlas/badges/coverage.svg)](https://github.com/Deovandski/vraki-atlas/actions/workflows/ci.yml) |
| [Vraki-wanderer](https://github.com/Deovandski/Vraki-wanderer) | Claude Duet | [![Tests](https://raw.githubusercontent.com/Deovandski/Vraki-wanderer/badges/tests.svg)](https://github.com/Deovandski/Vraki-wanderer/actions/workflows/ci.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/Vraki-wanderer/badges/coverage.svg)](https://github.com/Deovandski/Vraki-wanderer/actions/workflows/ci.yml) |
| [Vraki-West-March-Campaign-D-D](https://github.com/Deovandski/Vraki-West-March-Campaign-D-D) | HusbandOutWorld Project | [![Tests](https://raw.githubusercontent.com/Deovandski/Vraki-West-March-Campaign-D-D/badges/tests.svg)](https://github.com/Deovandski/Vraki-West-March-Campaign-D-D/actions/workflows/check.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/Vraki-West-March-Campaign-D-D/badges/coverage.svg)](https://github.com/Deovandski/Vraki-West-March-Campaign-D-D/actions/workflows/check.yml) |
| [vraki-windows](https://github.com/Deovandski/vraki-windows) | HusbandOutWorld Project | [![Tests](https://raw.githubusercontent.com/Deovandski/vraki-windows/badges/tests.svg)](https://github.com/Deovandski/vraki-windows/actions/workflows/ci.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/vraki-windows/badges/coverage.svg)](https://github.com/Deovandski/vraki-windows/actions/workflows/ci.yml) |
| [Wizard-Deo-Solutions](https://github.com/Deovandski/Wizard-Deo-Solutions) | Wizard Deo Solutions | [![Tests](https://raw.githubusercontent.com/Deovandski/Wizard-Deo-Solutions/badges/tests.svg)](https://github.com/Deovandski/Wizard-Deo-Solutions/actions/workflows/ci.yml) [![Coverage](https://raw.githubusercontent.com/Deovandski/Wizard-Deo-Solutions/badges/coverage.svg)](https://github.com/Deovandski/Wizard-Deo-Solutions/actions/workflows/ci.yml) |

These are my own repositories. The group is the Claude project that looks after each one. Nearly all take `@main`, so I see a problem before it is in a version. A coverage badge that names a part, such as "python coverage", counts only that part of the code.

## Questions, problems and ideas

Open an [issue](https://github.com/Deovandski/Repo-Badges/issues). For a change, read [CONTRIBUTING.md](CONTRIBUTING.md) first, and for a security problem [SECURITY.md](SECURITY.md).

[MIT license](LICENSE). Made by Deovandski Skibinski Junior, with [Claude](https://claude.com) writing the code under his direction.
