"""Check living documentation against the repository it describes.

Usage:
    python -B check_docs.py <docs folder or file>... [--repo DIR] [--templates DIR]
        [--ignore PATTERN]... [--history NAME]... [--allow-code PREFIX]... [--strict]

Errors (exit 1): cited paths, links, anchors and Code Touch Map symbols that do not exist,
unfilled template placeholders and machine-specific paths.
Warnings (exit 0 unless --strict): line budgets, plan codes, long table cells, documents
missing from their index, paths not written from the repository root and bare file names
found nowhere.

It cannot tell whether a sentence is true. Standard library only.
"""

from __future__ import annotations

import argparse
import fnmatch
import os
import re
import sys
from pathlib import Path
from typing import NamedTuple
from urllib.parse import unquote


class Finding(NamedTuple):
    path: str
    line: int
    severity: str
    code: str
    detail: str


# Records of the past may name things that have since gone.
HISTORY_FOLDERS = ("adr", "implementation-plan", "technical-design-document", "legacy", "archive")
BUILD_FOLDERS = frozenset(
    {".git", ".venv", ".next", "__pycache__", "node_modules", "target", "build", "dist", "coverage"}
)
CODE_EXTENSIONS = frozenset(
    "c cpp cs css go gradle h html java js json jsx kt md php proto ps1 py rb rs scss sh sql "
    "swift tf toml ts tsx xml yaml yml".split()
)
# Templates use some of these words too, so a tag counts as HTML only when bare or carrying attributes.
HTML_ELEMENTS = frozenset(
    "a area article aside audio b body br button canvas caption code data details dialog div em figure "
    "footer form head header html i iframe img input kbd label li link main map menu meta nav object ol "
    "option p pre script section select slot source span strong style sub summary sup svg table tbody td "
    "template th thead time title tr ul var video".split()
)
PARENT_LINE_BUDGET = 250
CHILD_LINE_BUDGET = 300
CELL_WORD_BUDGET = 25

COMMENT = re.compile(r"<!--.*?-->", re.S)
INLINE_CODE = re.compile(r"`([^`\n]+)`")
LINK = re.compile(r"\]\((<[^>\n]*>|(?:[^()\s]|\([^()\s]*\))+)(?:\s+\"[^\"\n]*\")?\)")
LINK_LABEL = re.compile(r"\[(?:[^\[\]\n]|\[[^\[\]\n]*\])*\]\(")
VARIABLE = re.compile(r"[A-Z][A-Z0-9]*(_[A-Z0-9]+)+")
ANGLE = re.compile(r"<[^<>\n]+>")
# Template text nobody filled in starts with a letter; "<0 or >" is a pair of comparison signs.
WORDED = re.compile(r"<[A-Za-z][^<>]*(?<!\s)>")
# Environment files are left out of Git on purpose; example copies are committed.
LOCAL_ENV = re.compile(r"\.env(\.(?!\S*(example|sample|template))\S+)?")
MACHINE_PATH = re.compile(r"(?:\b[A-Za-z]:[\\/](?!\.\.\.)|file://(?=[^\s`|)\].])|(?<![\w.])/Users/\w+/)[^\s`|)\]]*")
PLAN_CODE = re.compile(
    r"\bPhase \d+\b|(?<![\w-])(?!(?:ADR|AES|CVE|GPT|HS|ISO|RFC|RS|ES|RSA|SHA|TLS|UTF)-)"
    r"(?:[A-Z]{1,4}-)?[A-Z]{1,3}-\d{2,}\b"
)


def _blank(match: re.Match) -> str:
    """Hide a span while keeping line numbers."""
    return re.sub(r"[^\n]", " ", match.group(0))


def _split_fences(text: str) -> tuple[str, str]:
    """Return (text outside fenced blocks, text inside them), both keeping line numbers."""
    outside, inside, fence = [], [], None
    for line in text.split("\n"):
        marker = re.match(r"\s*(`{3,}|~{3,})", line)
        code = ""
        if fence is None and marker:
            fence = marker.group(1)
            line = ""
        elif fence is not None:
            if marker and marker.group(1).startswith(fence):
                fence = None
            else:
                code = line
            line = ""
        outside.append(line)
        inside.append(code)
    return "\n".join(outside), "\n".join(inside)


def _without_fences(text: str) -> str:
    return _split_fences(text)[0]


def _target(match: re.Match) -> str:
    """A link target, without the angle brackets that may wrap one containing spaces."""
    value = match.group(1)
    return value[1:-1] if value.startswith("<") and value.endswith(">") else value


def _line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _slugs(text: str) -> set[str]:
    anchors = set(re.findall(r"<a\s+(?:name|id)=\"([^\"]+)\"", text))
    seen: dict[str, int] = {}
    for heading in re.findall(r"^#{1,6}\s+(.+?)\s*#*$", _without_fences(text), re.M):
        plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading).replace("`", "")
        slug = re.sub(r"[^\w\- ]", "", plain.strip().lower()).replace(" ", "-")
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        anchors.add(f"{slug}-{count}" if count else slug)
    return anchors


def _template_placeholders(templates: Path | None) -> set[str]:
    found: set[str] = set()
    if templates and templates.is_dir():
        for template in templates.rglob("*-template.md"):
            text = COMMENT.sub(_blank, template.read_text(encoding="utf-8", errors="replace"))
            found.update(t for t in ANGLE.findall(text) if not _is_html(t))
    return found


def _is_html(token: str) -> bool:
    inner = token.strip("<>/ ")
    name = inner.split(" ", 1)[0].lower()
    tag = inner.lower() in (name, "details open") or "=" in inner
    return (name in HTML_ELEMENTS and tag) or "://" in token or "@" in token


def _is_skipped(folder: str, name: str) -> bool:
    """Build output, or the other copies of the repository that .claude/worktrees holds."""
    return name in BUILD_FOLDERS or (name == "worktrees" and Path(folder).name == ".claude")


class Checker:
    def __init__(self, repo: Path, templates: Path | None, ignore, history, allow_codes=()):
        self.repo = repo.resolve()
        self.templates = templates.resolve() if templates else None
        self.ignore = list(ignore)
        self.history = set(history)
        self.allowed = tuple(f"{prefix.rstrip('-')}-" for prefix in allow_codes)
        self.placeholders = _template_placeholders(self.templates)
        self.top_level = {entry.name for entry in self.repo.iterdir()}
        self._files: list[str] | None = None
        self._file_names: set[str] | None = None
        self.findings: list[Finding] = []

    def relative(self, path: Path) -> str:
        return Path(os.path.relpath(path, self.repo)).as_posix()

    def is_template(self, path: Path) -> bool:
        return self.templates is not None and path.resolve().is_relative_to(self.templates)

    def add(self, doc: Path, line: int, severity: str, code: str, detail: str) -> None:
        self.findings.append(Finding(self.relative(doc), line, severity, code, detail))

    def files(self) -> list[str]:
        """Every repository file, as a '/'-led relative path, build output and worktrees excluded."""
        if self._files is None:
            self._files = []
            for folder, folders, names in os.walk(self.repo):
                folders[:] = [name for name in folders if not _is_skipped(folder, name)]
                prefix = "/" + self.relative(Path(folder)) if Path(folder) != self.repo else ""
                self._files.extend(f"{prefix}/{name}" for name in names)
        return self._files

    def file_names(self) -> set[str]:
        if self._file_names is None:
            self._file_names = {path.rsplit("/", 1)[1] for path in self.files()}
        return self._file_names

    def check_file(self, doc: Path) -> None:
        raw = doc.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        text = COMMENT.sub(_blank, raw)
        prose, fenced = _split_fences(text)
        history = bool(self.history.intersection(Path(self.relative(doc)).parts[:-1]))

        template = self.is_template(doc)
        # A template's links point at files it will sit beside once copied.
        if not (template and doc.name.endswith("-template.md")):
            self.check_links(doc, prose, "warning" if history else "error")
        if template:
            self.check_machine_paths(doc, text)
            return
        if history:
            return
        self.check_machine_paths(doc, text)
        self.check_cited_paths(doc, prose)
        self.check_placeholders(doc, prose, fenced)
        self.check_tables(doc, prose)
        if not fnmatch.fnmatch(doc.name.lower(), "*tracker*.md"):
            self.check_plan_codes(doc, prose)
        self.check_budget(doc, raw)
        self.check_index(doc)

    def check_links(self, doc: Path, prose: str, severity: str) -> None:
        for match in LINK.finditer(INLINE_CODE.sub(_blank, prose)):
            target = _target(match)
            if "<" in target or re.match(r"[a-z][a-z0-9+.-]+:", target, re.I):
                continue
            name, _, anchor = unquote(target).partition("#")
            if not name:
                path = doc
            elif name.startswith("/"):
                path = self.repo / name.lstrip("/")
            else:
                path = doc.parent / name
            line = _line_of(prose, match.start())
            if not path.exists():
                self.add(doc, line, severity, "broken-link", target)
            elif anchor and path.suffix == ".md" and path.is_file():
                if anchor.lower() not in _slugs(path.read_text(encoding="utf-8", errors="replace")):
                    self.add(doc, line, severity, "broken-link", target)

    def check_machine_paths(self, doc: Path, text: str) -> None:
        for match in MACHINE_PATH.finditer(text):
            self.add(doc, _line_of(text, match.start()), "error", "machine-path", match.group(0))

    def cited_path(self, token: str) -> str | None:
        """Return the repository path a code span names, or None when it is something else."""
        token = re.sub(r":\d+(-\d+)?$", "", token.strip().split("#")[0].split("::")[0])
        if "/" not in token or re.search(r"[\s*<>{}|$]|\.\.\.|://", token):
            return None
        if token.startswith(("/", "-", "@", "~", "./", "../")) or re.match(r"[A-Za-z]:", token):
            return None
        parts = [part for part in token.split("/") if part]
        extension = parts[-1].rsplit(".", 1)[-1].lower() if "." in parts[-1] else ""
        if parts[0] not in self.top_level:
            if extension not in CODE_EXTENSIONS or VARIABLE.fullmatch(parts[0]):
                return None
        if BUILD_FOLDERS.intersection(parts) or LOCAL_ENV.fullmatch(parts[-1]):
            return None
        if any(fnmatch.fnmatch(token, p) for p in self.ignore):
            return None
        return token

    def check_cited_paths(self, doc: Path, prose: str) -> None:
        labels = [match.span() for match in LINK_LABEL.finditer(prose)]
        for match in INLINE_CODE.finditer(prose):
            if any(start <= match.start() < end for start, end in labels):
                continue
            token = match.group(1).strip()
            line = _line_of(prose, match.start())
            path = self.cited_path(token)
            if path:
                if not (self.repo / path).exists():
                    suffix = "/" + path.rstrip("/")
                    full = next((f for f in self.files() if f.endswith(suffix)), None)
                    if full:
                        self.add(doc, line, "warning", "partial-path", f"{path} is {full[1:]}")
                    else:
                        self.add(doc, line, "error", "missing-path", path)
            elif re.fullmatch(r"[\w.-]+\.(\w+)", token) and token.rsplit(".", 1)[1] in CODE_EXTENSIONS - {"md"}:
                if token not in self.file_names():
                    self.add(doc, line, "warning", "unknown-file", token)

    def check_placeholders(self, doc: Path, prose: str, fenced: str) -> None:
        """Flag template text left unfilled, not the same word inside a longer value."""
        found: dict[tuple[int, str], None] = {}
        for match in ANGLE.finditer(INLINE_CODE.sub(_blank, prose)):
            token = match.group(0)
            worded = " " in token and WORDED.fullmatch(token) and not _is_html(token)
            if token in self.placeholders or worded:
                found[(_line_of(prose, match.start()), token)] = None
        for match in INLINE_CODE.finditer(prose):
            span = match.group(1).strip()
            lead = ANGLE.match(span)
            if lead and lead.group(0) in self.placeholders and span[lead.end() :][:1] in ("", "/"):
                found[(_line_of(prose, match.start()), lead.group(0))] = None
        for number, line in enumerate(fenced.split("\n"), 1):
            for match in ANGLE.finditer(line):
                token = match.group(0)
                folder = line[match.end() :].startswith("/")
                if token in self.placeholders and (" " in token or folder or line.strip() == token):
                    found[(number, token)] = None
        for line, token in sorted(found, key=lambda item: item[0]):
            self.add(doc, line, "error", "placeholder", token)

    def check_tables(self, doc: Path, prose: str) -> None:
        header: list[str] | None = None
        for number, line in enumerate(prose.split("\n"), 1):
            if not line.lstrip().startswith("|"):
                header = None
                continue
            cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
            if all(re.fullmatch(r":?-+:?", cell) for cell in cells):
                continue
            if any(len(cell.split()) > CELL_WORD_BUDGET for cell in cells):
                self.add(doc, number, "warning", "long-cell", f"over {CELL_WORD_BUDGET} words")
            if header is None:
                header = [cell.lower() for cell in cells]
            else:
                self.check_symbol(doc, number, dict(zip(header, cells)))

    def row_files(self, cell: str) -> list[str]:
        """The files a Path cell lists, or nothing when one of them cannot be found."""
        found: list[str] = []
        for span in INLINE_CODE.findall(cell):
            # A bare name after a full path sits in the same folder.
            if "/" not in span and found:
                span = f"{found[-1].rsplit('/', 1)[0]}/{span}"
            if not (self.repo / span).is_file():
                return []
            found.append(span)
        return found

    def check_symbol(self, doc: Path, line: int, row: dict[str, str]) -> None:
        cell = row.get("key symbol", row.get("entry point or symbol", ""))
        symbols = [
            match.group(1)
            for match in (re.fullmatch(r"([A-Za-z_]\w*)(?:\(\))?", s) for s in INLINE_CODE.findall(cell))
            if match
        ]
        paths = self.row_files(row.get("path", "")) if symbols else []
        if not paths:
            return
        content = "\n".join((self.repo / p).read_text(encoding="utf-8", errors="replace") for p in paths)
        for symbol in dict.fromkeys(symbols):
            if not re.search(rf"(?<!\w){re.escape(symbol)}(?!\w)", content):
                self.add(doc, line, "error", "missing-symbol", f"{symbol} in {', '.join(paths)}")

    def check_plan_codes(self, doc: Path, prose: str) -> None:
        visible = LINK.sub(_blank, prose)
        for number, line in enumerate(visible.split("\n"), 1):
            codes = [match.group(0) for match in PLAN_CODE.finditer(line)]
            codes = [code for code in codes if not code.startswith(self.allowed)]
            if codes:
                self.add(doc, number, "warning", "plan-code", ", ".join(dict.fromkeys(codes)))

    def feature_position(self, doc: Path) -> str | None:
        """'parent' for features/<name>/README.md, 'child' for its other documents."""
        parts = Path(self.relative(doc)).parts
        if len(parts) >= 3 and parts[-3] == "features":
            return "parent" if parts[-1] == "README.md" else "child"
        return None

    def check_budget(self, doc: Path, raw: str) -> None:
        position = self.feature_position(doc)
        if position:
            budget = PARENT_LINE_BUDGET if position == "parent" else CHILD_LINE_BUDGET
            count = len(raw.splitlines())
            if count > budget:
                self.add(doc, 1, "warning", "line-budget", f"{count} lines, budget {budget}")

    def check_index(self, doc: Path) -> None:
        position = self.feature_position(doc)
        if not position:
            return
        index = doc.parent.parent / "README.md" if position == "parent" else doc.parent / "README.md"
        if not index.is_file():
            return
        text = index.read_text(encoding="utf-8", errors="replace")
        linked = {
            (index.parent / unquote(_target(m).split("#")[0])).resolve()
            for m in LINK.finditer(text)
        }
        if doc.resolve() not in linked:
            self.add(doc, 1, "warning", "not-indexed", f"not linked from {self.relative(index)}")

    def documents(self, target: Path):
        if target.is_file():
            yield target
            return
        # Templates are left out of a wider folder, not out of a check aimed at them.
        aimed = self.is_template(target)
        # Resolved, so that a target spelled ".." still shows whether it is the .claude folder.
        for folder, folders, files in os.walk(target.resolve()):
            folders[:] = sorted(
                name
                for name in folders
                if not _is_skipped(folder, name) and (aimed or not self.is_template(Path(folder) / name))
            )
            for name in sorted(files):
                if name.endswith(".md"):
                    yield Path(folder) / name


def check(targets, repo, templates=None, ignore=(), history=HISTORY_FOLDERS, allow_codes=()) -> list[Finding]:
    templates = Path(templates) if templates else None
    checker = Checker(Path(repo), templates, ignore, history, allow_codes)
    for doc in dict.fromkeys(d.resolve() for t in targets for d in checker.documents(Path(t))):
        checker.check_file(doc)
    return sorted(checker.findings, key=lambda item: (item.path, item.line))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("targets", nargs="+", type=Path, help="documentation folders or files")
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="repository root (default: here)")
    parser.add_argument(
        "--templates",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="folder of *-template.md files (default: the folder above this script)",
    )
    parser.add_argument("--ignore", action="append", default=[], help="path pattern not to check")
    parser.add_argument("--history", action="append", default=[], help="extra history folder name")
    parser.add_argument(
        "--allow-code", action="append", default=[], help="identifier prefix the project keeps, such as G"
    )
    parser.add_argument("--strict", action="store_true", help="fail on warnings too")
    args = parser.parse_args(argv)

    missing = [str(path) for path in [args.repo, *args.targets] if not path.exists()]
    if missing:
        print(f"not found: {', '.join(missing)}", file=sys.stderr)
        return 2

    history = (*HISTORY_FOLDERS, *args.history)
    checker = Checker(args.repo, args.templates, args.ignore, history, args.allow_code)
    documents = list(dict.fromkeys(d.resolve() for t in args.targets for d in checker.documents(t)))
    for doc in documents:
        checker.check_file(doc)
    for item in sorted(checker.findings, key=lambda f: (f.path, f.line)):
        print(f"{item.path}:{item.line}: {item.severity} {item.code}: {item.detail}")
    errors = sum(item.severity == "error" for item in checker.findings)
    warnings = len(checker.findings) - errors
    print(f"{errors} error(s), {warnings} warning(s) in {len(documents)} file(s)")
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
