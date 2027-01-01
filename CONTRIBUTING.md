# Contributing

Thank you for wanting to help. These rules hold in every repository of the
organisation. A repository's own README adds what is particular to it: how to
build it, and the one command that checks it.

## Where a change belongs

The [project map](profile/README.md) says which repository holds what. Four
things are easy to get wrong:

- A device description, a rule recipe, a card or a page is not a change to the
  core. It is an item of the marketplace: press **Share** in HomeSM, which opens
  the filled-in form of `homesm-marketplace`.
- A wrong or missing holiday is a change to `homesm`, in the country's file in
  `holidays/` (`docs/contracts/holidays.md` there).
- A new device module is a change to `homesm`, or a program of your own that
  you run beside your home (`docs/development/own-module.md` there).
- A change to how the parts talk belongs in `homesm` first, even when the code
  that needs it is in another repository. See "Contracts first" below.

## Before you write code

- A small fix needs no discussion: open the pull request.
- For anything larger, open an issue with the "Idea" form first and agree on
  the direction, so that no work is wasted.
- Run the repository's check command once before you change anything. Its
  README names it; in most repositories it is `sh tools/check.sh`.

## Contracts first

The parts of the system are built by different people and released at
different times, and they agree through contracts: the capability catalogue,
rules, the module protocol, the API, device descriptions, marketplace
manifests, and the remote-access protocol between a home and
HomeSM Remote Link. The contracts live in `homesm`, as machine-readable files
in `contracts/` and explained in `docs/contracts/`.

A change to any of them goes in this order:

1. The contract and its page change, with an example for what changed, and the
   contract check passes.
2. The code follows, in the same pull request or a later one.

Stored documents carry a format number, and an addition never changes the
meaning of what exists. A pull request that changes how two parts talk without
touching the contract is sent back.

## Sign your work off

Contributions are accepted by sign-off. There is no contributor agreement to
sign.

Every commit ends with a line like this one, which `git commit -s` adds from
your git name and e-mail address:

```text
Signed-off-by: Ada Example <ada@example.org>
```

With it you state what the Developer Certificate of Origin 1.1 says
(<https://developercertificate.org/>): that you wrote the change, or otherwise
have the right to submit it, under the licence of the repository. Your
contribution is under that licence, which the repository's `LICENSE` holds:
GPL-3.0 or later in `zeesm`, `zwsm`, `mtsm`, `thsm` and `tssm`, Apache-2.0 in
the others.

A commit without the line is put right with `git commit --amend -s` for the
last commit, or `git rebase --signoff main` for a whole branch. A maintainer
does not merge a pull request that has a commit without it.

## How a pull request is checked

1. **The checks start by themselves** when the pull request is opened and on
   every push to it. They run on GitHub's machines, which are thrown away
   after the run, and they get no secret. For a first contribution from a
   fork, a maintainer starts them.
2. **The repository's own check runs**: the same command you ran on your
   machine, through the shared `check` workflow
   ([docs/workflows.md](docs/workflows.md#check)). A new push stops the run of
   the push before it.
3. **The dependencies are reviewed**: a pull request that adds a dependency
   with a known vulnerability fails.
4. **Secrets are refused.** Secret scanning is on in every repository. Never
   commit a key, a token or a password, not in a test and not in an example.
5. **A maintainer reviews it.** In `homesm-marketplace`, one maintainer
   approves a data item; code needs a maintainer who has read it.
6. **Nothing merges with a failed check**, and `main` changes only through
   pull requests.

In `homesm`, a merged change is built for the `dev` channel, and the live demo
follows it.

## What makes a pull request easy to accept

- It makes one change and says what it changes and why.
- It has a test for what changed.
- It changes the documents in the same pull request. Documents describe the
  system as it is: no history, no "we decided", no proposals.
- It is written in plain English that a reader who is not a specialist
  follows.
- It adds a dependency only when one is needed, and follows the repository's
  dependency policy where it has one.
- It copies no code from another project unless that project's licence allows
  it and the repository's `NOTICE` file names it. Ideas and public information
  about devices may be taken from other projects; code, formats and names are
  the project's own.

## Where to ask

- About a change you are making: in its issue or pull request.
- About using or building the system: [SUPPORT](SUPPORT.md) says where.
- About a security problem: privately, as [SECURITY](SECURITY.md) says.
- About someone's behaviour: privately, as the
  [code of conduct](CODE_OF_CONDUCT.md#reporting) says.
