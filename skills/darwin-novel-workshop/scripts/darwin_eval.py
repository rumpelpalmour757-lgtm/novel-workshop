#!/usr/bin/env python3
"""Bookkeeping for same-task A/B comparison of two workshop versions.

It freezes both skill trees, blinds paired outputs, seals verdicts before the
mapping is revealed and applies a fixed merge rule. It does not run models,
write fiction or judge quality; outputs and verdicts come from the evaluators.

Freezing also keeps a zip snapshot of each arm (restore one with `restore`) and
compares the constitution files of the two arms: a candidate that changes them
cannot be declared better unless the author's approval was recorded at freeze.
Since r5.59 it also compares the sections the registry lists under
protected_sections (module passages that hold the author's powers), each from its
heading to the next heading of the same or a higher level: a changed, renamed or
missing section blocks the same way. Line ends (CRLF, CR) and a leading BOM are evened out first.
Words outside a listed section (above its heading, in a section added right after
it, on another page) are not compared: a reviewer reads the diff for those.

Several runs of one question (r5.59): give each run its own task with the same
"group"; summarize merges a group into one question before it counts. Runs that
went both ways (improved once, regressed once) are insufficient evidence; improved
needs no run regressed, every run judged and at least one improved; on a hard
dimension any regressed run makes the question regressed.

Verdicts name the A/B files they were made on (r5.59): blind returns the SHA-256 of A.md and B.md as "packets"; the
coordinator notes them when handing the files out and copies them into the verdict's "packets" ({"A": ..., "B": ...}),
the reviewer does not fill them in. verdict refuses a verdict whose packets are missing or differ from the files this
evaluation sealed for the task. An evaluation directory started again blinds again, so a verdict made on the packets
an earlier directory handed out cannot be recorded in the new one when A and B came out the other way round there (it
would turn the reviewer's preference around); the check binds a verdict to the A/B bytes and labels, as the
coordinator noted them at hand-out, not to the directory. Where the new directory put the same files under the same
labels, the old verdict is taken, and it means what the reviewer meant. Hashes copied from the new directory's blind
instead of the hand-out record would get past the check. Verdicts sealed before r5.59 have no packets; they are
revealed and counted as before (verify checks sealed hashes, not the format of a sealed verdict).

FROZEN.json records where the arms were when they were frozen. In another place
(a copied package, another machine) those folders are UNAVAILABLE, which is not
the same as CHANGED: pass --baseline-root/--candidate-root for folders that must
match the frozen tree hashes, or --from-snapshots (verify, summarize) to check the
sealed snapshots instead. The sealed records themselves are never rewritten.

Before it writes a packet, blind looks for version clues in the two outputs (r5.58): the outputs' own paths, their
file names when the two differ, the two arm folders (as given at freeze and resolved), and every --identity-marker the
coordinator registers; a file name or relative path counts only as a whole name ("1.md" is not in "ch01.md"). Case,
full-width forms, invisible format characters and the two slashes are compared the same way; the text is also read
URL-decoded, with JSON \\u escapes decoded and without white space. A clue, an empty output or one that is not UTF-8
stops it with exit code 2 before anything is written, naming only the side; the outputs are never rewritten. Line
ending, byte order mark and final line break differences are listed as format_differences, and the packets keep both
outputs byte for byte. When freeze, blind, verdict or unblind fails part way, the files and folders it created are
removed and SEALS.log is cut back to its length before the command, so the same command can be run again.

Commands: freeze, verify, blind, verdict, unblind, summarize, restore.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import random
import re
import sys
import time
import unicodedata
from urllib.parse import unquote
import zipfile

RESULTS = {"A", "B", "tie", "insufficient", "untested"}
INDEPENDENT_MODES = {"independent_agent", "human"}
DECIDED = {"improved", "same", "regressed"}
OUTCOMES = ("improved", "regressed", "same", "insufficient", "untested")
# Constitution files inside an arm (an arm is a skills/ folder). Changing them needs the author's approval (CON-007).
GOVERNANCE_FILES = ("novel-workshop/CONSTITUTION.md", "novel-workshop/assets/constitution-rules.json")
REGISTRY_FILE = "novel-workshop/assets/constitution-rules.json"
FIXED_TIME = (2026, 1, 1, 0, 0, 0)
# r5.59: Markdown headings and fenced code, for the protected sections of module pages.
HEADING = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t]*$")
FENCE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")
SHA256 = re.compile(r"[0-9a-fA-F]{64}")


class EvalError(ValueError):
    pass


class IntegrityError(EvalError):
    def __init__(self, report):
        if report.get("status") == "ARMS_UNAVAILABLE":
            self.decision = "BLOCKED_ARMS_UNAVAILABLE"
            no_snapshots = any(source.get("note") == "this evaluation was frozen without snapshots"
                               for source in (report.get("arm_sources") or {}).values())
            if no_snapshots:
                # --from-snapshots was already used and cannot help (r5.3): only the moved arm folders can be checked.
                message = ("this evaluation was frozen without snapshots, so --from-snapshots cannot check it; nothing "
                           "was found changed. Pass --baseline-root/--candidate-root with folders that match the frozen "
                           "tree hashes")
            else:
                message = ("the frozen arm folders are not at the paths recorded in FROZEN.json (for example the "
                           "evaluation was copied elsewhere); nothing was found changed. Pass --baseline-root/"
                           "--candidate-root with folders that match the frozen tree hashes, or --from-snapshots to check "
                           "the sealed snapshots")
        else:
            self.decision = "BLOCKED_INTEGRITY"
            message = "evaluation integrity failed; restore the sealed material or start a new evaluation directory"
        super().__init__(message)
        self.report = report


def need(condition, message):
    if not condition:
        raise EvalError(message)


class NewFiles:
    """The files and folders one command creates (r5.58). If the command fails part way (a full disk, say), SEALS.log
    is cut back to its length before the command and they are removed, so the same command can be run again instead
    of leaving the evaluation COMPROMISED. A process that is killed cannot clean up: start a new evaluation directory."""

    def __init__(self, work):
        self.log = Path(work) / "SEALS.log"
        self.size = self.log.stat().st_size if self.log.exists() else None
        self.paths = []

    def add(self, path):
        """Note a path the command is about to create, with those of its folders that do not exist yet."""
        path = Path(path)
        missing = []
        for item in (path,) + tuple(path.parents):
            if item.exists():
                break
            missing.append(item)
        self.paths.extend(item for item in reversed(missing) if item not in self.paths)
        return path

    def __enter__(self):
        return self

    def __exit__(self, kind, error, trace):
        if kind is None:
            return False
        try:
            if self.size is None:
                self.log.unlink()
            else:
                os.truncate(self.log, self.size)
        except OSError:
            pass
        for path in reversed(self.paths):  # files before the folders that hold them; a folder goes only when empty
            try:
                if path.is_dir() and not path.is_symlink():
                    path.rmdir()
                else:
                    path.unlink()
            except OSError:
                pass
        return False


# Version clues in the outputs (r5.58). Only what is known is looked for: the coordinator's registered markers, the
# outputs' own paths, their file names when the two differ, and the arm folders. Role words and version numbers are
# not guessed ("候选稿" is ordinary workshop wording), and the outputs are never rewritten.
SEPARATOR_RUNS = re.compile(r"/+")
DOT_SEGMENTS = re.compile(r"(?<![^/])\./")
WHITESPACE = re.compile(r"\s+")
MARKER_EDGES = re.compile(r"^[\s/]+|[\s/]+$")
JSON_ESCAPE = re.compile(r"\\u([0-9a-fA-F]{4})")
# A file name or a relative path counts only as a whole name, not inside a longer one: "1.md" is not found in
# "ch01.md", nor "runs/1.md" in "reruns/1.md". Chinese next to it does not join it to a name.
NAME_BEFORE, NAME_AFTER = r"(?<![0-9a-z_.\-])", r"(?![0-9a-z_\-])"


def drop_format_characters(value):
    table = {ord(char): None for char in set(value) if unicodedata.category(char) == "Cf"}
    return value.translate(table) if table else value


def forms(value):
    """Case, full-width forms, invisible format characters and both slashes compared the same way; a second form drops
    white space, for a path broken over two lines."""
    value = drop_format_characters(unicodedata.normalize("NFKC", value).casefold()).replace("\\", "/")
    return {DOT_SEGMENTS.sub("", SEPARATOR_RUNS.sub("/", text)) for text in (value, WHITESPACE.sub("", value))}


def marker_forms(value):
    return {MARKER_EDGES.sub("", form) for form in forms(value)} - {""}


def json_unescaped(value):
    """JSON \\u escapes decoded (a path with Chinese folder names written by json.dumps); surrogate pairs joined."""
    value = JSON_ESCAPE.sub(lambda match: chr(int(match.group(1), 16)), value)
    return value.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")


def text_forms(value):
    found = forms(value)
    if "%" in value:
        found |= forms(unquote(value))
    if "\\u" in value:
        found |= forms(json_unescaped(value))
    return found


def path_values(path):
    """A path as given (unless it is a bare name, which says nothing about the side) and in full."""
    path = Path(path)
    return ([str(path)] if len(path.parts) > 1 else []) + [str(path.resolve())]


def layout(text):
    crlf = text.count("\r\n")
    styles = [name for name, count in (("CRLF", crlf), ("LF", text.count("\n") - crlf),
                                       ("CR", text.count("\r") - crlf)) if count]
    ending = text[len(text.rstrip("\r\n")):]
    return {"byte order mark": text.startswith("\ufeff"), "line endings": "+".join(styles) or None,
            "line breaks at the end": ending.count("\n") + ending.count("\r") - ending.count("\r\n")}


def format_differences(first, second):
    """Layout differences a reviewer could see; the packets keep both outputs byte for byte."""
    first, second = layout(first), layout(second)
    return [name for name in first if first[name] != second[name]
            and not (name == "line endings" and None in (first[name], second[name]))]


def check_outputs(sources, data, arm_folders, identity_markers):
    """Refuse before anything is written: an output that is empty or not UTF-8, or one that holds a known version
    marker. The messages name only the side, never the marker or the text around it."""
    markers, names = set(), set()
    for value in identity_markers:
        found = marker_forms(value) if isinstance(value, str) else set()
        need(bool(found), "an identity marker must contain text")
        markers |= found
    for value in arm_folders:
        markers |= marker_forms(value)
    for path in sources.values():
        for value in path_values(path):
            (markers if os.path.isabs(value) else names).update(marker_forms(value))
    file_names = {path.name for path in sources.values()}
    if len(file_names) > 1:  # a file name both sides share tells the reviewer nothing
        for value in sorted(file_names):
            names |= marker_forms(value)
    whole_names = [re.compile(NAME_BEFORE + re.escape(name) + NAME_AFTER) for name in sorted(names)]

    def holds_marker(text):
        found = text_forms(text)
        return (any(marker in form for form in found for marker in markers)
                or any(pattern.search(form) for form in found for pattern in whole_names))

    texts, refused = {}, []
    for arm in ("baseline", "candidate"):
        try:
            text = data[arm].decode("utf-8")
        except UnicodeDecodeError as error:
            refused.append("%s output is not valid UTF-8 (byte %d)" % (arm, error.start))
            continue
        if not drop_format_characters(text).strip():
            refused.append(arm + " output is empty")
            continue
        texts[arm] = text
    need(not refused, "; ".join(refused) + "; record that as the side's failure on this task (see SKILL.md) "
                                          "instead of running it again")
    found = [arm for arm, text in texts.items() if holds_marker(text)]
    if found:
        sides = found[0] + " output contains" if len(found) == 1 else "baseline and candidate outputs contain"
        raise EvalError(sides + " a known version marker; inspect it privately, keep the original and blind a copy "
                                "with only those places taken out (same file name, another folder; register the "
                                "original output's path with --identity-marker)")
    return format_differences(texts["baseline"], texts["candidate"])


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha_file(path):
    return sha_bytes(Path(path).read_bytes())


def tree(root):
    root = Path(root)
    need(root.is_dir(), "not a directory: " + str(root))
    files = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            files[path.relative_to(root).as_posix()] = sha_file(path)
    digest = sha_bytes(json.dumps(files, sort_keys=True).encode("utf-8"))
    return {"path": str(root.resolve()), "tree_sha256": digest, "file_count": len(files), "files": files}


def unique_keys(items):
    """A repeated key in one JSON object (say, one dimension judged twice) would silently keep only the last value."""
    value = {}
    for key, item in items:
        need(key not in value, "repeated JSON key %r in one object; write each key once" % key)
        value[key] = item
    return value


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def save(path, value, overwrite=False):
    path = Path(path)
    need(overwrite or not path.exists(), "refusing to overwrite " + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def seal(work, event, path):
    line = "%s\t%s\t%s\t%s\n" % (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), event,
                                 sha_file(path), Path(path).relative_to(work).as_posix())
    with (Path(work) / "SEALS.log").open("a", encoding="utf-8") as handle:
        handle.write(line)


def identifier(value):
    return (isinstance(value, str) and bool(value.strip()) and value not in {".", ".."}
            and not any(char in value for char in "/\\\t\r\n\0"))


def validate_registry(registry):
    need(isinstance(registry, dict), "TASKS.json must be an object")
    for key in ("tasks", "dimensions"):
        items = registry.get(key)
        need(isinstance(items, list) and bool(items), "TASKS.json needs a nonempty " + key + " list")
        need(all(isinstance(item, dict) and identifier(item.get("id")) for item in items),
             key + " need valid unique ids without path separators")
        need(len({item["id"] for item in items}) == len(items), "duplicate ids in " + key)
    need(all(task.get("split") in {"dev", "holdout"} for task in registry["tasks"]),
         "task.split must be dev or holdout")
    need(all(isinstance(dim.get("hard", False), bool) for dim in registry["dimensions"]),
         "dimension.hard must be a boolean")
    known = {dim["id"] for dim in registry["dimensions"]}
    for task in registry["tasks"]:
        # Optional: the dimensions this task is judged on (for example a delivery-note check judged
        # separately from the prose). Omitted means every registered dimension applies.
        if "dimensions" in task:
            need(isinstance(task["dimensions"], list) and bool(task["dimensions"])
                 and len(set(task["dimensions"])) == len(task["dimensions"]) and set(task["dimensions"]) <= known,
                 "task %s: dimensions must be a nonempty list of registered dimension ids" % task["id"])
    # Optional (r5.59): runs of one question are registered as tasks with the same "group" and merged by summarize.
    groups = {}
    for task in registry["tasks"]:
        if "group" in task:
            need(identifier(task["group"]), "task %s: group must be a valid id without path separators" % task["id"])
            groups.setdefault(task["group"], []).append(task)
    ids = {task["id"] for task in registry["tasks"]}
    for group, members in groups.items():
        need(len(members) >= 2, "group %s has one task; register each run of the question as a task with this group"
             % group)
        need(len({task["split"] for task in members}) == 1, "group %s mixes dev and holdout tasks" % group)
        need(len({tuple(sorted(applicable(task, registry))) for task in members}) == 1,
             "group %s: its tasks are judged on different dimensions" % group)
        need(group not in ids - {task["id"] for task in members}, "group %s is also the id of a task outside it" % group)
    return registry


def applicable(task, registry):
    return task.get("dimensions") or [dim["id"] for dim in registry["dimensions"]]


def merge_runs(values, hard):
    """One question's result on one dimension, from its runs (r5.59). Runs that went both ways are insufficient
    evidence; improved needs every run judged, none regressed and at least one improved. On a hard dimension any
    regressed run makes the question regressed: a broken constraint is not evened out by another run."""
    if "regressed" in values and (hard or "improved" not in values):
        return "regressed"
    if "regressed" in values:
        return "insufficient"
    if "untested" in values:
        return "untested"
    if "improved" in values:
        return "improved"
    return "same" if all(value == "same" for value in values) else "insufficient"


def freeze_registry(work):
    """Lock the final task set at first blind, after the skill arms are frozen."""
    target = work / "TASKS.FROZEN.json"
    if not target.exists():
        data = (work / "TASKS.json").read_bytes()
        registry = validate_registry(json.loads(data))
        save(target, {"frozen_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                      "frozen_at_stage": "first_blind", "sha256": sha_bytes(data), "registry": registry})
        seal(work, "task-registry", work / "TASKS.json")
        seal(work, "task-freeze", target)
    return load(target)["registry"]


def require_integrity(work, roots=None, from_snapshots=False):
    report = verify(work, roots, from_snapshots)
    if report["status"] != "OK":
        raise IntegrityError(report)
    return report


def snapshot(root, target):
    """Deterministic zip of an arm, so the old version can always be restored."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(Path(root).rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                info = zipfile.ZipInfo(path.relative_to(root).as_posix(), FIXED_TIME)
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, path.read_bytes())
    return {"file": target.relative_to(target.parent.parent).as_posix(), "sha256": sha_file(target)}


def relative_name(value):
    """A path inside an arm written the way tree() records it: relative, with "/" and nothing to resolve."""
    return (isinstance(value, str) and bool(value.strip()) and "\\" not in value and "\0" not in value
            and not PurePosixPath(value).is_absolute() and ".." not in PurePosixPath(value).parts
            and PurePosixPath(value).as_posix() == value)


def headings(lines):
    """(line index, level, title) of each Markdown heading, fenced code skipped."""
    found, fence = [], None
    for index, line in enumerate(lines):
        mark = FENCE.match(line)
        if mark:
            run = mark.group(1)
            if fence is None:
                fence = run
            elif run[0] == fence[0] and len(run) >= len(fence) and not line.strip().strip(run[0]):
                fence = None
            continue
        match = None if fence else HEADING.match(line)
        if match:
            found.append((index, len(match.group(1)), match.group(2)))
    return found


def section_of(text, title):
    """The section headed `title`, from its heading to the next heading of the same or a higher level, without the
    blank lines at its end. "missing" when no heading reads `title`, "ambiguous" when more than one does.
    A leading BOM is dropped and CRLF or CR line ends read as LF first, so a page saved with other line ends
    (a Windows checkout) gives the same section (r5.59 review)."""
    if text.startswith("\ufeff"):
        text = text[1:]
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    found = headings(lines)
    hits = [(index, level) for index, level, name in found if name == title]
    if len(hits) != 1:
        return "ambiguous" if hits else "missing"
    start, level = hits[0]
    end = next((index for index, other, _ in found if index > start and other <= level), len(lines))
    return "\n".join(lines[start:end]).rstrip()


def protected_list(root):
    """The protected_sections an arm's registry lists (r5.59), and what is wrong with the list if it cannot be read.
    An arm without the registry, or a registry without the key, lists none."""
    path = Path(root) / REGISTRY_FILE
    if not path.is_file():
        return [], None
    try:
        registry = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return [], "the registry is not readable JSON"
    items = registry.get("protected_sections", []) if isinstance(registry, dict) else None
    if not (isinstance(items, list) and all(isinstance(item, dict) and relative_name(item.get("file"))
                                            and isinstance(item.get("section"), str) and item["section"].strip()
                                            for item in items)):
        return [], "protected_sections must be a list of entries with a relative file and a section heading"
    return items, None


def section_label(entry):
    return "%s § %s" % (entry["file"], entry["section"])


def protected_sections(record, roots):
    """Compare the protected sections of the two arms (r5.59). Both arms' lists are read, so a candidate that drops
    an entry is still checked on it. A section that changed, or that one arm lacks or has twice, counts as changed."""
    entries, problems = {}, []
    for arm in ("baseline", "candidate"):
        items, problem = protected_list(roots[arm])
        if problem:
            problems.append("%s (%s): %s" % (REGISTRY_FILE, arm, problem))
        for item in items:
            entry = entries.setdefault((item["file"], item["section"]), {
                "file": item["file"], "section": item["section"], "part": item.get("part"), "listed_by": []})
            entry["listed_by"].append(arm)
    checked = []
    for entry in entries.values():
        for arm in ("baseline", "candidate"):
            path = Path(roots[arm]) / entry["file"]
            if not path.is_file():
                entry[arm] = "missing"
                continue
            data = path.read_bytes()
            need(sha_bytes(data) == record[arm]["files"].get(entry["file"]),
                 "%s changed in the %s arm while it was being frozen; freeze again" % (entry["file"], arm))
            try:
                found = section_of(data.decode("utf-8"), entry["section"])
            except UnicodeDecodeError:
                found = "not UTF-8"
            entry[arm] = found if found in ("missing", "ambiguous", "not UTF-8") else sha_bytes(found.encode("utf-8"))
        hashes = (entry["baseline"], entry["candidate"])
        if any(len(value) != 64 for value in hashes):
            entry["status"] = "missing_or_ambiguous"
        else:
            entry["status"] = "unchanged" if hashes[0] == hashes[1] else "changed"
        checked.append(entry)
    changed = problems + [section_label(entry) for entry in checked if entry["status"] != "unchanged"]
    return checked, changed


def governance(record, approval, roots=None):
    base, cand = record["baseline"]["files"], record["candidate"]["files"]
    changed = [name for name in GOVERNANCE_FILES if base.get(name) != cand.get(name)]
    result = {"files": list(GOVERNANCE_FILES), "changed": changed, "approval": approval}
    if roots is not None:
        result["sections"], result["sections_changed"] = protected_sections(record, roots)
    return result


def freeze(work, baseline, candidate, approval_path=None):
    work = Path(work)
    target = work / "FROZEN.json"
    record = {"baseline": tree(baseline), "candidate": tree(candidate),
              "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    for arm, root in (("baseline", baseline), ("candidate", candidate)):
        given = os.path.abspath(str(root))  # r5.58: the folder as given, before symbolic links (macOS /tmp, /var)
        if given != record[arm]["path"]:  # are resolved; blind looks for this spelling too
            record[arm]["given_path"] = given
    if target.exists():
        require_integrity(work)
        old = load(target)
        need(all(old[k]["tree_sha256"] == record[k]["tree_sha256"] for k in ("baseline", "candidate")),
             "arms already frozen with different content; start a new evaluation directory")
        return old
    need(record["baseline"]["tree_sha256"] != record["candidate"]["tree_sha256"], "baseline and candidate are identical")
    approval = None
    if approval_path is not None:
        approval = load(approval_path)
        need(isinstance(approval, dict) and all(isinstance(approval.get(k), str) and approval[k].strip()
                                                for k in ("author_decision", "source", "scope")),
             "constitution approval needs author_decision, source and scope (the author's own words and where they were given)")
    record["governance"] = governance(record, approval, {arm: record[arm]["path"] for arm in ("baseline", "candidate")})
    with NewFiles(work) as new:
        record["snapshots"] = {arm: snapshot(record[arm]["path"], new.add(work / "snapshots" / (arm + ".zip")))
                               for arm in ("baseline", "candidate")}
        save(new.add(target), record)
        seal(work, "freeze", target)
    return record


def restore(work, arm, destination):
    """Unpack a frozen arm into a new, empty folder and check it against the frozen tree hash."""
    work, destination = Path(work), Path(destination)
    frozen = load(work / "FROZEN.json")
    need(arm in ("baseline", "candidate"), "arm must be baseline or candidate")
    need("snapshots" in frozen, "this evaluation was frozen without snapshots")
    entry = frozen["snapshots"][arm]
    archive_path = work / entry["file"]
    need(sha_file(archive_path) == entry["sha256"], "snapshot does not match the sealed hash; refusing to restore")
    need(not destination.exists() or not any(destination.iterdir()), "destination must be new or empty: " + str(destination))
    with zipfile.ZipFile(archive_path) as archive:
        for name in archive.namelist():
            need(not name.startswith("/") and ".." not in Path(name).parts, "unsafe path in snapshot: " + name)
        archive.extractall(destination)
    restored = tree(destination)
    need(restored["tree_sha256"] == frozen[arm]["tree_sha256"], "restored files differ from the frozen tree")
    return {"arm": arm, "destination": str(destination), "tree_sha256": restored["tree_sha256"],
            "file_count": restored["file_count"]}


def snapshot_tree(work, frozen, arm):
    """The tree hash of an arm as sealed in its snapshot zip, computed like tree() without unpacking anything."""
    entry = frozen["snapshots"][arm]
    archive_path = Path(work) / entry["file"]
    need(archive_path.is_file() and sha_file(archive_path) == entry["sha256"], "snapshot missing or changed: " + entry["file"])
    files = {}
    with zipfile.ZipFile(archive_path) as archive:
        for info in archive.infolist():
            name = info.filename
            if name.endswith("/"):
                continue
            parts = PurePosixPath(name).parts
            need(not name.startswith("/") and "\\" not in name and ".." not in parts, "unsafe path in snapshot: " + name)
            if "__pycache__" in parts:
                continue
            need(name not in files, "duplicate entry in snapshot: " + name)
            files[name] = sha_bytes(archive.read(info))
    digest = sha_bytes(json.dumps(files, sort_keys=True).encode("utf-8"))
    return {"path": archive_path.as_posix(), "tree_sha256": digest, "file_count": len(files)}


def verify(work, roots=None, from_snapshots=False):
    """Check the frozen arms and every sealed record.

    Each arm is checked where FROZEN.json says it was, or in a relocated folder (roots), or in its sealed snapshot
    (from_snapshots). A folder that is simply not there is UNAVAILABLE, which is reported apart from CHANGED; the
    status is then ARMS_UNAVAILABLE instead of COMPROMISED, but still not OK."""
    work = Path(work)
    roots = {arm: Path(path) for arm, path in (roots or {}).items() if path is not None}
    report = {"baseline": "MISSING_OR_INVALID", "candidate": "MISSING_OR_INVALID", "tasks": "NOT_FROZEN"}
    sources = {}
    broken = []
    def problem(event, relative, reason):
        broken.append({"event": event, "file": relative, "reason": reason})
    try:
        frozen = load(work / "FROZEN.json")
        for arm in ("baseline", "candidate"):
            try:
                if from_snapshots:
                    source, path = "sealed_snapshot", None
                    if arm not in (frozen.get("snapshots") or {}):
                        report[arm] = "UNAVAILABLE"
                        sources[arm] = {"checked": source, "path": None, "note": "this evaluation was frozen without snapshots"}
                        continue
                    now = snapshot_tree(work, frozen, arm)
                else:
                    source = "relocated_root" if arm in roots else "frozen_path"
                    path = roots.get(arm, Path(frozen[arm]["path"]))
                    if not path.is_dir():
                        report[arm] = "UNAVAILABLE"
                        sources[arm] = {"checked": source, "path": str(path)}
                        continue
                    now = tree(path)
                report[arm] = "UNCHANGED" if now["tree_sha256"] == frozen[arm]["tree_sha256"] else "CHANGED"
                sources[arm] = {"checked": source, "path": str(path) if path is not None else now["path"],
                                "tree_sha256": now["tree_sha256"]}
            except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile):
                pass
    except (OSError, ValueError, KeyError, TypeError):
        problem("freeze", "FROZEN.json", "missing or invalid frozen arms")

    entries = set()
    log = work / "SEALS.log"
    for line in (log.read_text(encoding="utf-8").splitlines() if log.exists() else []):
        parts = line.split("\t")
        if len(parts) != 4:
            problem("log", "SEALS.log", "malformed seal entry")
            continue
        stamp, event, digest, relative = parts
        if Path(relative).is_absolute() or ".." in Path(relative).parts or "\\" in relative:
            problem(event, relative, "invalid seal path")
            continue
        if (event, relative) in entries:
            problem(event, relative, "duplicate seal entry")
        entries.add((event, relative))
        target = work / relative
        try:
            matches = target.is_file() and sha_file(target) == digest
        except OSError:
            matches = False
        if not matches:
            problem(event, relative, "missing or changed sealed file")

    required = {("freeze", "FROZEN.json")}
    artifacts = []
    for pattern, event in (("sealed/*.mapping.json", "blind"), ("verdicts/*.json", "verdict"),
                           ("revealed/*.json", "unblind"), ("packets/*/*.md", "packet")):
        for path in work.glob(pattern):
            artifacts.append(path)
            required.add((event, path.relative_to(work).as_posix()))
    task_lock = work / "TASKS.FROZEN.json"
    registry = None
    if task_lock.exists() or artifacts or any(event.startswith("task-") for event, _ in entries):
        required.update({("task-registry", "TASKS.json"), ("task-freeze", "TASKS.FROZEN.json")})
        report["tasks"] = "MISSING_OR_CHANGED"
        try:
            locked = load(task_lock)
            registry = validate_registry(locked["registry"])
            need(locked.get("frozen_at_stage") == "first_blind" and bool(locked.get("frozen_at")),
                 "missing task freeze stage or time")
            need(sha_file(work / "TASKS.json") == locked["sha256"]
                 and load(work / "TASKS.json") == registry, "task registry changed")
            report["tasks"] = "UNCHANGED"
        except (OSError, ValueError, KeyError, TypeError):
            problem("task-freeze", "TASKS.FROZEN.json", "missing, changed or invalid task registry; start a new evaluation")

    task_ids = {task["id"] for task in registry["tasks"]} if registry else set()
    for path in work.glob("sealed/*.mapping.json"):
        relative = path.relative_to(work).as_posix()
        try:
            record = load(path)
            task = record["task"]
            need(identifier(task) and task in task_ids and path.name == task + ".mapping.json", "unregistered task")
            need(set(record["mapping"]) == {"A", "B"}
                 and set(record["mapping"].values()) == {"baseline", "candidate"}, "invalid arm mapping")
            need(record["tasks_sha256"] == load(task_lock)["sha256"], "mapping uses a different task registry")
            for label, arm in record["mapping"].items():
                packet_file = "packets/" + task + "/" + label + ".md"
                required.add(("packet", packet_file))
                packet = record["packets"][label]
                need(packet["file"] == packet_file and packet["sha256"] == record["outputs"][arm]["sha256"]
                     and sha_file(work / packet_file) == packet["sha256"], "actual blinded output changed or missing")
        except (OSError, ValueError, KeyError, TypeError):
            problem("blind", relative, "invalid mapping, task registry or actual A/B packet")
    for path in artifacts:
        if path.parent.name == "verdicts" or path.parent.name == "revealed":
            task = path.stem
        elif path.parent.parent.name == "packets":
            task = path.parent.name
        else:
            continue
        required.add(("blind", "sealed/" + task + ".mapping.json"))
        if path.parent.name == "revealed":
            required.add(("verdict", "verdicts/" + task + ".json"))
    for event, relative in sorted(required - entries):
        problem(event, relative, "required seal is missing")
    try:
        snapshots = load(work / "FROZEN.json").get("snapshots", {})
    except (OSError, ValueError, KeyError, TypeError):
        snapshots = {}
    for arm, entry in snapshots.items():
        try:
            intact = (work / entry["file"]).is_file() and sha_file(work / entry["file"]) == entry["sha256"]
        except (OSError, KeyError, TypeError):
            intact = False
        if not intact:
            problem("snapshot", str(entry.get("file") if isinstance(entry, dict) else arm), "frozen arm snapshot missing or changed")
    report["seals"] = "INTACT" if not broken else "BROKEN"
    report["broken"] = broken
    report["arm_sources"] = sources
    arms = {report["baseline"], report["candidate"]}
    if arms == {"UNCHANGED"} and not broken:
        report["status"] = "OK"
    elif not broken and "UNAVAILABLE" in arms and arms <= {"UNCHANGED", "UNAVAILABLE"}:
        report["status"] = "ARMS_UNAVAILABLE"  # nothing is known to be changed; the folders are just not here
    else:
        report["status"] = "COMPROMISED"
    return report


def arm_folders(work, integrity):
    """The two frozen arm folders (resolved, and as given at freeze when that differs), and the folders they were
    checked in when --baseline-root/--candidate-root moved them; any of these written in an output tells the reviewer
    which side it is. An evaluation frozen before r5.58 has only the resolved folders."""
    frozen = load(work / "FROZEN.json")
    values = [frozen[arm][key] for arm in ("baseline", "candidate") for key in ("path", "given_path")
              if isinstance(frozen[arm].get(key), str)]
    for source in (integrity.get("arm_sources") or {}).values():
        if source.get("checked") == "relocated_root" and source.get("path"):
            values += path_values(source["path"])
    return values


def blind(work, task, baseline_output, candidate_output, seed=None, roots=None, identity_markers=()):
    work = Path(work)
    integrity = require_integrity(work, roots)
    registry = validate_registry(load(work / "TASKS.json"))
    tasks = {t["id"]: t for t in registry["tasks"]}
    need(task in tasks, "task is not registered in TASKS.json: " + task)
    rng = random.Random(seed) if seed is not None else random.SystemRandom()
    first = rng.choice(["baseline", "candidate"])
    mapping = {"A": first, "B": "candidate" if first == "baseline" else "baseline"}
    sources = {"baseline": Path(baseline_output), "candidate": Path(candidate_output)}
    data = {arm: path.read_bytes() for arm, path in sources.items()}
    packet = work / "packets" / task
    need(not packet.exists(), "packet already exists for " + task)
    identity_markers = [identity_markers] if isinstance(identity_markers, str) else list(identity_markers or ())
    # r5.58: nothing is written, and the task registry is not frozen, until both outputs pass this check.
    differences = check_outputs(sources, data, arm_folders(work, integrity), identity_markers)
    target = work / "sealed" / (task + ".mapping.json")
    with NewFiles(work) as new:
        new.add(work / "TASKS.FROZEN.json")
        freeze_registry(work)
        new.add(packet)
        packet.mkdir(parents=True)
        for label, arm in mapping.items():
            out = new.add(packet / (label + ".md"))
            out.write_bytes(data[arm])
            seal(work, "packet", out)
        record = {"task": task, "mapping": mapping,
                  "tasks_sha256": load(work / "TASKS.FROZEN.json")["sha256"],
                  "outputs": {arm: {"file": str(path), "sha256": sha_bytes(data[arm])} for arm, path in sources.items()},
                  "packets": {label: {"file": (packet / (label + ".md")).relative_to(work).as_posix(),
                                       "sha256": sha_bytes(data[arm])} for label, arm in mapping.items()},
                  "identity_markers": identity_markers, "format_differences": differences}
        save(new.add(target), record)
        seal(work, "blind", target)
    # r5.59: the two hashes the coordinator notes when handing the files out and copies into the verdict's "packets".
    return {"task": task, "packet": str(packet), "files": ["A.md", "B.md"],
            "packets": {label: item["sha256"] for label, item in record["packets"].items()},
            "format_differences": differences}


def record_verdict(work, task, verdict_path, roots=None):
    work = Path(work)
    require_integrity(work, roots)
    need(identifier(task), "invalid task id")
    need((work / "sealed" / (task + ".mapping.json")).exists(), "blind the registered task before recording a verdict")
    registry = load(work / "TASKS.FROZEN.json")["registry"]
    entry = next((t for t in registry["tasks"] if t["id"] == task), None)
    need(entry is not None, "task is not in the frozen registry: " + task)
    dims = set(applicable(entry, registry))
    verdict = load(verdict_path)
    need(verdict.get("task") == task, "verdict names a different task")
    need(isinstance(verdict.get("judge"), dict) and verdict["judge"].get("mode") in {"self_check", "independent_agent", "human"},
         "judge.mode must be self_check, independent_agent or human")
    need(isinstance(verdict.get("dimensions"), dict) and set(verdict["dimensions"]) <= dims,
         "verdict names a dimension that is not registered for this task")
    for dim, item in verdict["dimensions"].items():
        need(isinstance(item, dict) and item.get("result") in RESULTS, dim + ": result must be A, B, tie, insufficient or untested")
        need(item["result"] in {"insufficient", "untested"} or (isinstance(item.get("evidence"), str) and item["evidence"].strip()),
             dim + ": a decision needs quoted evidence")
    # r5.59: the verdict names the A/B files it was made on, as blind returned their hashes.
    packets = verdict.get("packets")
    need(isinstance(packets, dict) and set(packets) == {"A", "B"}
         and all(isinstance(value, str) and SHA256.fullmatch(value) for value in packets.values()),
         "verdict.packets must give the SHA-256 of A.md and B.md the reviewer was handed, as blind returned them: "
         '{"A": "<sha256>", "B": "<sha256>"}, written by the coordinator from the hand-out record, not by the reviewer')
    sealed = load(work / "sealed" / (task + ".mapping.json"))["packets"]
    need(all(packets[label].lower() == sealed[label]["sha256"] for label in ("A", "B")),
         "verdict.packets do not match the A/B files this evaluation directory sealed for %s: the verdict was made on "
         "other files (handed out by another evaluation directory or an earlier blind, where A and B may be the other "
         "way round, or with A and B swapped). Have the reviewer judge this directory's packets, or record that the "
         "task has no verdict here; do not change the hashes to make it fit" % task)
    need(not (work / "revealed" / (task + ".json")).exists(), "mapping already revealed; verdicts after reveal are not blind")
    target = work / "verdicts" / (task + ".json")
    with NewFiles(work) as new:
        save(new.add(target), verdict)
        seal(work, "verdict", target)
    return {"task": task, "sealed": str(target)}


def unblind(work, task, roots=None):
    work = Path(work)
    require_integrity(work, roots)
    need(identifier(task), "invalid task id")
    need((work / "verdicts" / (task + ".json")).exists(), "record the verdict before revealing the mapping")
    mapping = load(work / "sealed" / (task + ".mapping.json"))["mapping"]
    verdict = load(work / "verdicts" / (task + ".json"))
    translated = {}
    for dim, item in verdict["dimensions"].items():
        result = item["result"]
        if result in ("tie", "insufficient", "untested"):
            translated[dim] = "same" if result == "tie" else result
        else:
            translated[dim] = "improved" if mapping[result] == "candidate" else "regressed"
    revealed = {"task": task, "mapping": mapping, "candidate_vs_baseline": translated, "judge": verdict["judge"]}
    target = work / "revealed" / (task + ".json")
    with NewFiles(work) as new:
        save(new.add(target), revealed)
        seal(work, "unblind", target)
    return revealed


def summarize(work, roots=None, from_snapshots=False):
    work = Path(work)
    integrity = require_integrity(work, roots, from_snapshots)
    registry = validate_registry(load(work / "TASKS.json"))
    hard = {d["id"] for d in registry["dimensions"] if d.get("hard")}
    rows, runs = [], {}
    for task in registry["tasks"]:
        dims = applicable(task, registry)
        path = work / "revealed" / (task["id"] + ".json")
        result = dict.fromkeys(dims, "untested")
        judge = None
        if path.exists():
            revealed = load(path)
            result.update({dim: value for dim, value in revealed["candidate_vs_baseline"].items() if dim in result})
            judge = revealed["judge"]
        independent = bool(judge and judge.get("mode") in INDEPENDENT_MODES)
        row = {"task": task["id"], "split": task["split"], "judge": judge, "independent": independent, "results": result}
        if "group" in task:
            row["group"] = task["group"]
        rows.append(row)
        runs[task["id"]] = path.exists()
    # A question is a task, or the runs of one group merged (r5.59); everything below counts questions.
    questions, grouped = [], {}
    for row in rows:
        if "group" not in row:
            questions.append({"task": row["task"], "split": row["split"], "independent": row["independent"],
                              "results": row["results"], "revealed": runs[row["task"]]})
        elif row["group"] not in grouped:
            members = [other for other in rows if other.get("group") == row["group"]]
            grouped[row["group"]] = {
                "task": row["group"], "split": row["split"], "runs": [other["task"] for other in members],
                "independent": all(other["independent"] for other in members),
                "results": {dim: merge_runs([other["results"][dim] for other in members], dim in hard)
                            for dim in row["results"]},
                "revealed": all(runs[other["task"]] for other in members)}
            questions.append(grouped[row["group"]])
    hard_regressions, hard_gaps = [], []
    # Only independent verdicts are counted; self-checks stay visible in rows as diagnostics.
    tally = {split: dict.fromkeys(OUTCOMES, 0) for split in ("holdout", "dev")}
    holdout_judged, independent_holdout_judged = 0, 0
    for question in questions:
        result, independent = question["results"], question["independent"]
        if question["split"] == "holdout":
            if question["revealed"]:
                holdout_judged += 1
            if independent and any(value in DECIDED for value in result.values()):
                independent_holdout_judged += 1
            for dim in sorted(hard & set(result)):
                if not independent or result[dim] not in DECIDED:
                    hard_gaps.append({"task": question["task"], "dimension": dim,
                                      "reason": "not_independently_judged" if not independent else result[dim]})
        for dim, value in result.items():
            if independent:
                tally[question["split"]][value] += 1
            if value == "regressed" and dim in hard:
                hard_regressions.append({"task": question["task"], "dimension": dim, "split": question["split"],
                                         "independent": independent})
    frozen = load(work / "FROZEN.json")
    gov = frozen.get("governance") or {"files": list(GOVERNANCE_FILES), "changed": [], "approval": None}
    # Evaluations frozen before r5.59 compared no protected sections.
    sections_changed = gov.get("sections_changed") or []
    if (gov["changed"] or sections_changed) and not gov["approval"]:
        changed = gov["changed"] + ["the protected section " + label for label in sections_changed]
        decision = ("BLOCKED_CONSTITUTION_CHANGE: the candidate changes %s without a recorded author approval; "
                    "results are reported but the candidate cannot be declared better" % ", ".join(changed))
    elif any(r["split"] == "holdout" for r in hard_regressions):
        decision = "KEEP_BASELINE: hard-constraint regression on a held-out task"
    elif hard_gaps:
        decision = "INSUFFICIENT_EVIDENCE: every held-out hard constraint needs a conclusive independent verdict"
    elif not independent_holdout_judged:
        decision = "INSUFFICIENT_EVIDENCE: no held-out task has a conclusive independent blind verdict"
    elif hard_regressions:
        decision = "REVIEW_REQUIRED: hard-constraint regression on a development task"
    elif tally["holdout"]["improved"] > tally["holdout"]["regressed"]:
        decision = "CANDIDATE_BETTER_ON_HELD_OUT_TASKS: author acceptance still pending"
    else:
        decision = "NO_CLEAR_IMPROVEMENT: keep baseline unless the author decides otherwise"
    author = load(work / "AUTHOR.json") if (work / "AUTHOR.json").exists() else {"verdict": "pending"}
    summary = {"decision": decision,
               "decision_basis": "independent verdicts on held-out tasks only; development tasks and self-checks are reported but never decide",
               "governance": {"changed": gov["changed"], "sections_changed": sections_changed,
                              "approved": bool(gov["approval"]), "approval": gov["approval"]},
               "holdout": tally["holdout"], "dev": tally["dev"],
               "improved": tally["holdout"]["improved"], "regressed": tally["holdout"]["regressed"],
               "hard_regressions": hard_regressions, "holdout_tasks_judged": holdout_judged,
               "holdout_tasks_independently_judged": independent_holdout_judged, "holdout_hard_gaps": hard_gaps,
               "author": author, "rows": rows, "integrity": integrity,
               "limits": ("自查保留为诊断，不计独立改善或独立留出门槛；独立身份由调用方如实声明，脚本不能证明评审者没看过映射；"
                          "本地哈希不能防御同时重写所有记录；同一模型不同上下文不等于人工或跨模型评审；一次测试不推广到全部题材。")}
    if grouped:
        summary["questions"] = [{key: value for key, value in question.items() if key != "revealed"}
                                for question in grouped.values()]
        summary["group_rule"] = ("同一组的几次运行先合成一道题再算：一次改善、一次退步的记证据不足；每次都评了、没有一次退步、"
                                 "至少一次改善的才记改善；硬约束维度上有一次退步就记退步。几次也说不上稳定，报告里照实写几次。")
    return summary


def utf8_stdio():
    """Reports are UTF-8 on every platform; a Windows pipe would otherwise use the local code page."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def main():
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("freeze")
    p.add_argument("work", type=Path)
    p.add_argument("--baseline", type=Path, required=True)
    p.add_argument("--candidate", type=Path, required=True)
    p.add_argument("--constitution-approval", type=Path,
                   help="JSON with author_decision, source, scope: the author's approval for changing the constitution")
    def relocatable(p, snapshots=False):
        p.add_argument("--baseline-root", type=Path,
                       help="where the frozen baseline arm is now; its tree hash must equal the frozen one")
        p.add_argument("--candidate-root", type=Path,
                       help="where the frozen candidate arm is now; its tree hash must equal the frozen one")
        if snapshots:
            p.add_argument("--from-snapshots", action="store_true",
                           help="check both arms against their sealed snapshot zips instead of folders (replaying a "
                                "finished evaluation somewhere else)")
    p = commands.add_parser("verify")
    p.add_argument("work", type=Path)
    relocatable(p, snapshots=True)
    p = commands.add_parser("blind")
    p.add_argument("work", type=Path)
    p.add_argument("--task", required=True)
    p.add_argument("--baseline-output", type=Path, required=True)
    p.add_argument("--candidate-output", type=Path, required=True)
    p.add_argument("--seed", type=int)
    p.add_argument("--identity-marker", action="append", default=[],
                   help="a version label, folder name or path neither output may contain (repeat for each one)")
    relocatable(p)
    p = commands.add_parser("verdict")
    p.add_argument("work", type=Path)
    p.add_argument("--task", required=True)
    p.add_argument("--file", type=Path, required=True)
    relocatable(p)
    p = commands.add_parser("unblind")
    p.add_argument("work", type=Path)
    p.add_argument("--task", required=True)
    relocatable(p)
    p = commands.add_parser("summarize")
    p.add_argument("work", type=Path)
    relocatable(p, snapshots=True)
    p = commands.add_parser("restore")
    p.add_argument("work", type=Path)
    p.add_argument("--arm", required=True)
    p.add_argument("--to", type=Path, required=True)
    args = parser.parse_args()
    roots = {"baseline": getattr(args, "baseline_root", None), "candidate": getattr(args, "candidate_root", None)}
    snapshots = getattr(args, "from_snapshots", False)
    try:
        if snapshots and any(roots.values()):
            raise EvalError("use either --from-snapshots or --baseline-root/--candidate-root, not both")
        if args.command == "freeze":
            result = freeze(args.work, args.baseline, args.candidate, args.constitution_approval)
            result = {k: ({"tree_sha256": v["tree_sha256"], "file_count": v["file_count"]} if k in ("baseline", "candidate")
                          else v) for k, v in result.items()}
        elif args.command == "verify":
            result = verify(args.work, roots, snapshots)
        elif args.command == "blind":
            result = blind(args.work, args.task, args.baseline_output, args.candidate_output, args.seed, roots,
                           args.identity_marker)
        elif args.command == "verdict":
            result = record_verdict(args.work, args.task, args.file, roots)
        elif args.command == "unblind":
            result = unblind(args.work, args.task, roots)
        elif args.command == "restore":
            result = restore(args.work, args.arm, args.to)
        else:
            result = summarize(args.work, roots, snapshots)
    except IntegrityError as exc:
        print(json.dumps({"status": "BLOCKED", "decision": exc.decision + ": " + str(exc),
                          "integrity": exc.report}, ensure_ascii=False, indent=2))
        return 2
    except (EvalError, OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"status": "ERROR", "message": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
