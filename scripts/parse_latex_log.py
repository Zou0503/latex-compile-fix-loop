#!/usr/bin/env python3
"""parse_latex_log.py -- extract diagnostics and build evidence from a TeX .log.

Deterministic first-pass parser for the latex-compile-fix-loop skill.
It only EXTRACTS and CLASSIFIES; all fix decisions remain with the agent
following SKILL.md rules.

Usage:
    python parse_latex_log.py LOGFILE [--out OUT.json]

Exit codes:
    0  log parsed successfully (errors may still be present; see JSON summary)
    1  log file missing or unreadable, or output cannot be written
    2  bad command-line arguments

The script uses only the Python 3 standard library.
"""

import argparse
import json
import re
import sys
from pathlib import Path

ERROR_START = re.compile(r"^! (?P<msg>.*)$")
FILE_LINE_ERROR = re.compile(
    r"^(?P<file>(?:\.?\.?/|[A-Za-z]:[\\/])?[^\s:]+?\.(?:tex|sty|cls|clo|def|cfg|aux|bbl|toc|lof|lot|out|nav|snm|vrb|bib|bst))"
    r":(?P<line>\d+):\s*(?P<msg>.*)$"
)
LINE_MARK = re.compile(r"^l\.(?P<line>\d+)\s*(?P<src>.*)$")
WARNING = re.compile(
    r"(?P<kind>(?:LaTeX|Package|Class|pdfTeX|LuaTeX|XeTeX)[^:]*?)Warning: (?P<msg>.*)$"
)
BOX_WARNING = re.compile(
    r"^(?P<kind>Overfull|Underfull) \\(?P<box>hbox|vbox) \((?P<detail>[^)]*)\)"
    r"(?: in paragraph at lines (?P<first>\d+)--(?P<last>\d+))?"
)
RERUN = re.compile(r"Rerun|Label\(s\) may have changed", re.IGNORECASE)
UNRESOLVED_REFERENCE = re.compile(
    r"(?:Citation|Reference) .* undefined|There were undefined references", re.IGNORECASE
)
MULTIPLY_DEFINED = re.compile(r"multiply-defined labels", re.IGNORECASE)
FATAL = re.compile(r"Emergency stop|Fatal error", re.IGNORECASE)
NO_OUTPUT = re.compile(r"^No pages of output")
OUTPUT_WRITTEN = re.compile(
    r"^Output written on [\"']?(?P<file>.*?\.(?P<format>pdf|xdv))[\"']? \((?P<pages>\d+) pages?(?:,|\))",
    re.IGNORECASE,
)
BIBTEX_WARNING = re.compile(r"^Warning--(?P<msg>.*)$")
ENGINE_BANNER = re.compile(r"^This is (?P<engine>\w+), Version (?P<version>[^\s(]+)(?P<rest>.*)$")
DISTRO = re.compile(r"\((?P<name>[^()]*(?:TeX Live|MiKTeX|MacTeX)[^()]*)\)", re.IGNORECASE)
GENERATED_EXT = (".aux", ".bbl", ".toc", ".lof", ".lot", ".out", ".nav", ".snm", ".vrb", ".blg")
PACKAGE_EXT = (".sty", ".cls", ".clo", ".def", ".cfg", ".bst")

# File contexts in TeX logs are opened by (path and closed by ). Tracking is
# heuristic because log lines wrap and ordinary text may contain parentheses.
FILE_TOKEN = re.compile(
    r"\((?P<path>(?:\.?\.?/|\\|[A-Za-z]:[\\/])?[^\s()]*?\.(?:tex|sty|cls|clo|def|cfg|aux|bbl|toc|lof|lot|out|nav|snm|vrb|blg|bib|bst))"
    r"|(?P<close>\))(?=\s|$|\()"
)


def update_file_stack(line, stack):
    """Track file open/close tokens in their actual left-to-right order."""
    for match in FILE_TOKEN.finditer(line):
        if match.group("path"):
            stack.append(match.group("path"))
        elif stack:
            stack.pop()


def root_cause_hint(file_name, message):
    name = (file_name or "").lower()
    msg = message.lower()
    if name.endswith(GENERATED_EXT):
        return "generated_file"
    if "font" in msg and ("not found" in msg or "cannot be found" in msg):
        return "missing_font"
    if "not found" in msg:
        if ".cls" in msg:
            return "missing_template"
        if ".sty" in msg:
            return "missing_package"
    if name.endswith(PACKAGE_EXT):
        return "template_or_package"
    if not name:
        return "unknown"
    return "source"


def location_from_prefix(match, fallback_file):
    if match is None:
        return fallback_file, None
    return match.group("file"), int(match.group("line"))


def make_error(message, log_line, file_name, line_number, file_inferred=False):
    return {
        "message": message.strip(),
        "log_line": log_line,
        "file": file_name,
        "file_inferred": file_inferred,
        "line": line_number,
        "snippet": None,
        "type": "fatal" if FATAL.search(message) else "error",
        "root_cause_hint": root_cause_hint(file_name, message),
    }


def parse_log(text, default_file=None):
    lines = text.splitlines()
    errors = []
    warnings = []
    stack = []
    skip_lines = set()
    engine_banner = None
    fatal_seen = False
    no_output = False
    output = None

    for i, raw in enumerate(lines):
        if i in skip_lines:
            continue
        if engine_banner is None:
            banner = ENGINE_BANNER.match(raw)
            if banner:
                distro = DISTRO.search(banner.group("rest"))
                engine_banner = {
                    "engine": banner.group("engine"),
                    "version": banner.group("version"),
                    "distribution": distro.group("name") if distro else None,
                }

        update_file_stack(raw, stack)
        current_file = stack[-1] if stack else None

        file_line = FILE_LINE_ERROR.match(raw)
        classic = ERROR_START.match(raw)
        if file_line or classic:
            if file_line:
                file_name, line_number = location_from_prefix(file_line, current_file)
                message = file_line.group("msg")
                file_inferred = False
            else:
                file_name, line_number = current_file, None
                file_inferred = file_name is None and default_file is not None
                if file_inferred:
                    file_name = default_file
                message = classic.group("msg")
            entry = make_error(message, i + 1, file_name, line_number, file_inferred)

            # Look ahead for the l.XXX marker within the next 30 lines.
            for j in range(i + 1, min(i + 31, len(lines))):
                marker = LINE_MARK.match(lines[j])
                if marker:
                    if entry["line"] is None:
                        entry["line"] = int(marker.group("line"))
                    snippet = marker.group("src").strip()
                    if j + 1 < len(lines) and not lines[j + 1].startswith("!"):
                        snippet = (snippet + " " + lines[j + 1].strip()).strip()
                    entry["snippet"] = snippet or None
                    break
                if ERROR_START.match(lines[j]) or FILE_LINE_ERROR.match(lines[j]):
                    break
            if entry["type"] == "fatal":
                fatal_seen = True
            errors.append(entry)
            continue

        warning_match = WARNING.search(raw)
        if warning_match:
            message = warning_match.group("msg").strip()
            end_line = i + 1
            for j in range(i + 1, len(lines)):
                candidate = lines[j]
                if not candidate.strip():
                    break
                if (candidate.startswith("(") or ERROR_START.match(candidate)
                        or FILE_LINE_ERROR.match(candidate) or WARNING.search(candidate)
                        or BOX_WARNING.match(candidate) or LINE_MARK.match(candidate)
                        or NO_OUTPUT.match(candidate) or OUTPUT_WRITTEN.match(candidate)
                        or BIBTEX_WARNING.match(candidate)):
                    break
                message += candidate.strip()
                skip_lines.add(j)
                end_line = j + 1
            if RERUN.search(message):
                warning_type = "rerun"
            elif UNRESOLVED_REFERENCE.search(message):
                warning_type = "unresolved_reference"
            elif MULTIPLY_DEFINED.search(message):
                warning_type = "multiply_defined"
            else:
                warning_type = "warning"
            warnings.append(
                {
                    "kind": warning_match.group("kind").strip(),
                    "message": message,
                    "log_line": i + 1,
                    "log_end_line": end_line,
                    "file": current_file,
                    "line": None,
                    "type": warning_type,
                }
            )
            continue

        bibtex_warning = BIBTEX_WARNING.match(raw)
        if bibtex_warning:
            warnings.append(
                {
                    "kind": "BibTeX",
                    "message": bibtex_warning.group("msg").strip(),
                    "log_line": i + 1,
                    "file": None,
                    "line": None,
                    "type": "bibliography",
                }
            )
            continue

        box_match = BOX_WARNING.match(raw)
        if box_match:
            first = box_match.group("first")
            last = box_match.group("last")
            warnings.append(
                {
                    "kind": f"{box_match.group('kind')} \\{box_match.group('box')}",
                    "message": box_match.group("detail").strip(),
                    "log_line": i + 1,
                    "file": current_file,
                    "line": int(first) if first and first == last else None,
                    "line_range": f"{first}--{last}" if first else None,
                    "type": "layout",
                }
            )
            continue

        if FATAL.search(raw):
            fatal_seen = True
        if NO_OUTPUT.search(raw):
            no_output = True
        output_match = OUTPUT_WRITTEN.match(raw)
        if output_match:
            output_file = output_match.group("file")
            output_format = output_match.group("format").lower()
            output = {
                "file": output_file,
                "format": output_format,
                "pages": int(output_match.group("pages")),
                "pdf": output_file if output_format == "pdf" else None,
                "xdv": output_file if output_format == "xdv" else None,
            }

    rerun_required = any(item["type"] == "rerun" for item in warnings)
    unresolved_references = any(
        item["type"] in {"unresolved_reference", "multiply_defined"} for item in warnings
    )
    compile_candidate = (
        not errors
        and not fatal_seen
        and not no_output
        and not rerun_required
        and not unresolved_references
        and output is not None
        and output["pages"] > 0
    )
    return {
        "engine_banner": engine_banner,
        "output": output,
        "errors": errors,
        "warnings": warnings,
        "summary": {
            "n_errors": len(errors),
            "n_warnings": len(warnings),
            "fatal": fatal_seen or no_output,
            "no_pages_of_output": no_output,
            "rerun_required": rerun_required,
            "unresolved_references": unresolved_references,
            "compile_candidate": compile_candidate,
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Parse a TeX .log into structured JSON.")
    parser.add_argument("logfile", help="path to the .log or .blg file")
    parser.add_argument("--main-file", help="fallback .tex name when log file contexts are ambiguous")
    parser.add_argument("--out", help="write JSON here instead of stdout")
    args = parser.parse_args(argv)

    try:
        with open(args.logfile, "r", encoding="utf-8-sig", errors="replace") as handle:
            text = handle.read()
    except OSError as exc:
        print(f"error: cannot read log file: {exc}", file=sys.stderr)
        return 1

    default_file = args.main_file or (Path(args.logfile).stem + ".tex")
    result = parse_log(text, default_file=default_file)
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8") as handle:
                handle.write(payload + "\n")
        except OSError as exc:
            print(f"error: cannot write output: {exc}", file=sys.stderr)
            return 1
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
