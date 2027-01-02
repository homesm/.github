#!/usr/bin/env python3
"""The checks of tools/check.sh that a linter does not make.

tools/check.sh runs this in a container, from the repository's root, with the
content of every YAML file as one JSON object on standard input (file name to
content). It needs Python 3 and nothing else.

- Every relative link in a Markdown file leads to a file that exists and, if
  it names a heading, to a heading that exists. Addresses of this
  repository's own files written out in full are checked the same way, in
  every file.
- Workflows use only GitHub's own actions, pinned to a full commit with the
  version beside it, and the shared workflows keep the permissions the
  documents state.
- Issue forms and their config have the shape GitHub accepts; GitHub drops a
  form it cannot read without saying so.
- Every workflow template has its description file.
- No file holds an old name of the project (OLD_NAMES) or a wrong form of its
  names (WRONG_FORMS): a domain that is not the project's, the brand domain
  with a placeholder ending, a placeholder with the brand in it. Both are
  written in pieces, so that this file passes.
- No e-mail address but those at the example domains of RFC 2606.
"""
import json
import os
import re
import sys
from urllib.parse import unquote

ORGANISATION = "homesm"
SELF = "https://github.com/" + ORGANISATION + "/.github/"
SHARED = ORGANISATION + "/.github/.github/workflows/"
# The names RFC 2606 keeps for examples: the top-level names, and the three
# second-level ones.
EXAMPLE_TOP = {"example", "test", "invalid", "localhost"}
EXAMPLE_SECOND = {"example.com", "example.net", "example.org"}
# The project's old names, in any case.
OLD_NAMES = re.compile(r"s[m]home|h[o]meao|k[o]tanahome", re.I)
# The forms that are never written: the brand as a domain that is not ours,
# the brand domain with the old ending or a placeholder ending, the
# placeholders with the brand in them, and the paid service under its old
# word. homesm.sim, a vendor id, passes.
WRONG_FORMS = re.compile(
    r"(my)?homesm[.](com|si)([^a-z0-9]|$)"
    r"|home-sm[.](si|example|test)([^a-z0-9]|$)"
    r"|homesm[.](example|test)([^a-z0-9]|$)"
    r"|homesm-homes[.](example|test)"
    r"|homesm-c[l]oud",
    re.I,
)

# What each shared workflow's token may do. docs/workflows.md says the same.
PERMISSIONS = {
    ".github/workflows/check.yml": {"contents": "read"},
    ".github/workflows/release.yml": {
        "contents": "write",
        "packages": "write",
        "id-token": "write",
        "attestations": "write",
    },
    ".github/workflows/module.yml": {
        "contents": "write",
        "packages": "write",
        "id-token": "write",
        "attestations": "write",
        "issues": "read",
    },
}

problems = []
counted = {"links": 0, "actions": 0, "forms": 0}


def problem(where, text):
    problems.append(where + ": " + text)


def tree(suffixes=("",)):
    """Every file under the root whose name ends in one of the suffixes, but
    git's own: the folder .git, or in a worktree the file .git."""
    found = []
    for base, folders, names in os.walk("."):
        folders[:] = sorted(f for f in folders if f != ".git")
        for name in sorted(names):
            if name != ".git" and name.endswith(tuple(suffixes)):
                found.append(os.path.join(base, name).replace(os.sep, "/")[2:])
    return found


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


# --- YAML -------------------------------------------------------------------


def check_yaml(documents):
    for path in tree((".yml", ".yaml")):
        if not isinstance(documents.get(path), dict):
            problem(path, "is not a YAML mapping, or was not parsed")


# --- Workflows --------------------------------------------------------------

USES = re.compile(r"^\s*(?:-\s+)?uses:\s*['\"]?([^\s'\"#]+)['\"]?\s*(?:#\s*(.*?))?\s*$")
PINNED = re.compile(r"^(?:actions|github)/[\w.-]+(?:/[\w./-]+)?@[0-9a-f]{40}$")
VERSION = re.compile(r"^v\d+(?:\.\d+){0,2}$")


def check_uses(path):
    for number, line in enumerate(read(path).split("\n"), 1):
        match = USES.match(line)
        if not match:
            continue
        counted["actions"] += 1
        target, note = match.group(1), match.group(2) or ""
        where = "%s:%d" % (path, number)
        if target.startswith("./"):
            if not os.path.isfile(target[2:]):
                problem(where, "calls %s, which does not exist" % target)
        elif target.startswith(SHARED):
            name, _, ref = target[len(SHARED):].partition("@")
            if ref != "main":
                problem(where, "calls a shared workflow at '%s'; callers use @main" % ref)
            if not os.path.isfile(".github/workflows/" + name):
                problem(where, "calls the shared workflow %s, which does not exist" % name)
        elif PINNED.match(target):
            if not VERSION.match(note):
                problem(where, "names no version after the pinned commit (# v1.2.3)")
        else:
            problem(
                where,
                "uses %s: only GitHub's own actions (actions/*, github/*), "
                "pinned to a full commit, may be used" % target,
            )


def check_workflows(documents):
    for path in sorted(documents):
        if not path.startswith((".github/workflows/", "workflow-templates/")):
            continue
        document = documents[path]
        if not isinstance(document, dict):
            continue
        if "permissions" not in document:
            problem(path, "has no top-level permissions; a workflow says what its token may do")
        check_uses(path)

    for path, expected in PERMISSIONS.items():
        document = documents.get(path)
        if not isinstance(document, dict):
            problem(path, "is missing")
            continue
        if "workflow_call" not in (document.get("on") or {}):
            problem(path, "is not a shared workflow (on: workflow_call)")
        if document.get("permissions") != expected:
            problem(path, "permissions are %s; they must be exactly %s" % (document.get("permissions"), expected))
        for name, job in (document.get("jobs") or {}).items():
            narrowed = job.get("permissions")
            if narrowed is None:
                continue
            for scope, level in narrowed.items():
                allowed = expected.get(scope)
                if allowed is None or (level == "write" and allowed != "write"):
                    problem(path, "job %s asks for %s: %s, more than the workflow has" % (name, scope, level))


def check_templates():
    folder = "workflow-templates"
    names = sorted(os.listdir(folder))
    for name in names:
        path = folder + "/" + name
        if name.endswith(".properties.json"):
            if name[: -len(".properties.json")] + ".yml" not in names:
                problem(path, "describes a template that does not exist")
            try:
                properties = json.loads(read(path))
            except ValueError as error:
                problem(path, "is not JSON: %s" % error)
                continue
            for key in ("name", "description"):
                if not isinstance(properties.get(key), str) or not properties[key].strip():
                    problem(path, "has no %s" % key)
        elif name.endswith(".yml"):
            if name[: -len(".yml")] + ".properties.json" not in names:
                problem(path, "has no .properties.json beside it, so GitHub does not offer it")
        else:
            problem(path, "is neither a template nor its description")


# --- Issue forms ------------------------------------------------------------

FORM_KEYS = {"name", "description", "title", "labels", "assignees", "projects", "type", "body"}
FIELD_TYPES = {"markdown", "textarea", "input", "dropdown", "checkboxes"}
FIELD_ID = re.compile(r"^[A-Za-z0-9_-]+$")


def text_of(value):
    return isinstance(value, str) and value.strip() != ""


def check_form(path, form):
    counted["forms"] += 1
    for key in sorted(set(form) - FORM_KEYS):
        problem(path, "has the key '%s', which an issue form does not know" % key)
    for key in ("name", "description"):
        if not text_of(form.get(key)):
            problem(path, "has no %s" % key)
    body = form.get("body")
    if not isinstance(body, list) or not body:
        problem(path, "has no body")
        return
    ids, labels, asks = set(), set(), 0
    for index, field in enumerate(body, 1):
        where = "%s, field %d" % (path, index)
        if not isinstance(field, dict) or field.get("type") not in FIELD_TYPES:
            problem(where, "has no type GitHub knows (%s)" % ", ".join(sorted(FIELD_TYPES)))
            continue
        attributes = field.get("attributes")
        if not isinstance(attributes, dict):
            problem(where, "has no attributes")
            continue
        if field["type"] == "markdown":
            if not text_of(attributes.get("value")):
                problem(where, "is markdown without a value")
            continue
        asks += 1
        label = attributes.get("label")
        if not text_of(label):
            problem(where, "has no label")
        elif label in labels:
            problem(where, "repeats the label '%s'" % label)
        labels.add(label)
        identifier = field.get("id")
        if identifier is not None:
            if not isinstance(identifier, str) or not FIELD_ID.match(identifier):
                problem(where, "has an id with characters other than letters, digits, '-' and '_'")
            elif identifier in ids:
                problem(where, "repeats the id '%s'" % identifier)
            ids.add(identifier)
        options = attributes.get("options")
        if field["type"] == "dropdown":
            if not isinstance(options, list) or not options or not all(text_of(o) for o in options):
                problem(where, "is a dropdown without options")
            elif len(set(options)) != len(options):
                problem(where, "repeats an option")
        if field["type"] == "checkboxes":
            if not isinstance(options, list) or not options or not all(
                isinstance(o, dict) and text_of(o.get("label")) for o in options
            ):
                problem(where, "is a list of checkboxes without labels")
    if asks == 0:
        problem(path, "asks nothing: it needs a field besides markdown")


def check_form_config(path, config):
    if not isinstance(config.get("blank_issues_enabled"), bool):
        problem(path, "does not say whether blank issues are enabled")
    for index, link in enumerate(config.get("contact_links") or [], 1):
        where = "%s, contact link %d" % (path, index)
        if not isinstance(link, dict):
            problem(where, "is not a mapping")
            continue
        for key in ("name", "url", "about"):
            if not text_of(link.get(key)):
                problem(where, "has no %s" % key)
        if text_of(link.get("url")) and not link["url"].startswith("https://"):
            problem(where, "does not lead to an https address")


def check_issue_forms(documents):
    folder = ".github/ISSUE_TEMPLATE/"
    for path in sorted(documents):
        if not path.startswith(folder) or not isinstance(documents[path], dict):
            continue
        if path == folder + "config.yml":
            check_form_config(path, documents[path])
        else:
            check_form(path, documents[path])


def check_dependency_bot(documents):
    for path in sorted(documents):
        if os.path.basename(path) != "dependabot.yml" or not isinstance(documents[path], dict):
            continue
        document = documents[path]
        if document.get("version") != 2:
            problem(path, "is not version 2")
        updates = document.get("updates")
        if not isinstance(updates, list) or not updates:
            problem(path, "lists no updates")
            continue
        for index, update in enumerate(updates, 1):
            where = "%s, update %d" % (path, index)
            if not isinstance(update, dict) or not text_of(update.get("package-ecosystem")):
                problem(where, "names no package-ecosystem")
                continue
            if "directory" not in update and "directories" not in update:
                problem(where, "names no directory")
            if not text_of((update.get("schedule") or {}).get("interval")):
                problem(where, "has no schedule interval")


# --- Links ------------------------------------------------------------------

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$")
INLINE = re.compile(
    r"\[(?:[^\[\]]|\[[^\[\]]*\])*\]"  # [text], which may hold one level of brackets
    r"\(\s*(<[^>\n]*>|[^\s()]+(?:\([^\s()]*\)[^\s()]*)*)"  # (target
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)"  # "title")
)
REFERENCE = re.compile(r"^ {0,3}\[[^\]]+\]:\s*(<[^>\n]*>|\S+)")
HTML = re.compile(r"(?:href|src)=[\"']([^\"']+)[\"']")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
OWN_ADDRESS = re.compile(re.escape(SELF) + r"(?:blob|tree)/main/[^\s)\"'>\]`]*")

headings = {}


def prose(text, spans=False):
    """The lines of a Markdown text with code blocks emptied, and code spans
    too unless spans is true."""
    lines, fence = [], None
    for line in text.split("\n"):
        match = FENCE.match(line)
        if match:
            mark = match.group(1)[0]
            if fence is None:
                fence = mark
            elif fence == mark:
                fence = None
            lines.append("")
        elif fence:
            lines.append("")
        elif spans:
            lines.append(line)
        else:
            lines.append(re.sub(r"`[^`]*`", "", line))
    return lines


def anchors(path):
    """The anchors GitHub gives the headings of a Markdown file."""
    if path not in headings:
        found, seen = set(), {}
        # A heading keeps the text of its code spans: "A build for `dev`"
        # is #a-build-for-dev.
        for line in prose(read(path), spans=True):
            match = HEADING.match(line)
            if not match:
                continue
            title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", match.group(1))
            anchor = re.sub(r"[^\w\- ]", "", title.strip().lower()).replace(" ", "-")
            count = seen.get(anchor, 0)
            seen[anchor] = count + 1
            found.add(anchor if count == 0 else "%s-%d" % (anchor, count))
        headings[path] = found
    return headings[path]


def check_target(path, target):
    target = target.strip("<>")
    if target.startswith(SELF):
        # An address of one of this repository's own files, written in full.
        match = re.match(r"(?:blob|tree)/main(/.*)?$", target[len(SELF):])
        if not match:
            return
        file, _, fragment = (match.group(1) or "/").partition("#")
    elif SCHEME.match(target) or target.startswith("//"):
        return
    else:
        file, _, fragment = target.partition("#")
    counted["links"] += 1
    file = unquote(file.split("?")[0])
    if file == "":
        destination = path
    elif file.startswith("/"):
        destination = os.path.normpath(file.lstrip("/") or ".")
    else:
        destination = os.path.normpath(os.path.join(os.path.dirname(path), file))
    destination = destination.replace(os.sep, "/")
    if destination.startswith("..") or not os.path.exists(destination):
        problem(path, "links to %s, which does not exist" % target)
        return
    if fragment and destination.endswith(".md"):
        if unquote(fragment).lower() not in anchors(destination):
            problem(path, "links to %s, but %s has no such heading" % (target, destination))


def check_links():
    for path in tree((".md",)):
        for line in prose(read(path)):
            for pattern in (INLINE, REFERENCE, HTML):
                for target in pattern.findall(line):
                    check_target(path, target)
    for path in tree():
        try:
            text = read(path)
        except UnicodeDecodeError:
            continue
        for address in OWN_ADDRESS.findall(text):
            check_target(path, address)


# --- Names and addresses ----------------------------------------------------

MAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)")


def example_domain(domain):
    labels = domain.lower().split(".")
    return labels[-1] in EXAMPLE_TOP or ".".join(labels[-2:]) in EXAMPLE_SECOND


def check_names_and_addresses():
    for path in tree():
        if path.endswith(".pem"):
            continue
        try:
            text = read(path)
        except UnicodeDecodeError:
            continue
        for number, line in enumerate(text.split("\n"), 1):
            where = "%s:%d" % (path, number)
            for found in OLD_NAMES.finditer(line):
                problem(where, "holds the old name %s" % found.group(0))
            for found in WRONG_FORMS.finditer(line):
                problem(where, "holds %s, a form of the names that is never written" % found.group(0))
            for found in MAIL.finditer(line):
                if not example_domain(found.group(1)):
                    problem(
                        where,
                        "holds the e-mail address %s; only the example domains are used"
                        % found.group(0),
                    )


def main():
    documents = json.load(sys.stdin)
    check_yaml(documents)
    check_workflows(documents)
    check_templates()
    check_issue_forms(documents)
    check_dependency_bot(documents)
    check_links()
    check_names_and_addresses()
    if problems:
        unique = list(dict.fromkeys(problems))
        print("\n".join(unique))
        print("\n%d problem%s" % (len(unique), "" if len(unique) == 1 else "s"))
        return 1
    print(
        "%d YAML files, %d Markdown files, %d links, %d uses of actions and "
        "workflows, %d issue forms: no problems"
        % (len(documents), len(tree((".md",))), counted["links"], counted["actions"], counted["forms"])
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
