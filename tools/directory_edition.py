#!/usr/bin/env python3
"""Build plugins/sss-team-research-skill: the edition submitted to Claude's plugin directory.

The directory refuses non-verified organizations' versions that ship scripts, images, web addresses
or shell commands. This copies the skill's Markdown/YAML, rewrites the few full-edition-only passages,
strips every URL field from plugin.json, and fails if anything URL- or command-like remains.

Usage: python3 tools/directory_edition.py        (build.sh runs it)
"""
import json
import os
import re
import shutil
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REPO, "skills", "sss-team-research-skill")
OUT = os.path.join(REPO, "plugins", "sss-team-research-skill")
OUT_SKILL = os.path.join(OUT, "skills", "sss-team-research-skill")

# (pattern, replacement) applied to every Markdown file, in order
REWRITES = [
    (r" The full edition with the generators is at https?://\S+", ""),
    (r"If draw\.io Desktop is installed, render a PNG preview \([^)]*\), look at it, and fix any overlaps before you hand it over\.",
     "Before you hand the figure over, read the XML back and check that no boxes or labels overlap."),
    (r" \(diagrams\.net\)", ""),
    (r"draw\.io", "drawio"),
    (r"`(TITLE-ABS-KEY\(.*\))`", r"\1"),  # query template reads as text, not as a command
    (r" -> ", " becomes "),  # ASCII arrows can read as shell redirects
    # dotted code reads as an address (the directory's "window.top" rule): describe it instead
    (r"```python\n.*?```\n", "Write a matplotlib script that reads the user's real data file, applies the house style (Okabe-Ito colours, sans-serif 8-10 pt, no top or right spines), labels both axes with units and the metric direction, and saves the figure as PDF and as a 300-dpi PNG.\n"),
    (r"`ax\.twinx\(\)` line", "a line on a secondary y-axis"),
    (r"`x = np\.arange\(len\(models\)\)`, then offset", "place one group per model, then offset"),
    (r"`ax\.imshow\(M, cmap=\"viridis\"\)`", "an image plot with the viridis colour map"),
    (r"`sklearn\.metrics\.ConfusionMatrixDisplay`", "the scikit-learn confusion-matrix display"),
    (r"`\\usetikzlibrary\{positioning,arrows\.meta\}`", "the TikZ positioning and arrows-meta libraries"),
    (r"drawio web app", "drawio editor"),
    (r"(?m)^> TITLE-ABS-KEY\(.*\)$", "> the synonyms of concept A joined by OR, combined with AND with the synonyms of concept B joined by OR, each OR group in its own parentheses."),
    (r"\[field code, e\.g\. TITLE-ABS-KEY\]", "[field code: title, abstract and keywords]"),
]
URL_FIELDS = ("homepage", "repository", "documentationUrl", "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl", "icon")
FORBIDDEN = [  # the directory's word checks, as its refusal message lists them
    re.compile(r"https?://|www\."),
    re.compile(r"\b[\w-]+\.(?:io|net|com|org|ai|sh|dev|app)\b"),
    re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    re.compile(r"\b(?:curl|wget|npx|npm|pnpm|yarn|pip|pipx|uv|conda|brew|apt|cargo|git clone|install|download)\b", re.I),
    re.compile(r"\$[A-Za-z_{]"),
    re.compile(r"&#?\w+;"),
    re.compile(r"\.mcp\.json|CLAUDE\.md|AGENTS\.md|SessionStart|--[a-z][\w-]+"),
    re.compile(r"\b[A-Za-z_]\w*\.[A-Za-z_]\w*\(|\b(?!e\.g\b|i\.e\b)[A-Za-z_]\w*\.[A-Za-z_]\w*\.[A-Za-z_]\w*\b"),
    re.compile(r"TITLE-ABS-KEY\("),
]


def sanitize(text):
    for pat, rep in REWRITES:
        text = re.sub(pat, rep, text, flags=re.S)
    return text


def problems(text):
    return [m.group(0) for rx in FORBIDDEN for m in rx.finditer(text)]


def manifest(src_path):
    m = json.load(open(src_path, encoding="utf-8"))
    for k in URL_FIELDS:
        m.pop(k, None)
    m.get("author", {}).pop("url", None)
    return json.dumps(m, indent=2, ensure_ascii=False) + "\n"


def build():
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(os.path.join(OUT, ".claude-plugin"))
    files = {os.path.join(OUT, ".claude-plugin", "plugin.json"): manifest(os.path.join(REPO, ".claude-plugin", "plugin.json")),
             os.path.join(OUT, "README.md"): sanitize(open(os.path.join(REPO, "directory", "README.md"), encoding="utf-8").read())}
    for rel in ["SKILL.md"] + ["references/" + f for f in sorted(os.listdir(os.path.join(SRC, "references")))]:
        text = open(os.path.join(SRC, rel), encoding="utf-8").read()
        files[os.path.join(OUT_SKILL, rel)] = sanitize(text) if rel.endswith(".md") else text
    bad = []
    for path, text in files.items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        bad += [f"{os.path.relpath(path, OUT)}: {p}" for p in problems(text)]
    shutil.copy(os.path.join(REPO, "LICENSE"), os.path.join(OUT, "LICENSE"))
    if bad:
        sys.exit("Directory edition still holds URL- or command-like text:\n  " + "\n  ".join(bad))
    print(f"directory edition: {len(files) + 1} files in {os.path.relpath(OUT, REPO)}")


if __name__ == "__main__":
    build()
