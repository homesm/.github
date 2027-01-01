# Examples for a repository's own set-up

Two files that every repository has, and that cannot be inherited from this
one. Copy each, then keep what fits the repository.

| File here | Where it goes in a repository | What it does |
|---|---|---|
| [`dependabot.yml`](dependabot.yml) | `.github/dependabot.yml` | Tells the dependency bot which kinds of dependencies the repository has. It opens one pull request a week for each kind |
| [`CODEOWNERS`](CODEOWNERS) | `.github/CODEOWNERS` | Names the team that is asked to review a change, by path |

## The dependency bot

The example has a block for GitHub Actions, Rust crates, npm packages and
Docker base images, which is what `homesm` holds. A repository keeps the
blocks for what it has and sets each `directory` to the folder with the
manifest: `Cargo.toml`, `package.json` or the `Dockerfile`. Another kind the
bot knows, such as `opentofu` or `docker-compose`, takes a block of the same
shape.

The bot reads only the repository it runs in. A Rust workspace that takes
crates by path from the `homesm` tree beside it (`../homesm`), as
`homesm-module-template` and `homesm-remote-link` do, has no cargo block; its
file says so, and the workspace's other crates, from crates.io, change by
hand.
GitHub still shows an advisory on one of them as an alert, but the bot cannot
open the pull request that fixes it.

The file only opens the pull requests. Each one runs the repository's check
like any other pull request.

## The code owners

The teams in the example are the organisation's two: `maintainers` for the
repositories of the home program and `remote-link` for the two that hold the
servers of HomeSM Remote Link. A line takes effect only when the team exists
and can write to the repository.
