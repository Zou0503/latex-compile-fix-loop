#!/usr/bin/env python3
"""audit_latex_project.py -- deterministic static checks for a LaTeX project.

This script does not prove compilability. It provides reviewable partial evidence
when a TeX engine is unavailable and complements parse_latex_log.py after builds.

Usage:
    python audit_latex_project.py MAIN.tex [--out audit.json]

Exit codes: 0 = audit completed (issues may exist); 1 = I/O failure;
2 = invalid arguments. Only the Python 3 standard library is required.
"""

import argparse
import json
import re
import sys
from pathlib import Path

INPUT_COMMAND = re.compile(r"\\(?:input|include)\{([^}]+)\}")
BIB_COMMAND = re.compile(r"\\bibliography\{([^}]+)\}")
GRAPHICS_COMMAND = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}")
CITE_COMMAND = re.compile(
    r"\\(?:cite|citep|citet|citealp|citeauthor|citeyear|parencite|textcite|autocite)"
    r"\*?(?:\[[^\]]*\])*\{([^}]+)\}"
)
REF_COMMAND = re.compile(r"\\(?:ref|eqref|pageref|autoref)\{([^}]+)\}")
LABEL_COMMAND = re.compile(r"\\label\{([^}]+)\}")
BIBITEM_COMMAND = re.compile(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}")
BIB_ENTRY = re.compile(r"@\w+\s*\{\s*([^,\s]+)\s*,")
FIELD_CODE = re.compile(r"\b(?:ADDIN\s+EN\.|REF\s+_Ref|STYLEREF\b|SEQ\s+|MERGEFORMAT\b)")
PERCENT_VALUE = re.compile(r"(?:\d(?:\.\d+)?|wt)\s*(?<!\\)%")
RAW_AMPERSAND = re.compile(r"(?<!\\)&")
RAW_SUBSCRIPT = re.compile(r"(?<![\\{])\b[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9]")
ALIGN_BEGIN = re.compile(r"\\begin\{(?:tabular|tabularx|longtable|array|align|aligned|split|matrix|cases)")
ALIGN_END = re.compile(r"\\end\{(?:tabular|tabularx|longtable|array|align|aligned|split|matrix|cases)")
TABULAR_SIMPLE_BEGIN = re.compile(r"\\begin\{tabular\}\{(?P<spec>[lcr|]+)\}")
TABULAR_SIMPLE_END = re.compile(r"\\end\{tabular\}")
MATH_BEGIN = re.compile(r"\\begin\{(?:equation|align|gather|multline|flalign|eqnarray)")
MATH_END = re.compile(r"\\end\{(?:equation|align|gather|multline|flalign|eqnarray)")
SUPPORTED_IMAGES = (".pdf", ".png", ".jpg", ".jpeg", ".eps")


def without_comments(line):
    """Remove an unescaped TeX comment while retaining escaped percent signs."""
    for index, char in enumerate(line):
        if char != "%":
            continue
        backslashes = 0
        cursor = index - 1
        while cursor >= 0 and line[cursor] == "\\":
            backslashes += 1
            cursor -= 1
        if backslashes % 2 == 0:
            return line[:index]
    return line


def location(path, root, line):
    try:
        name = path.resolve().relative_to(root.resolve()).as_posix()
    except (OSError, ValueError):
        name = path.as_posix()
    return f"{name}:{line}"


def resolve_source(base, value):
    candidate = (base / value).resolve()
    if candidate.suffix == "":
        candidate = candidate.with_suffix(".tex")
    return candidate


def read_sources(main, root, issues):
    documents = []
    visited = set()
    queue = [main.resolve()]
    while queue:
        path = queue.pop(0)
        if path in visited:
            continue
        visited.add(path)
        try:
            text = path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            issues.append({
                "type": "missing_input",
                "severity": "error",
                "location": path.as_posix(),
                "message": str(exc),
            })
            continue
        documents.append({"path": path, "lines": text.splitlines()})
        for line_number, raw in enumerate(text.splitlines(), 1):
            code = without_comments(raw)
            for match in INPUT_COMMAND.finditer(code):
                child = resolve_source(path.parent, match.group(1).strip())
                if not child.exists():
                    issues.append({
                        "type": "missing_input",
                        "severity": "error",
                        "location": location(path, root, line_number),
                        "message": f"Input file not found: {match.group(1).strip()}",
                    })
                else:
                    queue.append(child)
    return documents


def add_issue(issues, kind, severity, path, root, line_number, message, evidence=None):
    item = {
        "type": kind,
        "severity": severity,
        "location": location(path, root, line_number),
        "message": message,
    }
    if evidence:
        item["evidence"] = evidence.strip()
    issues.append(item)


def audit(main):
    main = main.resolve()
    root = main.parent
    issues = []
    documents = read_sources(main, root, issues)
    labels = {}
    references = []
    citations = []
    bibliography_keys = set()
    bib_files = []
    resources = []

    for document in documents:
        path = document["path"]
        in_math = False
        in_alignment = False
        tabular_expected = None
        tabular_start = None
        tabular_mismatch_reported = False
        for line_number, raw in enumerate(document["lines"], 1):
            code = without_comments(raw)
            table_begin = TABULAR_SIMPLE_BEGIN.search(code)
            if table_begin:
                tabular_expected = len(re.findall(r"[lcr]", table_begin.group("spec")))
                tabular_start = line_number
                tabular_mismatch_reported = False
            elif tabular_expected is not None and TABULAR_SIMPLE_END.search(code):
                tabular_expected = None
                tabular_start = None
            elif (tabular_expected is not None and not tabular_mismatch_reported
                  and re.search(r"\\\\\s*$", code.strip()) and "\\multicolumn" not in code):
                actual_columns = len(re.split(r"(?<!\\)&", code.strip()))
                if actual_columns != tabular_expected:
                    add_issue(issues, "table_column_mismatch", "needs_review", path, root, line_number,
                              f"Tabular at line {tabular_start} declares {tabular_expected} columns but this row has {actual_columns}.")
                    tabular_mismatch_reported = True
            if MATH_BEGIN.search(code):
                in_math = True
            if ALIGN_BEGIN.search(code):
                in_alignment = True

            field = FIELD_CODE.search(code)
            if field:
                add_issue(issues, "office_field_code", "error", path, root, line_number,
                          "Word/EndNote field code must be replaced by visible text or a LaTeX command.", field.group(0))
            percent = PERCENT_VALUE.search(raw)
            if percent:
                add_issue(issues, "unescaped_percent", "error", path, root, line_number,
                          "A numeric percent sign begins a comment and truncates source content.", percent.group(0))
            if RAW_AMPERSAND.search(code) and not in_alignment and "\\usepackage" not in code:
                add_issue(issues, "unescaped_ampersand", "error", path, root, line_number,
                          "An ampersand outside an alignment environment must be escaped as \\&.")
            if not in_math:
                prose = re.sub(r"\$[^$]*\$", "", code)
                subscript = RAW_SUBSCRIPT.search(prose)
                if subscript:
                    add_issue(issues, "subscript_outside_math", "error", path, root, line_number,
                              "An underscore expression appears outside math mode.", subscript.group(0))

            for match in LABEL_COMMAND.finditer(code):
                key = match.group(1).strip()
                if key in labels:
                    add_issue(issues, "duplicate_label", "error", path, root, line_number,
                              f"Duplicate label: {key}; first defined at {labels[key]}")
                else:
                    labels[key] = location(path, root, line_number)
            for match in REF_COMMAND.finditer(code):
                references.append({"key": match.group(1).strip(), "location": location(path, root, line_number)})
            for match in CITE_COMMAND.finditer(code):
                for key in match.group(1).split(","):
                    citations.append({"key": key.strip(), "location": location(path, root, line_number)})
            for match in BIBITEM_COMMAND.finditer(code):
                bibliography_keys.add(match.group(1).strip())
            for match in BIB_COMMAND.finditer(code):
                for value in match.group(1).split(","):
                    bib_path = (path.parent / value.strip()).resolve()
                    if bib_path.suffix == "":
                        bib_path = bib_path.with_suffix(".bib")
                    bib_files.append(bib_path)
            for match in GRAPHICS_COMMAND.finditer(code):
                value = match.group(1).strip()
                resource = (path.parent / value).resolve()
                resources.append({"value": value, "location": location(path, root, line_number)})
                if not resource.exists():
                    add_issue(issues, "missing_resource", "error", path, root, line_number,
                              f"Graphics resource not found: {value}")
                elif resource.suffix.lower() not in SUPPORTED_IMAGES:
                    add_issue(issues, "unsupported_image_format", "needs_review", path, root, line_number,
                              f"Verify engine support for {resource.suffix}; convert TIFF to PNG/PDF and record the conversion.")

            if MATH_END.search(code):
                in_math = False
            if ALIGN_END.search(code):
                in_alignment = False

    for bib_path in dict.fromkeys(bib_files):
        try:
            bib_text = bib_path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            issues.append({"type": "missing_bibliography", "severity": "error",
                           "location": bib_path.as_posix(), "message": str(exc)})
            continue
        bibliography_keys.update(match.group(1) for match in BIB_ENTRY.finditer(bib_text))

    for item in references:
        if item["key"] not in labels:
            issues.append({"type": "undefined_reference", "severity": "error",
                           "location": item["location"], "message": f"No matching label: {item['key']}"})
    if bib_files or bibliography_keys:
        for item in citations:
            if item["key"] not in bibliography_keys:
                issues.append({"type": "undefined_citation", "severity": "error",
                               "location": item["location"], "message": f"No matching BibTeX/bibitem key: {item['key']}"})

    return {
        "main_file": main.as_posix(),
        "source_files": [doc["path"].as_posix() for doc in documents],
        "bib_files": [path.as_posix() for path in dict.fromkeys(bib_files)],
        "labels": labels,
        "references": references,
        "citations": citations,
        "resources": resources,
        "issues": issues,
        "summary": {
            "n_source_files": len(documents),
            "n_labels": len(labels),
            "n_references": len(references),
            "n_citations": len(citations),
            "n_bibliography_entries": len(bibliography_keys),
            "n_issues": len(issues),
            "static_audit_only": True,
        },
    }


def main_entry(argv=None):
    parser = argparse.ArgumentParser(description="Statically audit a LaTeX project.")
    parser.add_argument("main", type=Path, help="path to the main .tex file")
    parser.add_argument("--out", type=Path, help="write JSON here instead of stdout")
    args = parser.parse_args(argv)
    if not args.main.is_file():
        print(f"error: main file not found: {args.main}", file=sys.stderr)
        return 1
    result = audit(args.main)
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        try:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(payload + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"error: cannot write output: {exc}", file=sys.stderr)
            return 1
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main_entry())
