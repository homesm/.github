# The shared workflows

Three workflows are kept once, in this repository, and every repository of the
organisation calls them in a few lines:

| Workflow | What it does | When a repository runs it |
|---|---|---|
| [`check`](#check) | Runs the repository's own check command and reviews new dependencies | On every pull request and every push to `main` |
| [`release`](#release) | Builds through the repository's own script and publishes the result with SHA-512 sums and build provenance | On a tag: a release's tag, or the tag of a [build for `dev`](#a-build-for-dev) |
| [`module`](#module) | Numbers a program HomeSM brings along, builds it for every machine and releases it through `release` | After a merge whose check passed, and when somebody asks for a beta or a stable release, in zeesm, zwsm, mtsm, thsm and tssm |

The files are in [`.github/workflows/`](../.github/workflows/). Ready-made
callers are in [`workflow-templates/`](../workflow-templates/); GitHub offers
them in every repository of the organisation under Actions, "New workflow".

## What all three keep to

- **The repository's own script does the work.** The check command and the
  build script belong to the calling repository and run the same way on a
  developer's machine. The shared workflow adds what is the same everywhere.
- **Only GitHub's own actions.** Every step that is not a plain command uses
  an action published by GitHub (`actions/*`, `github/*`), pinned to a full
  commit with its version beside it. The dependency bot moves the pins.
- **No stored secret.** None of the three reads a secret. Each uses the token
  GitHub makes for the run, which stops working when the run ends.
- **The calling job grants the permissions.** The organisation's token is
  read-only unless a job asks for more, and a shared workflow never gets more
  than the job that calls it grants. The calling lines below grant exactly
  what each workflow needs.
- **Callers name `@main`.** A change merged here reaches every repository
  with its next run.

## check

`check` runs the calling repository's own check command on a fresh machine.

- The repository is checked out without leaving a token behind, and the
  command runs from its root. A command that fails fails the check.
- On a pull request a second job reviews the dependencies: it fails when the
  pull request adds a dependency with a known vulnerability.
- The token is read-only (`contents: read`).
- A new push to a pull request stops the run of the push before it. Runs for
  pushes to a branch never stop each other.
- Nothing is kept between runs: there is no cache.

### Calling it

```yaml
name: check

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  check:
    uses: homesm/.github/.github/workflows/check.yml@main
    with:
      command: sh tools/check.sh
```

For `homesm`, whose check runs in its builder image, the command is:

```yaml
      command: sh packaging/build-image.sh && sh packaging/run.sh sh tools/check.sh
```

Call it on `pull_request`, never on `pull_request_target`: the check runs the
pull request's own code, which must not get a token that can write.

With the calling job named `check`, a pull request shows the two jobs as
`check / check` and `check / dependency review`. Those are the names to
require before a merge.

### Inputs

| Input | Default | What it is |
|---|---|---|
| `command` | none; required | The command that runs the repository's own check, from the repository's root |
| `name` | `check` | A name for this call. Needed only when one workflow calls `check` more than once: two calls with the same name would stop each other |
| `runs-on` | `ubuntu-24.04` | The runner the command runs on |
| `timeout-minutes` | `60` | Minutes after which the command is stopped |
| `dependency-review` | `true` | Whether pull requests get the dependency review. It needs GitHub's dependency graph, switched on in the repository's settings or with `gh api -X PUT repos/<owner>/<name>/vulnerability-alerts`: without it every pull request fails here. A private repository without GitHub's paid code security turns it off |

## release

`release` turns a tag into a published release. It has three parts. The first
can only read. The second may push the image to `ghcr.io` and nothing else.
Only the last may write the repository's contents and sign.

1. **Build**, with a read-only token. The tag is checked out and the
   repository's own build script runs. Every file directly in the folder
   named by `dist` becomes a release file, and their SHA-512 sums are written
   to `SHA512SUMS`.
2. **Image**, only with `image: true`. The image is built once on an x86-64
   machine and once on an ARM64 machine, from the repository's `Dockerfile`,
   with the release files in place. Each is pushed under a tag of its own,
   `<tag>-amd64` and `<tag>-arm64`.
3. **Publish**. This part runs none of the repository's code. It checks the
   files against their sums, creates build provenance for every file (which
   names each by its SHA-256, the digest GitHub's attestations take, from a
   list made for it and not published; a private repository
   [has none](#what-it-leaves-out)), joins
   the two images into `ghcr.io/homesm/<name>:<tag>` and creates build
   provenance for that image, and publishes the GitHub Release with the files
   and `SHA512SUMS`. Last, it points the channel's tag,
   `ghcr.io/homesm/<name>:<channel>`, at the image; a stable release is the
   newest on `beta` too.

A release on `dev` or `beta` is published as a pre-release; a release on
`stable` is not. Each has a tag of its own.

A tag is released once. A run for a tag that already has a GitHub Release
stops at its first step, before anything is built or pushed, so neither the
files nor the image of a published release are ever replaced. A run that
failed before the GitHub Release was published may be started again.

The workflow has exactly these permissions, and the calling job grants the
same four:

| Permission | What it is for |
|---|---|
| `contents: write` | Publishing the GitHub Release |
| `packages: write` | Pushing the image to `ghcr.io` |
| `id-token: write` | Proving which workflow run asks for the provenance to be signed |
| `attestations: write` | Storing the provenance |

### Calling it

For `homesm`:

```yaml
name: release

on:
  push:
    tags: ["v*"]

permissions: {}

jobs:
  release:
    permissions:
      contents: write
      packages: write
      id-token: write
      attestations: write
    uses: homesm/.github/.github/workflows/release.yml@main
    with:
      build-command: sh packaging/build-image.sh && sh packaging/run.sh sh packaging/dist.sh
      dist: out/dist
      channel: beta
      image: true
```

### The notes

Without a `notes-file`, GitHub writes the notes from the titles of the pull
requests merged since the release before. `notes-since` names the tag they
begin after: a stable release made of a beta names the stable release before
it, so that its notes tell everything a person on `stable` gets. What the notes
leave out stands in the calling repository's `.github/release.yml`
([GitHub's page](https://docs.github.com/en/repositories/releasing-projects-on-github/automatically-generated-release-notes)).

### A build for `dev`

`release` releases a tag. It does not start from a merge: a run started by a
push to `main`, without the input `tag`, stops with "No tag to release".

A repository that puts every merge on `dev` does it in a workflow of its own,
in two jobs. The first gives the merged commit a tag; that job and the tag's
name are the repository's own, and this repository has no template for them.
The second calls `release` with that tag:

```yaml
    with:
      build-command: sh packaging/dist.sh
      tag: ${{ needs.tag.outputs.tag }}
      channel: dev
```

Every build for `dev` is then a GitHub pre-release with its own files, sums
and provenance, like a release on `beta`.

### What the build script must do

- Leave every release file directly in the folder named by `dist`, under the
  name it is published with. Folders inside it and hidden files are not
  published.
- Not write `SHA512SUMS`; the workflow writes it. A `SHA512SUMS` or `SHA256SUMS`
  the build leaves is not published.
- Work without a token that can write and without any secret.

The script finds the tag in `RELEASE_TAG`.

### Files built on another machine

The build runs on one Linux machine. What another machine builds, such as a
program for macOS, which needs Apple's SDK, is built by jobs of the calling
workflow before the release, which upload it as artifacts. `prebuilt-artifact`
names the artifact, or several by a pattern; the build job puts their files
together in `prebuilt-path` before the build command runs, and the build script
packs them into `dist` with the rest. It stops when one is not there. The jobs
that build them should have no more than `contents: read`, as the release's own
build has.

```yaml
  macos:
    runs-on: macos-15
    permissions:
      contents: read
    steps:
      # ... builds into out/macos and uploads it as the artifact prebuilt-macos
  release:
    needs: macos
    uses: homesm/.github/.github/workflows/release.yml@main
    with:
      build-command: sh .github/release-build.sh
      prebuilt-artifact: prebuilt-*
      prebuilt-path: out/prebuilt
```

### What the Dockerfile must do

- Build from the repository's root at the tag. The release files are in the
  folder named by `dist`, so the image holds the files that were released and
  nothing is built a second time. A `.dockerignore` must not hide that folder.
- Build for the machine it runs on. Docker sets the build argument
  `TARGETARCH` to `amd64` or `arm64`, which tells the Dockerfile which files
  to take.
- Give a program it copies the right to run. The release files reach the
  image's build without their executable bit, so the Dockerfile sets the mode
  itself, for example with `COPY --chmod=0755`, or takes the programs from an
  archive, which keeps the modes of the files inside it.

The image is named `ghcr.io/homesm/<name>`, where `<name>` is the
repository's name unless `image-name` says otherwise. A package that is new
on `ghcr.io` may start private: look at its visibility after the first
release.

### Inputs

| Input | Default | What it is |
|---|---|---|
| `build-command` | none; required | The repository's own script that builds the release files |
| `dist` | `out/dist` | The folder the build fills |
| `prebuilt-artifact` | none | What earlier jobs of the calling workflow uploaded, an artifact's name or a pattern for several, put in `prebuilt-path` before the build command runs |
| `prebuilt-path` | `out/prebuilt` | The folder in the checkout that those files go in |
| `tag` | the tag that started the run | The tag to release, when the run was not started by a tag |
| `channel` | `beta` | `dev`, `beta` or `stable` |
| `notes-file` | none | A file in the repository with the release notes. Without it, GitHub writes them from the merged pull requests |
| `notes-since` | the release before | The tag that GitHub's notes begin after ([The notes](#the-notes)) |
| `image` | `false` | Whether to publish the image |
| `image-name` | the repository's name | The image's name after `ghcr.io/homesm/` |
| `dockerfile` | `Dockerfile` | The Dockerfile the image is built from |
| `runs-on` | `ubuntu-24.04` | The runner the build script runs on |
| `timeout-minutes` | `120` | Minutes after which the build script is stopped |

### Outputs

| Output | What it is |
|---|---|
| `tag` | The tag that was released |
| `image` | The image's name without a tag; empty without `image: true` |
| `image-digest` | The image's checksum, `sha256:...`; empty without `image: true` |

### Checking a release

The sums check that a download is whole:

```sh
sha512sum --check --ignore-missing SHA512SUMS
```

The provenance checks where it was built: by this organisation's shared
release workflow, from the repository it claims to come from. With GitHub's
command-line tool, for a file and for an image:

```sh
gh attestation verify homesm-1.4.0-linux-x86_64.tar.gz \
  --repo homesm/homesm \
  --signer-workflow homesm/.github/.github/workflows/release.yml
```

```sh
gh attestation verify oci://ghcr.io/homesm/homesm:v1.4.0 \
  --repo homesm/homesm \
  --signer-workflow homesm/.github/.github/workflows/release.yml
```

### What it leaves out

The workflow signs with GitHub's build provenance, which needs no key. It
holds no release key and publishes nothing outside GitHub.

The image's provenance is stored on GitHub and pushed to `ghcr.io` beside the
image. No storage record is made for the image, that is, no entry among the
organisation's linked artifacts on GitHub: it would need a fifth permission,
`artifact-metadata: write`.

A private repository is released without provenance, of its files and of its
image. GitHub stores build provenance for a public repository on every plan;
for a private one it does so only on its Enterprise plan. The workflow asks
GitHub for the repository's visibility, leaves the provenance out when it is
not public, and says so in the run's summary; no input turns it off, and when
GitHub does not answer the release stops. What reads such a release has to
prove in another way where it was made, for example by what GitHub says of who
published it: `github-actions[bot]` for a workflow's own token.

## module

`module` releases one of the programs HomeSM brings along: zeesm, zwsm, mtsm,
thsm or tssm. It builds the program for every machine HomeSM's packages need
and publishes the programs together, in the program's own repository. HomeSM's
packages take betas and stable versions from there, so what is merged after
one waits for the next
([how](https://github.com/homesm/homesm/blob/main/docs/development/ci.md)).

Each program lives on its own and has numbers of its own, by the same rules as
HomeSM. For a program whose `Cargo.toml` says `0.9.0`:

| Release | Number | Made |
|---|---|---|
| dev | `0.9.0-dev.1`, then `-dev.2` | at every merge whose check passed |
| beta | `0.9.0-beta.1`, then `-beta.2` | when somebody starts the workflow and asks for a beta; it is made of the newest dev build |
| stable | `0.9.0` | when somebody starts the workflow and asks for a stable release; it is made of the newest beta that is not stable yet, or, where none waits, of the newest dev build: the same commit, built once more |

[`tools/release-plan.mjs`](../tools/release-plan.mjs) here makes the number and
the tag, `v` and the number. Nobody types one. A beta and a stable release are
made of another build when it is named. Once a version has a beta or is
released, merges are of the next patch, `0.9.1-dev.1`, so that they come after
it. The version in `Cargo.toml` is raised by hand after a stable release.

- **What is built, and with what.** The release's commit, and nothing beside
  it: the folder `homesm-kit/` of the program's repository has what the build
  needs of HomeSM, its crates, its builder image and the script that builds,
  `packaging/module.sh`. It is a copy, which HomeSM's own
  [`tools/module-kit.mjs`](https://github.com/homesm/homesm/blob/main/docs/development/ci.md#what-a-subsystem-has-of-homesm)
  writes.
- **One machine for each program.** The machines are the ones
  `homesm-kit/packaging/module-targets.sh` lists. Each program is built on
  a machine of its own, side by side, with a token that can only read.
- **The number is in the program.** The build has it as `MODULE_VERSION`, and
  the program's `build.rs` takes it as its version.
- **A run that failed keeps its number.** The tag comes first. A build that
  fails leaves a tag without a release, which HomeSM does not look at; its run
  can be started again and builds the same commit under the same number.
- **A program that also runs on its own.** When the caller names `app-targets`,
  the program is built for that as well, each entry on a machine of its own,
  with the program's own script:
  `MODULE_VERSION=0.9.0-dev.1 sh .github/app.sh <target> <folder>`.
  The script leaves files in the folder named `<name>-<version>-<target>` and
  an ending (`.tar.zst`, `.exe`). They are published in the same release, and
  HomeSM's packages leave them out. The last job then puts the release on the
  lists `dev.json`, `beta.json` and `stable.json` in the branch `updates` of
  the program's repository, which its installations read, with
  [`tools/updates.mjs`](../tools/updates.mjs) here.
  The branch is made when it is missing, and the job can be started again.
- **What is published.** The programs, named `<name>.<machine>`;
  `<name>.licences`, the licence texts of the libraries built into them;
  `SOURCE`, which says the program's commit, build profile and version;
  `SHA512SUMS` and the provenance of each file, both from
  [`release`](#release), which publishes them. The notes begin after the
  release before it on the same channel.
- **A stable release can be held back.** While an open issue of the program's
  repository carries the label `blocks-release`, a request for one is refused,
  and the run names the issues. The label has to exist in the repository.
- **A request that cannot be met fails, and says why:** there is no build on
  `dev`, the newest beta is not published yet, the version is released already,
  or an issue holds a stable release back.
- A merge that is released already is not built again. Merges are built one
  after the other, and of those that wait only the newest is kept. A beta or a
  stable release waits for no merge.

### Calling the shared build of a program

```yaml
name: release

on:
  workflow_run:
    workflows: [check]
    types: [completed]
    branches: [main]
  workflow_dispatch:
    inputs:
      channel:
        description: "What to release"
        type: choice
        options: [beta, stable]
        default: beta
      build:
        description: "The build it is made of, by its number or commit; left out: for a beta the newest on dev, for stable the newest beta that is not stable yet, or else the newest on dev"
        type: string
        default: ""
      dry-run:
        description: "Say what would be released, and release nothing"
        type: boolean
        default: false

permissions: {}

jobs:
  release:
    # Only a check that passed for a push to main leads to a build on dev: a
    # pull request's never does, whatever its branch is called.
    if: ${{ github.ref == 'refs/heads/main' && (github.event_name != 'workflow_run' || (github.event.workflow_run.event == 'push' && github.event.workflow_run.conclusion == 'success')) }}
    # The shared release needs exactly these five.
    permissions:
      contents: write
      packages: write
      id-token: write
      attestations: write
      issues: read
    uses: homesm/.github/.github/workflows/module.yml@main
    with:
      name: zwsm
      channel: ${{ inputs.channel || '' }}
      build: ${{ inputs.build || '' }}
      dry-run: ${{ inputs.dry-run || false }}
```

A run from another branch than `main`, or after a check that failed, stops
before anything is built.

### Inputs of `module`

| Input | Required | Default | Meaning |
|---|---|---|---|
| `name` | Yes | | The program's name, as its `Cargo.toml` has it |
| `timeout-minutes` | No | `180` | Minutes after which the build for one machine is stopped |
| `app-targets` | No | `[]` | For a program that also runs on its own: a JSON list of what its script `.github/app.sh` builds for that, such as `["x86_64-linux-musl", "x86_64-windows"]` |
| `app-timeout-minutes` | No | `300` | Minutes after which one build of `.github/app.sh` is stopped |
| `channel` | No | | For a run a person starts: `beta` or `stable` |
| `build` | No | for a beta the newest dev build; for stable the newest beta that is not stable yet, or else the newest dev build | For a run a person starts: the build it is made of, by its number or commit |
| `dry-run` | No | `false` | Say what would be released, and release nothing |

The output `tag` is the tag that was released. It is empty when nothing was.

## Beside the workflows

[`docs/examples/`](examples/README.md) holds two files a repository copies
and adjusts: a configuration for the dependency bot and a `CODEOWNERS` file.

## Changing a shared workflow

`sh tools/check.sh` in this repository checks every workflow and template
with actionlint, and that only GitHub's own actions are used, each pinned to
a commit. A change merged to `main` here is used by every repository's next
run, so it is reviewed as a change to all of them.
