# 📊 code2doc — Automated Codebase Documentation & Analysis Tool

**Turn any codebase into a beautiful, comprehensive report in seconds.**

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)]()
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen.svg)]()
[![MIT License](https://img.shields.io/badge/license-MIT-green.svg)]()

## ✨ Why code2doc?

Every developer faces the same pain: when you need to understand a new codebase, document your project, or prepare for a code review, you spend hours manually exploring directory structures, counting lines, and mapping out dependencies.

**code2doc solves this instantly.** One command gives you a complete, beautiful report of any codebase:

- Project overview with key metrics
- Language breakdown with visual bars
- Complete file inventory
- Extracted symbols (classes, functions, structs)
- Import/dependency analysis
- Multiple output formats (Markdown, JSON, Console)

## 🚀 Quick Demo

```bash
# Install
pip install code2doc

# Quick summary
code2doc /path/to/project

# Generate beautiful markdown report
code2doc . --format markdown --output REPORT.md

# JSON for CI integration
code2doc src/ --json --compact > analysis.json
```

## 📋 Sample Output

```
📊 my-project — Code Analysis Summary
══════════════════════════════════════════════════
  📁  784 files
  📝  251,209 lines (173,838 code / 48,232 comments)
  📦  8.9 MB
  🏛️   1604 classes · 🔧 9856 functions

  🌐  Languages:
    · Python: 153,519 lines (575 files)
    · JavaScript: 92 lines (1 files)
    · Markdown: 75 lines (3 files)
```

## 🎯 Perfect For

| Use Case | Description |
|----------|-------------|
| **Onboarding** | New team members get a complete codebase map in seconds |
| **Documentation** | Auto-generate project docs from actual code structure |
| **Code Review Prep** | Understand scope before diving into changes |
| **Due Diligence** | Quick assessment of any unfamiliar codebase |
| **Portfolio** | Generate beautiful stats for your GitHub projects |
| **CI/CD Pipeline** | Track codebase metrics over time automatically |
| **Open Source** | Provide instant project overview for contributors |

## 📦 What's Included

| Feature | Free Version | Pro Version |
|---------|:-----------:|:-----------:|
| Basic code statistics | ✅ | ✅ |
| Language detection | ✅ | ✅ |
| File inventory | ✅ | ✅ |
| Markdown reports | ✅ | ✅ |
| JSON output | ✅ | ✅ |
| **Symbol extraction (classes, functions)** | ❌ | ✅ |
| **Import/dependency analysis** | ❌ | ✅ |
| **HTML report with charts** | ❌ | ✅ |
| **Git integration (contributor stats)** | ❌ | ✅ |
| **CI/CD integration template** | ❌ | ✅ |
| **Priority support** | ❌ | ✅ |

## 🛠️ Installation

```bash
# Via pip
pip install code2doc

# Or run directly with Python
python -m code2doc .
```

## 📖 Usage

```bash
# Get a quick summary
code2doc .

# Generate a full markdown report
code2doc /path/to/project --format markdown --output PROJECT_REPORT.md

# Compact JSON output
code2doc . --json --compact
```

## 📄 License

MIT License — free for personal and commercial use.
Pro version license required for team/enterprise use.

---

**[⬇️ Download Now](https://gumroad.com/l/code2doc)** — Start documenting your codebase in seconds!
