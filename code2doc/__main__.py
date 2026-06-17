#!/usr/bin/env python3
"""code2doc — Automated Codebase Documentation & Analysis Tool.

Generates comprehensive project documentation, code statistics,
and analysis reports from any codebase directory.
"""

import os
import re
import sys
import json
import argparse
import textwrap
from pathlib import Path
from collections import defaultdict, Counter
from datetime import datetime, timezone
import fnmatch


__version__ = "1.0.0"


LANGUAGE_MAP = {
    ".py": "Python",
    ".js": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript React",
    ".jsx": "JavaScript React",
    ".java": "Java",
    ".go": "Go",
    ".rs": "Rust",
    ".c": "C",
    ".h": "C/C++ Header",
    ".cpp": "C++",
    ".hpp": "C++ Header",
    ".cs": "C#",
    ".rb": "Ruby",
    ".php": "PHP",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".scala": "Scala",
    ".r": "R",
    ".sh": "Shell",
    ".bash": "Shell",
    ".zsh": "Shell",
    ".pl": "Perl",
    ".pm": "Perl",
    ".sql": "SQL",
    ".html": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".vue": "Vue",
    ".svelte": "Svelte",
    ".yml": "YAML",
    ".yaml": "YAML",
    ".json": "JSON",
    ".xml": "XML",
    ".toml": "TOML",
    ".ini": "INI",
    ".md": "Markdown",
    ".rst": "reStructuredText",
    ".tex": "LaTeX",
    ".dockerfile": "Dockerfile",
    ".tf": "Terraform",
    ".proto": "Protobuf",
    ".graphql": "GraphQL",
}

IGNORE_PATTERNS = [
    ".git/", "__pycache__/", "node_modules/", "venv/", ".venv/",
    ".env/", "env/", "dist/", "build/", ".next/", ".nuxt/",
    "target/", "bin/", "obj/", "vendor/", ".cache/",
    "*.pyc", "*.pyo", "*.so", "*.o", "*.obj", "*.class",
    "*.jar", "*.war", "*.zip", "*.tar", "*.gz", "*.7z",
    "*.png", "*.jpg", "*.jpeg", "*.gif", "*.ico", "*.svg",
    "*.woff", "*.woff2", "*.ttf", "*.eot",
    "*.mp3", "*.mp4", "*.avi", "*.mov",
    "*.pdf", "*.doc", "*.docx", "*.xls", "*.xlsx",
    ".DS_Store", "Thumbs.db",
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
]

BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".svg", ".bmp", ".webp",
    ".woff", ".woff2", ".ttf", ".eot", ".otf",
    ".mp3", ".mp4", ".avi", ".mov", ".wmv", ".flv", ".webm",
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".zip", ".tar", ".gz", ".7z", ".rar",
    ".so", ".o", ".obj", ".class", ".pyc",
    ".db", ".sqlite", ".sqlite3",
}


def should_ignore(path: Path, root: Path) -> bool:
    rel = str(path.relative_to(root))
    for pattern in IGNORE_PATTERNS:
        if pattern.endswith("/"):
            if pattern[:-1] in rel.split(os.sep):
                return True
        elif fnmatch.fnmatch(rel, pattern):
            return True
        if fnmatch.fnmatch(path.name, pattern):
            return True
    return False


def is_binary(path: Path) -> bool:
    ext = path.suffix.lower()
    if ext in BINARY_EXTENSIONS:
        return True
    try:
        with open(path, "rb") as f:
            chunk = f.read(1024)
        return b"\0" in chunk
    except Exception:
        return True


def detect_language(path: Path) -> str:
    name_lower = path.name.lower()
    ext = path.suffix.lower()
    special = {
        "dockerfile": "Dockerfile",
        "makefile": "Makefile",
        "gemfile": "Ruby",
        "rakefile": "Ruby",
        "cmakelists.txt": "CMake",
    }
    if name_lower in special:
        return special[name_lower]
    return LANGUAGE_MAP.get(ext, "Other")


def count_lines(content: str) -> tuple:
    lines = content.splitlines()
    total = len(lines)
    blank = sum(1 for l in lines if not l.strip())
    code = 0
    comments = 0
    in_multiline = False

    for line in lines:
        stripped = line.strip()
        if in_multiline:
            comments += 1
            if "*/" in stripped or '"""' in stripped or "'''" in stripped:
                in_multiline = False
            continue
        if not stripped:
            continue
        if stripped.startswith("#") or stripped.startswith("//"):
            comments += 1
        elif stripped.startswith("/*") or stripped.startswith('"""') or stripped.startswith("'''"):
            comments += 1
            if stripped.count('"""') >= 2 and stripped != '"""':
                pass
            elif stripped.count("'''") >= 2 and stripped != "'''":
                pass
            else:
                in_multiline = True
        elif stripped.startswith("--") and not stripped.startswith("---"):
            comments += 1
        elif stripped.startswith("<!--"):
            comments += 1
        else:
            code += 1

    return total, code, comments, blank


def extract_symbols(content: str, lang: str) -> dict:
    result = {"classes": [], "functions": [], "imports": []}
    lines = content.splitlines()

    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue

        # Imports
        import_patterns = {
            "Python": r"^(import|from)\s",
            "JavaScript|TypeScript|JavaScript React|TypeScript React": r"^(import|require)\s",
            "Go": r"^(import|package)\s",
            "Rust": r"^(use|pub\s+use|mod)\s",
            "Java|Kotlin|Scala": r"^(import|package)\s",
            "C|C++|C/C++ Header": r"^#(include|import|define)",
        }
        for langs, pat in import_patterns.items():
            if lang in langs.split("|") and re.match(pat, stripped):
                result["imports"].append(stripped)
                break

        # Classes/structs
        class_match = re.match(
            r"^(class|struct|interface|trait|enum)\s+(\w+)", stripped
        )
        if class_match:
            result["classes"].append({
                "type": class_match.group(1),
                "name": class_match.group(2),
                "line": i + 1,
            })

        # Functions
        fn = None
        if lang == "Python":
            fn = re.match(r"^def\s+(\w+)\s*\(", stripped)
        elif lang in ("JavaScript", "TypeScript", "JavaScript React", "TypeScript React"):
            fn = re.match(r"^(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(", stripped)
            if not fn:
                fn = re.match(r"^(\w+)\s*=\s*(?:async\s*)?\(.*\)\s*=>", stripped)
                if fn and fn.group(1) in ("const", "let", "var"):
                    fn = re.match(r"^(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?(?:function\s*)?\(", stripped)
        elif lang == "Go":
            fn = re.match(r"^func\s+(?:\([^)]*\)\s+)?(\w+)\s*\(", stripped)
        elif lang == "Rust":
            fn = re.match(r"^(?:pub\s+)?fn\s+(\w+)\s*\(", stripped)
        elif lang in ("Java", "C", "C++", "C#", "Kotlin"):
            fn = re.match(
                r"^(?:public|private|protected|static|internal|abstract|final|pub)?\s*(?:.*\s+)?(\w+)\s*\(",
                stripped,
            )

        if fn and not any(kw in fn.group(0) for kw in ["if ", "for ", "while ", "switch "]):
            result["functions"].append({
                "name": fn.group(1),
                "line": i + 1,
            })

    return result


def analyze_file(filepath: Path, root: Path) -> dict | None:
    try:
        rel_path = str(filepath.relative_to(root))
        stats = filepath.stat()
        lang = detect_language(filepath)

        result = {
            "path": rel_path,
            "filename": filepath.name,
            "extension": filepath.suffix,
            "language": lang,
            "size_bytes": stats.st_size,
            "size_human": format_size(stats.st_size),
            "modified": datetime.fromtimestamp(stats.st_mtime, tz=timezone.utc).isoformat(),
        }

        if is_binary(filepath):
            result["binary"] = True
            result["lines"] = 0
            result["code"] = 0
            result["comments"] = 0
            result["blank"] = 0
            result["classes"] = []
            result["functions"] = []
            result["imports"] = []
            return result

        result["binary"] = False
        try:
            with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
        except Exception:
            result["binary"] = True
            result["lines"] = result["code"] = result["comments"] = result["blank"] = 0
            result["classes"] = result["functions"] = result["imports"] = []
            return result

        total, code, comments, blank = count_lines(content)
        result["lines"] = total
        result["code"] = code
        result["comments"] = comments
        result["blank"] = blank

        extracted = extract_symbols(content, lang)
        result["classes"] = extracted["classes"]
        result["functions"] = extracted["functions"]
        result["imports"] = extracted["imports"]

        return result

    except (PermissionError, OSError):
        return None


def scan_directory(directory: str | Path) -> dict:
    root = Path(directory).resolve()
    if not root.is_dir():
        print(f"Error: {directory} is not a valid directory", file=sys.stderr)
        sys.exit(1)

    files = []
    total_size = 0
    language_stats = defaultdict(lambda: {"files": 0, "lines": 0, "code": 0, "comments": 0})
    all_classes = []
    all_functions = []
    all_imports = set()
    extension_counts = Counter()
    file_count = 0

    for item in root.rglob("*"):
        if item.is_file() and not should_ignore(item, root):
            result = analyze_file(item, root)
            if result is None:
                continue
            files.append(result)
            file_count += 1
            total_size += result["size_bytes"]

            lang = result["language"]
            language_stats[lang]["files"] += 1
            language_stats[lang]["lines"] += result["lines"]
            language_stats[lang]["code"] += result["code"]
            language_stats[lang]["comments"] += result["comments"]
            extension_counts[result["extension"]] += 1

            all_classes.extend({"file": result["path"], **c} for c in result["classes"])
            all_functions.extend({"file": result["path"], **f} for f in result["functions"])
            for imp in result["imports"]:
                all_imports.add(imp)

    files.sort(key=lambda f: f["path"])
    sorted_langs = sorted(language_stats.items(), key=lambda x: x[1]["code"], reverse=True)
    total_code_all = max(sum(s["code"] for _, s in sorted_langs), 1)

    return {
        "project_name": root.name,
        "root_path": str(root),
        "analysis_date": datetime.now(timezone.utc).isoformat(),
        "version": __version__,
        "summary": {
            "total_files": file_count,
            "total_lines": sum(f["lines"] for f in files),
            "total_code": sum(f["code"] for f in files),
            "total_comments": sum(f["comments"] for f in files),
            "total_blank": sum(f["blank"] for f in files),
            "total_size_bytes": total_size,
            "total_size_human": format_size(total_size),
            "total_classes": len(all_classes),
            "total_functions": len(all_functions),
        },
        "languages": [
            {
                "name": lang,
                "files": s["files"],
                "lines": s["lines"],
                "code": s["code"],
                "comments": s["comments"],
                "percentage": round(s["code"] / total_code_all * 100, 1),
            }
            for lang, s in sorted_langs
        ],
        "top_extensions": [
            {"ext": ext, "count": count}
            for ext, count in extension_counts.most_common(10)
        ],
        "files": files,
        "classes": sorted(all_classes, key=lambda x: x["file"]),
        "functions": sorted(all_functions, key=lambda x: x["file"]),
        "imports": sorted(all_imports),
    }


def format_size(size_bytes: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def render_markdown(data: dict, options: dict = None) -> str:
    options = options or {}
    show_files = options.get("show_files", True)
    show_details = options.get("show_details", True)
    summary = data["summary"]

    lines = [
        f"# 📊 {data['project_name']} — Code Analysis Report",
        "",
        f"> Generated: {data['analysis_date'][:19].replace('T', ' ')} UTC",
        f"> Tool: code2doc v{data['version']}",
        "",
        "## 📈 Project Overview",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        f"| Total Files | {summary['total_files']} |",
        f"| Code Lines | {summary['total_code']:,} |",
        f"| Comment Lines | {summary['total_comments']:,} |",
        f"| Blank Lines | {summary['total_blank']:,} |",
        f"| Total Lines | {summary['total_lines']:,} |",
        f"| Total Size | {summary['total_size_human']} |",
        f"| Classes/Structs | {summary['total_classes']} |",
        f"| Functions/Methods | {summary['total_functions']} |",
        "",
    ]

    if data["languages"]:
        lines.append("## 🗺️ Language Distribution")
        lines.append("")
        lines.append("| Language | Files | Code Lines | Share | Comments |")
        lines.append("|----------|-------|------------|-------|----------|")
        for lang in data["languages"]:
            bar = "█" * max(1, int(lang["percentage"] / 5))
            lines.append(
                f"| {lang['name']} | {lang['files']} | {lang['code']:,} "
                f"| {lang['percentage']}% {bar} | {lang['comments']:,} |"
            )
        lines.append("")

    if show_files and data["files"]:
        lines.append("## 📁 File Inventory")
        lines.append("")
        lines.append("| File | Language | Lines | Code | Size |")
        lines.append("|------|----------|-------|------|------|")
        for f in data["files"]:
            if f["binary"]:
                lines.append(f"| {f['path']} | {f['language']} | - | - | {f['size_human']} |")
            else:
                lines.append(
                    f"| {f['path']} | {f['language']} | {f['lines']} | {f['code']} | {f['size_human']} |"
                )
        lines.append("")

    if data["top_extensions"]:
        lines.append("## 📎 Common File Types")
        lines.append("")
        lines.append("| Extension | Count |")
        lines.append("|-----------|-------|")
        for ext in data["top_extensions"]:
            lines.append(f"| `{ext['ext']}` | {ext['count']} |")
        lines.append("")

    if show_details and data["classes"]:
        lines.append("## 🏛️ Classes & Structs")
        lines.append("")
        for cls in data["classes"][:50]:
            lines.append(f"- `{cls['name']}` ({cls['type']}) — {cls['file']}:{cls['line']}")
        if len(data["classes"]) > 50:
            lines.append(f"- *...and {len(data['classes']) - 50} more*")
        lines.append("")

    if show_details and data["functions"]:
        lines.append("## 🔧 Functions & Methods")
        lines.append("")
        for fn in data["functions"][:80]:
            lines.append(f"- `{fn['name']}` — {fn['file']}:{fn['line']}")
        if len(data["functions"]) > 80:
            lines.append(f"- *...and {len(data['functions']) - 80} more*")
        lines.append("")

    lines.append("---")
    lines.append(f"*Generated by code2doc v{data['version']} — {data['analysis_date'][:10]}*")
    lines.append("")

    return "\n".join(lines)


def render_json(data: dict) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False)


def render_summary(data: dict) -> str:
    s = data["summary"]
    lines = [
        f"📊 {data['project_name']} — Code Analysis Summary",
        f"{'═' * 50}",
        f"  📁  {s['total_files']} files",
        f"  📝  {s['total_lines']:,} lines ({s['total_code']:,} code / {s['total_comments']:,} comments)",
        f"  📦  {s['total_size_human']}",
        f"  🏛️   {s['total_classes']} classes · 🔧 {s['total_functions']} functions",
        "",
        "  🌐  Languages:",
    ]
    for lang in data["languages"][:5]:
        lines.append(f"    · {lang['name']}: {lang['code']:,} lines ({lang['files']} files)")
    if len(data["languages"]) > 5:
        lines.append(f"    · ...and {len(data['languages']) - 5} more")
    lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="code2doc — Automated Codebase Documentation & Analysis Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            Examples:
              code2doc /path/to/project
              code2doc . --format markdown --output docs/
              code2doc . --json --compact
        """),
    )
    parser.add_argument("directory", nargs="?", default=".",
                        help="Project directory to analyze")
    parser.add_argument("-f", "--format", choices=["markdown", "json", "summary"],
                        default="summary", help="Output format (default: summary)")
    parser.add_argument("-o", "--output", help="Output file path")
    parser.add_argument("--json", action="store_true", help="Shortcut for --format json")
    parser.add_argument("--compact", action="store_true", help="Compact output")
    parser.add_argument("--version", action="version", version=f"code2doc v{__version__}")

    args = parser.parse_args()
    if args.json:
        args.format = "json"

    print(f"🔍 Scanning: {args.directory} ...", file=sys.stderr)
    data = scan_directory(args.directory)
    print(f"✅ Done! Found {data['summary']['total_files']} files\n", file=sys.stderr)

    if args.format == "markdown":
        output = render_markdown(data, {"show_files": not args.compact, "show_details": not args.compact})
    elif args.format == "json":
        output = render_json(data)
    else:
        output = render_summary(data)

    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"💾 Report saved to: {args.output}", file=sys.stderr)
    else:
        print(output)


if __name__ == "__main__":
    main()
