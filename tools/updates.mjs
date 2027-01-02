#!/usr/bin/env node
// Offers a release of a program that also runs on its own, such as zeesm, to
// its installations: the last job of .github/workflows/module.yml, once the
// release is on GitHub.
//
//   node tools/updates.mjs <tag> <commit> <program>
//
// The lists are the files dev.json, beta.json and stable.json of the branch
// `updates` of the program's repository, one for each channel. An installation
// reads the one of its channel from raw.githubusercontent.com. A release goes
// on the lists by its number:
//
//   v1.0.0-dev.1    dev
//   v1.0.0-beta.1   beta
//   v1.0.0          beta and stable
//
// so beta offers the higher of the newest beta and the newest stable release.
// The files, their lengths, their SHA-512 and the text of the notes are what
// the release on GitHub says, which the run of this job has just made. Their
// form is HomeSM's contract docs/contracts/update-files.md.
//
// A list never gets a lower number than it has, so the job can be run again
// at any time. Where two releases end together, GitHub refuses the later push;
// the branch is then fetched and written again. A branch that is missing is
// made. At the end each list is read where an installation reads it.
//
// docs/workflows.md, "module"
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { setTimeout as wait } from 'node:timers/promises';
import { BETA_TAG, DEV_TAG, STABLE_TAG, compareVersions, isMain } from './release-plan.mjs';

const BRANCH = 'refs/heads/updates';
// The token stays with GitHub's tool, which git asks for it.
const GIT = ['-c', 'credential.helper=!gh auth git-credential', '-c', 'user.name=github-actions[bot]', '-c', 'user.email=41898282+github-actions[bot]@users.noreply.github.com'];

const run = (command, args) => execFileSync(command, args, { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024, stdio: ['ignore', 'pipe', 'inherit'] }).trim();
const git = (folder, ...args) => run('git', ['-C', folder, ...GIT, ...args]);

function channelsOf(tag) {
  if (DEV_TAG.test(tag)) return ['dev'];
  if (BETA_TAG.test(tag)) return ['beta'];
  if (STABLE_TAG.test(tag)) return ['beta', 'stable'];
  throw new Error(`${tag} is no release's tag`);
}

/** The platform that installs a file, by its name: <program>-<version>-<platform>.tar.zst or .exe; undefined for every other file. */
export function platformOf(program, version, name) {
  const start = `${program}-${version}-`;
  const rest = name.startsWith(start) ? name.slice(start.length) : '';
  return /^([a-z0-9_]+(?:-[a-z0-9_]+){1,3})\.(?:tar\.zst|exe)$/.exec(rest)?.[1];
}

/** The most characters a list tells of what is new. */
const CHANGES_MOST = 4000;

/** A list, once it is found to hold what an installation takes. */
export function checked(list, channel, repository) {
  const need = (ok, what) => {
    if (!ok) throw new Error(`the list of ${channel}: ${what}`);
  };
  need(list.kind === 'channel' && list.channel === channel, 'it is another one');
  need(/^\d{1,9}\.\d{1,9}\.\d{1,9}(-[0-9A-Za-z.-]+)?$/.test(list.version), 'version');
  need(list.changes === undefined || [...list.changes].length <= CHANGES_MOST, 'changes');
  need(list.files.length >= 1 && list.files.length <= 16, 'files: 1 to 16 entries');
  need(new Set(list.files.map((file) => file.platform)).size === list.files.length, 'a platform is there twice');
  const place = `https://github.com/${repository}/releases/download/`;
  for (const { url, sha512, size } of list.files) {
    need(url.startsWith(place) && /^[\w.+-]+\/[\w.+-]+$/.test(url.slice(place.length)), `${url} does not lie below ${place}`);
    need(/^[0-9a-f]{128}$/.test(sha512), `${url}: sha512 must be 128 hexadecimal digits`);
    need(Number.isSafeInteger(size) && size >= 1 && size <= 1024 ** 3, `${url}: size`);
  }
  return list;
}

/**
 * The notes GitHub wrote for a release, as the plain text a person reads
 * before an update: what was merged, without who did it and where, the list of
 * new contributors and the link to the commits. Longer notes end at a line.
 */
export function plain(notes, most = CHANGES_MOST) {
  const lines = [];
  let people = false;
  for (const line of notes.replace(/<!--[\s\S]*?-->/g, '').split(/\r?\n/)) {
    const heading = /^#+\s+(.*)$/.exec(line)?.[1];
    if (heading) people = heading === 'New Contributors';
    if (people || heading === "What's Changed" || line.startsWith('**Full Changelog**')) continue;
    lines.push(
      (heading ?? line)
        .replace(/^\s*[*+-]\s+/, '- ')
        .replace(/ by @\S+ in https:\/\/\S+$/, '')
        .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
        .replace(/\*\*|`/g, '')
        .replace(/\p{Cc}/gu, ' ')
        .trimEnd(),
    );
  }
  const text = lines.join('\n').replace(/\n{3,}/g, '\n\n').trim();
  const characters = [...text];
  if (characters.length <= most) return text;
  const lastLine = characters.lastIndexOf('\n', most);
  return characters.slice(0, lastLine > 0 ? lastLine : most).join('').trimEnd();
}

/** The channel document of a release, but for its channel, from what the release on GitHub says. */
function describe({ tag, commit, repository, program, now }) {
  const release = JSON.parse(run('gh', ['api', `repos/${repository}/releases/tags/${tag}`]));
  const sums = new Map(run('gh', ['release', 'download', tag, '--repo', repository, '--pattern', 'SHA512SUMS', '--output', '-']).split('\n').map((line) => line.split('  ').reverse()));
  const made = Math.floor(Date.parse(release.published_at) / 1000);
  const changes = plain(release.body ?? '');
  return {
    version: tag.slice(1),
    build: commit.slice(0, 12),
    made,
    released: Math.max(now, made),
    issued: Math.max(now, made),
    notes: release.html_url,
    ...(changes && { changes }),
    files: release.assets
      .map(({ name, browser_download_url: url, size }) => ({ platform: platformOf(program, tag.slice(1), name), url, sha512: sums.get(name), size }))
      .filter((file) => file.platform),
  };
}

/** Puts the branch `updates` as it is into an empty folder; an empty one where there is none. */
function fetchLists(remote, folder) {
  try {
    git(folder, 'ls-remote', '--exit-code', remote, BRANCH);
  } catch (error) {
    // Only this says that there is no such branch. A branch that could not be asked for stops the run.
    if (error.status !== 2) throw error;
    git(folder, 'init', '--quiet');
    return;
  }
  git(folder, 'clone', '--quiet', '--depth', '1', '--branch', 'updates', remote, '.');
}

/** Puts a release on the lists of its channels. */
export function write({ tag, commit, repository, program, remote, now = Math.floor(Date.now() / 1000), say = console.log }) {
  const release = describe({ tag, commit, repository, program, now });
  const work = mkdtempSync(join(tmpdir(), 'updates-'));
  try {
    for (let left = 5; ; left -= 1) {
      const lists = join(work, `${left}`);
      mkdirSync(lists);
      fetchLists(remote, lists);
      const changed = channelsOf(tag).filter((channel) => {
        const file = join(lists, `${channel}.json`);
        const current = existsSync(file) ? checked(JSON.parse(readFileSync(file, 'utf8')), channel, repository) : undefined;
        const order = current ? compareVersions(release.version, current.version) : 1;
        if (order === 0) say(`${channel} offers ${release.version} already`);
        if (order < 0) say(`::warning::${channel} offers ${current.version}, which is higher than ${release.version}: its list stays`);
        if (order > 0) writeFileSync(file, `${JSON.stringify(checked({ kind: 'channel', channel, ...release }, channel, repository), null, 2)}\n`);
        return order > 0;
      });
      if (changed.length === 0) return;
      git(lists, 'add', '--all');
      git(lists, 'commit', '--quiet', '--message', `${tag} on ${changed.join(' and ')}`);
      try {
        git(lists, 'push', '--quiet', remote, `HEAD:${BRANCH}`);
        say(`${changed.join(' and ')}: ${release.version}, ${release.files.length} files`);
        return;
      } catch (error) {
        if (left === 1) throw error;
        say('The branch updates was not taken: it is fetched and written again.');
      }
    }
  } finally {
    rmSync(work, { recursive: true, force: true });
  }
}

/** Waits until an installation gets the release, or a newer one, from its channels' lists. GitHub keeps an answer for up to five minutes. */
export async function served({ tag, repository, ask = fetch, pause = 30_000, say = console.log }) {
  for (const channel of channelsOf(tag)) {
    const address = `https://raw.githubusercontent.com/${repository}/updates/${channel}.json`;
    for (let left = 14; ; left -= 1) {
      const text = await ask(address, { signal: AbortSignal.timeout(20_000) })
        .then((answer) => (answer.status === 200 ? answer.text() : undefined))
        .catch(() => undefined);
      const offers = text ? checked(JSON.parse(text), channel, repository).version : 'nothing';
      if (offers !== 'nothing' && compareVersions(offers, tag.slice(1)) >= 0) {
        say(`${address} offers ${offers}`);
        break;
      }
      if (left === 0) throw new Error(`${address} offers ${offers} and not ${tag.slice(1)}`);
      await wait(pause);
    }
  }
}

if (isMain(import.meta)) {
  try {
    const [tag, commit, program, ...more] = process.argv.slice(2);
    const { GITHUB_REPOSITORY: repository, GITHUB_SERVER_URL: server } = process.env;
    if (!tag || !/^[0-9a-f]{40}$/.test(commit ?? '') || !/^[a-z][a-z0-9]{1,15}$/.test(program ?? '') || more.length > 0 || !repository || !server) throw new Error('a tag, its commit, the program, GITHUB_REPOSITORY and GITHUB_SERVER_URL are needed');
    write({ tag, commit, repository, program, remote: `${server}/${repository}` });
    await served({ tag, repository });
  } catch (error) {
    console.error(`::error::updates.mjs: ${error.message}`);
    process.exitCode = 1;
  }
}
