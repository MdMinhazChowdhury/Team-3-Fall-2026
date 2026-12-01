"""Build docs/test_cases.md (and a JSON copy) from test docstrings + a pytest JUnit XML file.

    python -m pytest --junitxml=results.xml
    python tools/test_inventory.py results.xml
"""
import ast, json, re, sys, xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITES = [  # (folder or file stem, suite name)
    ("unit", "Unit"), ("integration", "Integration"), ("service", "Service (API)"),
    ("database", "Database"), ("test_performance", "Performance (NFR3)"),
    ("test_reliability", "Reliability (NFR5)"), ("test_security", "Security"),
    ("test_fairness_portability", "Fairness / Portability / Maintainability (NFR6, 7, 10)"),
    ("gui", "GUI"),
]


def suite_of(path):
    for key, name in SUITES:
        if path.parent.name == key or path.stem == key:
            return name


def collect(xml_path):
    status, runs = {}, {}
    for tc in ET.parse(xml_path).getroot().iter("testcase"):
        n = tc.get("name").split("[")[0]
        ok = tc.find("failure") is None and tc.find("error") is None and tc.find("skipped") is None
        status[n] = status.get(n, True) and ok
        runs[n] = runs.get(n, 0) + 1
    suites = {name: [] for _, name in SUITES}
    for f in sorted((ROOT / "tests").rglob("test_*.py")):
        for node in ast.parse(f.read_text()).body:
            if not (isinstance(node, ast.FunctionDef) and node.name.startswith("test_")):
                continue
            doc = " ".join(ast.get_docstring(node).split())
            tid, req, desc = re.match(r"(\S+?)(?:\s*\(([^)]*)\))?:\s*(.*)", doc).groups()
            desc = desc[0].upper() + desc[1:] if not re.match(r"[a-z]\w*\(", desc) else desc
            if req:
                desc += f" [{req}]"
            marks = {d.attr for d in node.decorator_list if isinstance(d, ast.Attribute)}
            kind = next(m for m in ("sunny", "rainy", "boundary") if m in marks).capitalize()
            suites[suite_of(f)].append(dict(id=tid, name=node.name, type=kind, desc=desc,
                                            runs=runs.get(node.name, 0),
                                            result="Pass" if status.get(node.name) else "Fail",
                                            regression="regression" in marks))
    return suites


def main():
    suites = collect(sys.argv[1])
    out = ["# Test Cases - Blackjack Simulator (Phase 3 final)", "",
           "IEEE 829 format: ID, type, description with expected result, number of inputs run, actual result.",
           "Pass = actual result matched expected result.", ""]
    for name, rows in suites.items():
        out += [f"## {name}", "", "| ID | Type | Description / Expected Result | Inputs | Result |", "|---|---|---|---|---|"]
        out += [f"| {r['id']} | {r['type']} | {r['desc']} | {r['runs']} | {r['result']} |" for r in rows]
        out.append("")
    (ROOT / "docs/test_cases.md").write_text("\n".join(out))
    (ROOT / "docs/test_cases.json").write_text(json.dumps(suites, indent=1))
    total = sum(len(r) for r in suites.values())
    print(total, "test cases;", sum(r["runs"] for v in suites.values() for r in v), "runs;",
          sum(r["result"] == "Fail" for v in suites.values() for r in v), "failed")
    for name, rows in suites.items():
        print(f"  {name}: {len(rows)}")


if __name__ == "__main__":
    main()
