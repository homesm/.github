# HomeSM

<p align="center">
  <a href="https://home-sm.com/demo/"><img src="https://raw.githubusercontent.com/homesm/.github/main/profile/homesm.webp" width="100%" alt="HomeSM on a tablet and on phones: the home screen with the floor plan, the cameras and the weather, lamps lit on the plan, the family's calendar, chat and lists, the page for children, a rule, and where the energy went"></a>
</p>

<p align="center">
  <a href="https://home-sm.com/demo/"><b>▶ Try the live demo</b></a> &nbsp;·&nbsp;
  <a href="https://home-sm.com/">Website</a> &nbsp;·&nbsp;
  <a href="https://home-sm.com/download/">Download</a>
</p>

HomeSM stands for Home Smart Manager. It is a home automation system: it
connects a home's devices, shows and controls them, remembers what happened,
and automates them with rules built in a visual editor. Everything runs on one machine in the home, a hub such as an
SMHUB or any 64-bit Linux machine, and keeps working with the internet
unplugged; it is its own system, not a version of Home Assistant and not
compatible with it. Everything that runs in a home is open source and free: the
core, the phone apps, the module kit and the five subsystems are under
Apache-2.0; what is paid is HomeSM Remote Link, the service that connects a
home so that it can be reached from anywhere.

This page is the project map: which repository holds what, how the
repositories point at each other, and where to start.

## The repositories

All of them are public but the phone apps, which are not published yet.

| Repository | What it holds |
|---|---|
| [`homesm`][homesm] | The core, the web UI, the built-in modules, the module kit, the contracts (API, module protocol, remote-access protocol), packaging, the demo mode and the documents. Start here |
| [`zeesm`][zigbee] | The Zigbee subsystem |
| [`zwsm`][zwave] | The Z-Wave subsystem |
| [`mtsm`][matter] | The Matter subsystem |
| [`thsm`][thread] | The Thread subsystem |
| [`tssm`][tailscale] | The Tailscale client |
| [`homesm-android`][android] | The phone app for Android |
| [`homesm-ios`][ios] | The phone app for iOS |
| [`homesm-marketplace`][marketplace] | The community catalogue: one folder per item, and a pull request is a submission |
| [`homesm-module-template`][template] | A starter for a new module, with its checks |
| [`homesm-website`][website] | The site and the demo page; the documents are pulled from `homesm` |
| [`.github`][dotgithub] | This map, the contribution rules and the shared CI workflows |

Two hold the servers of HomeSM Remote Link, the paid service. They are private,
and nothing in them runs in a home.

| Repository | What it holds |
|---|---|
| `homesm-remote-link` | All server code: accounts, licences, billing, the relay, the account pages, the support console, the gateway for AI assistants |
| `homesm-infra` | Every server, DNS record and permission, as code |

The remote-access protocol, which says what a home sends to Remote Link,
lives in `homesm`.

## The programs' short names

Each subsystem's repository has its program's short name, so what you build
from `zwsm` is called `zwsm`.

| Program | What it is | Repository |
|---|---|---|
| `zeesm` | The Zigbee stack | [`zeesm`][zigbee] |
| `zwsm` | The Z-Wave stack | [`zwsm`][zwave] |
| `mtsm` | The Matter controller | [`mtsm`][matter] |
| `thsm` | The Thread border router | [`thsm`][thread] |
| `tssm` | The Tailscale node, which puts the home's machine on a tailnet | [`tssm`][tailscale] |

Each is a program of its own with its own releases. Built in its module role,
it is also HomeSM's module for that protocol or service: a separate program
that the core starts and talks to through the module protocol.

## How the repositories point at each other

| From | To | How it points |
|---|---|---|
| Each subsystem | `homesm` | It uses the module kit crates `homesm-base`, `homesm-protocol` and `homesm-modkit`, by version |
| `homesm` | Each subsystem | The lock file `subsystems.lock` names the exact released version of each subsystem that a release bundles |
| `homesm-website` | `homesm` | It pulls the `docs` folder when it builds, and links to the demo |
| `homesm-module-template` | `homesm` | It names the module kit version |
| `homesm-marketplace` | Authors' repositories and `homesm` | Each item names a source repository and a version; its manifest is checked against the schema in `homesm` |
| `homesm-remote-link` | `homesm` | It implements the remote-access protocol that `homesm` defines |
| `homesm-infra` | `homesm-remote-link` | It deploys its images by exact checksum |
| `homesm-android` | `homesm` | It shows the web interface that the home serves |
| Every repository | `.github` | It calls the shared workflows and inherits the templates |

## Where to start

### You want to run it

1. Look first: the site is at [home-sm.com](https://home-sm.com/), and the
   [live demo](https://home-sm.com/demo/) is the real app with a simulated
   family's homes: click anything, nothing you change is kept.
2. Install it: [installing and running][running] in `homesm` covers an SMHUB,
   a Linux machine and a Windows PC, the first visit and adding a device.
   Releases, and the Docker image `ghcr.io/homesm/homesm`, are published from
   `homesm` on three channels: `dev` follows every merge, and `beta` and
   `stable` are made when somebody asks for them.
3. Something does not work: [SUPPORT][support] says where to ask and where to
   report.

### You want to write a module

1. Start from [`homesm-module-template`][template]: a working example module
   with its manifest, its tests against a simulated home and the workflow that
   packages it.
2. Read, in `homesm`: [writing a module][modules], the
   [module protocol][module-protocol] and the
   [marketplace manifest][manifest]. A device that needs no code is added as a
   [device description][descriptions], which is data.
3. Publish it with a pull request to [`homesm-marketplace`][marketplace] that
   names your source repository and a version. The item is built from that
   source; nobody uploads a ready-made binary.

### You want to contribute

1. Find the repository in the table above. Its README says how to build it and
   names the one command that checks it.
2. Read [CONTRIBUTING][contributing]: contributions by sign-off, how a pull
   request is checked, and why a change to how the parts talk starts in the
   [contracts][contracts].
3. A security problem is reported privately, as [SECURITY][security] says,
   never in a public issue.

The [code of conduct][conduct] applies in every repository. The name and the
logo have their own short policy, [TRADEMARKS][trademarks]. How a repository
calls the shared workflows is in [docs/workflows.md][workflows].

[homesm]: https://github.com/homesm/homesm
[zigbee]: https://github.com/homesm/zeesm
[zwave]: https://github.com/homesm/zwsm
[matter]: https://github.com/homesm/mtsm
[thread]: https://github.com/homesm/thsm
[tailscale]: https://github.com/homesm/tssm
[android]: https://github.com/homesm/homesm-android
[ios]: https://github.com/homesm/homesm-ios
[marketplace]: https://github.com/homesm/homesm-marketplace
[template]: https://github.com/homesm/homesm-module-template
[website]: https://github.com/homesm/homesm-website
[dotgithub]: https://github.com/homesm/.github
[running]: https://github.com/homesm/homesm/blob/main/docs/running.md
[modules]: https://github.com/homesm/homesm/blob/main/docs/development/modules.md
[module-protocol]: https://github.com/homesm/homesm/blob/main/docs/contracts/module-protocol.md
[manifest]: https://github.com/homesm/homesm/blob/main/docs/contracts/marketplace.md
[descriptions]: https://github.com/homesm/homesm/blob/main/docs/contracts/device-descriptions.md
[contracts]: https://github.com/homesm/homesm/blob/main/docs/contracts/README.md
[support]: https://github.com/homesm/.github/blob/main/SUPPORT.md
[contributing]: https://github.com/homesm/.github/blob/main/CONTRIBUTING.md
[security]: https://github.com/homesm/.github/blob/main/SECURITY.md
[conduct]: https://github.com/homesm/.github/blob/main/CODE_OF_CONDUCT.md
[trademarks]: https://github.com/homesm/.github/blob/main/TRADEMARKS.md
[workflows]: https://github.com/homesm/.github/blob/main/docs/workflows.md
