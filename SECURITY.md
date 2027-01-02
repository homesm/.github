# Security

## Reporting a problem

Report a security problem privately, never in a public issue, pull request or
discussion: open the **Security and quality** tab of the repository the
problem is in and press **Report a vulnerability**. If you cannot tell which
repository it is, use
[`homesm`](https://github.com/homesm/homesm/security/advisories/new).

Say what you found, how to make it happen again, which version and what kind
of machine you used, and what someone could do with it.

Test on an installation of your own. Do not try to reach a home or an account
that is not yours.

## What you can expect

- An answer that your report has arrived, within two working days.
- A first assessment within seven days.
- Disclosure in coordination with you: the problem is made public when the fix
  is released, or after 90 days, whichever comes first, unless you and the
  maintainers agree otherwise.
- Your name in the advisory, if you wish.

## Supported versions

The latest stable release is supported: security fixes are released for it. An
installation on an earlier release gets the fix by updating.

## What this covers

Everything in the organisation's repositories, and the services the project
runs under `home-sm.com` and `myhome-sm.com`. A problem in the servers of
HomeSM Remote Link, the paid service, is reported the same way, although
their code is private.

## Checking a release

Every release is published with SHA-512 sums and with build provenance, which
ties each file to the workflow run that built it. The shared workflows'
document shows the commands that check a download, under
[Checking a release](https://github.com/homesm/.github/blob/main/docs/workflows.md#checking-a-release).
