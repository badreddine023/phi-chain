"""Validate Markdown structure and documentation links.

The default mode is deterministic and offline: it checks Markdown files,
local links, and local heading anchors. Use ``--check-external`` when a
network-backed URL check is wanted.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlparse
from urllib.request import Request, urlopen

SKIP_DIRECTORIES = {".git", ".github", ".pytest_cache", ".ruff_cache", "node_modules", "venv", ".venv"}
FENCE_RE = re.compile(r"^\s{0,3}(```+|~~~+)")
HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})(?:\s+(.+?)\s*|)$")
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
AUTOLINK_RE = re.compile(r"<((?:https?://|mailto:)[^>]+)>")


@dataclass(frozen=True)
class Finding:
    path: Path
    line: int
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.message}"


def markdown_files(root: Path) -> list[Path]:
    """Return Markdown files below root in stable order."""
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in {".md", ".markdown"}:
            continue
        if any(part in SKIP_DIRECTORIES for part in path.relative_to(root).parts):
            continue
        files.append(path)
    return sorted(files)


def github_anchor(text: str) -> str:
    """Create GitHub's common heading slug form for local anchor checks."""
    text = re.sub(r"[`*_~]", "", text.lower())
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    return re.sub(r"\s+", "-", text.strip())


def headings(lines: list[str]) -> set[str]:
    anchors: set[str] = set()
    counts: dict[str, int] = {}
    for line in lines:
        match = HEADING_RE.match(line)
        if not match or not match.group(2):
            continue
        base = github_anchor(match.group(2))
        number = counts.get(base, 0)
        counts[base] = number + 1
        anchors.add(base if number == 0 else f"{base}-{number}")
    return anchors


def link_target(raw_target: str) -> str:
    """Strip optional Markdown title syntax from a link destination."""
    target = raw_target.strip()
    if target.startswith("<") and ">" in target:
        return target[1 : target.index(">")]
    return target.split()[0] if target.split() else ""


def is_external(target: str) -> bool:
    return urlparse(target).scheme in {"http", "https", "mailto"}


def check_external_url(url: str, timeout: float) -> str | None:
    request = Request(url, method="HEAD", headers={"User-Agent": "phi-chain-doc-check/1.0"})
    try:
        with urlopen(request, timeout=timeout) as response:
            if response.status >= 400:
                return f"external link returned HTTP {response.status}"
            return None
    except HTTPError as error:
        if error.code not in {403, 405, 501}:
            return f"external link returned HTTP {error.code}"
    except (URLError, TimeoutError, OSError) as error:
        return f"external link check failed: {error.reason if hasattr(error, 'reason') else error}"

    request = Request(url, method="GET", headers={"User-Agent": "phi-chain-doc-check/1.0"})
    try:
        with urlopen(request, timeout=timeout) as response:
            if response.status >= 400:
                return f"external link returned HTTP {response.status}"
    except (HTTPError, URLError, TimeoutError, OSError) as error:
        status = getattr(error, "code", None)
        return f"external link check failed{f' with HTTP {status}' if status else ''}"
    return None


def check_file(path: Path, root: Path, check_external: bool = False, timeout: float = 5.0) -> list[Finding]:
    findings: list[Finding] = []
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        return [Finding(path, 1, f"file is not valid UTF-8: {error}")]

    lines = text.splitlines()
    anchors = headings(lines)
    fence: str | None = None

    for line_number, line in enumerate(lines, 1):
        fence_match = FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(1)[0]
            if fence is None:
                fence = marker
            elif marker == fence:
                fence = None
            continue

        if fence is not None:
            continue

        if line.startswith("#") and not HEADING_RE.match(line):
            findings.append(Finding(path, line_number, "heading must have a space after #"))

        for match in LINK_RE.finditer(line):
            target = link_target(match.group(1))
            if not target:
                findings.append(Finding(path, line_number, "link has an empty destination"))
                continue
            findings.extend(check_link(path, line_number, target, anchors, root, check_external, timeout))

        for match in AUTOLINK_RE.finditer(line):
            target = match.group(1)
            if check_external and target.startswith(("http://", "https://")):
                error = check_external_url(target, timeout)
                if error:
                    findings.append(Finding(path, line_number, error + f": {target}"))

    if fence is not None:
        findings.append(Finding(path, len(lines) or 1, f"unclosed {fence * 3} fenced code block"))
    return findings


def check_link(
    source: Path,
    line_number: int,
    target: str,
    source_anchors: set[str],
    root: Path,
    check_external: bool,
    timeout: float,
) -> list[Finding]:
    if is_external(target):
        if check_external and target.startswith(("http://", "https://")):
            error = check_external_url(target, timeout)
            return [Finding(source, line_number, error + f": {target}")] if error else []
        return []

    parsed = urlparse(target)
    fragment = unquote(parsed.fragment)
    relative = unquote(parsed.path)
    target_path = source.parent / relative if relative else source
    target_path = target_path.resolve()
    try:
        target_path.relative_to(root.resolve())
    except ValueError:
        return [Finding(source, line_number, f"link escapes repository root: {target}")]

    findings: list[Finding] = []
    if not target_path.exists():
        return [Finding(source, line_number, f"local link target does not exist: {target}")]
    if relative and target_path.is_dir():
        return [Finding(source, line_number, f"local link target is a directory: {target}")]
    if fragment and target_path.suffix.lower() in {".md", ".markdown"}:
        target_anchors = source_anchors if target_path == source else headings(target_path.read_text(encoding="utf-8").splitlines())
        if fragment not in target_anchors:
            findings.append(Finding(source, line_number, f"local Markdown anchor does not exist: {target}"))
    return findings


def run(root: Path, check_external: bool = False, timeout: float = 5.0) -> list[Finding]:
    findings: list[Finding] = []
    for path in markdown_files(root):
        findings.extend(check_file(path, root, check_external, timeout))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="repository root")
    parser.add_argument("--check-external", action="store_true", help="check HTTP(S) links; may be slow or network-dependent")
    parser.add_argument("--timeout", type=float, default=5.0, help="external URL timeout in seconds")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if not root.is_dir():
        parser.error(f"repository root does not exist: {root}")

    findings = run(root, args.check_external, args.timeout)
    if findings:
        for finding in findings:
            print(finding, file=sys.stderr)
        print(f"Documentation validation failed: {len(findings)} finding(s).", file=sys.stderr)
        return 1

    mode = "including external URLs" if args.check_external else "local links only"
    print(f"Documentation validation passed ({len(markdown_files(root))} Markdown file(s), {mode}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
