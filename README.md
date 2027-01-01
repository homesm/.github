# .github

The organisation's shared repository. It holds three things that every other
repository uses:

- **The project map**: [`profile/README.md`](profile/README.md), which GitHub
  shows as the organisation's profile page. It says which repository holds
  what and where to start.
- **The rules and forms every repository inherits**: how to contribute, the
  code of conduct, the security policy, where to get help, the issue forms and
  the pull request template.
- **The shared CI workflows**: `check`, `release` and `module`, kept once
  here and called by every repository in a few lines.

## What is here

| Path | What it holds |
|---|---|
| [`profile/README.md`](profile/README.md) | The project map |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Contributions by sign-off, how a pull request is checked, contracts first, where to ask |
| [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) | The Contributor Covenant 2.1, adopted by reference, and where to report |
| [`SECURITY.md`](SECURITY.md) | How to report a security problem privately and what a reporter can expect |
| [`SUPPORT.md`](SUPPORT.md) | Where to ask and where to report |
| [`TRADEMARKS.md`](TRADEMARKS.md) | What the name and the logo may be used for |
| [`.github/ISSUE_TEMPLATE/`](.github/ISSUE_TEMPLATE/) | The issue forms: bug report, device request, idea; security reports and questions are sent to their own places |
| [`.github/PULL_REQUEST_TEMPLATE.md`](.github/PULL_REQUEST_TEMPLATE.md) | What a pull request says about itself |
| [`.github/workflows/`](.github/workflows/) | The shared workflows `check.yml`, `release.yml` and `module.yml`, and this repository's own check |
| [`workflow-templates/`](workflow-templates/) | The few lines with which a repository calls each shared workflow |
| [`docs/workflows.md`](docs/workflows.md) | The three workflows explained: what each does, its inputs and permissions, the script each one calls |
| [`docs/examples/`](docs/examples/README.md) | A dependency bot configuration and a `CODEOWNERS` file to copy |
| [`tools/`](tools/) | `check.sh`, the one command that checks this repository; `release-plan.mjs` and `updates.mjs`, with which `module` numbers a release and offers it |

## How the other repositories get these files

GitHub applies the files itself; nothing is copied.

- A repository without its own `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`,
  `SECURITY.md` or `SUPPORT.md` shows the one from here.
- A repository without its own `.github/ISSUE_TEMPLATE/` folder gets the
  forms from here, all of them or none: one file in a folder of its own
  replaces the whole set. A repository with a pull request template of its
  own uses that one.
- The forms put the labels `bug`, `device` and `idea` on new issues, and
  `module` looks for the label `blocks-release`. A label works in a
  repository once it exists there.
- A workflow is not inherited. Each repository has a short workflow file that
  calls the shared one; [`docs/workflows.md`](docs/workflows.md) has the
  lines.
- The licence, the dependency bot's configuration and `CODEOWNERS` are not
  inherited either. Each repository has its own.

## Build and check

There is nothing to build. One command checks the repository:

```sh
sh tools/check.sh
```

It needs Docker and a POSIX shell, and runs the same from Git Bash on
Windows, on Linux and on GitHub's runners. It checks that:

- every workflow and every template passes actionlint, with shellcheck for
  the scripts inside them;
- every YAML file parses;
- every relative link in the Markdown files leads to a file, and to a heading
  where it names one;
- the workflows use only GitHub's own actions, each pinned to a commit, and
  the shared workflows have the permissions `docs/workflows.md` states;
- the issue forms have the shape GitHub accepts;
- no file holds an old name of the project or a wrong form of its names
  (a domain that is not the project's, a placeholder with the brand in it);
- no file holds an e-mail address but those at the example domains of RFC 2606
  (`example.org`, `brand.example`);
- the tests of `release-plan.mjs` and `updates.mjs` pass.

The tools come from images pinned by version, `rhysd/actionlint`,
`mikefarah/yq` and `node`. The check starts containers named `pf-dotgithub-...` and
removes them when they end; `CHECK_PREFIX` sets another prefix.

A pull request to this repository runs the same command through the shared
`check` workflow.

## Licence

Apache-2.0; see [`LICENSE`](LICENSE). The name and the logo are covered by
[`TRADEMARKS.md`](TRADEMARKS.md), not by the licence.
