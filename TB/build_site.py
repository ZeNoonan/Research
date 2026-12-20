"""Build index.html, the GitHub Pages view of the consolidation.

    python3 build_site.py

index.html is template.html with the worked example's inputs (the account map,
the three company TBs and the markup, all from data/) dropped in as JSON
between /*__DATA__*/ and /*__END_DATA__*/. The page does the consolidation
itself, in the browser, with a port of consolidate.py, so a change to any
figure flows through the IC matrix, the eliminations, the consolidation and
the thirteen checks, as it does in the workbook.

Run test_pipeline.py afterwards. It runs the page's own arithmetic under Node,
on the example and on the README's three problems, and checks every figure
against its own recalculation from data/. It never imports this file or
consolidate.py.

The build is deterministic: building twice gives the same bytes. Standard
library only.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import consolidate as pipe

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "template.html"
PAGE = HERE / "index.html"
SLOT = "/*__DATA__*/null/*__END_DATA__*/"
ACCOUNT_FIELDS = ("account", "ic", "mirror", "family", "layer", "differences_account", "type", "note")


def whole(x):
    """300.0 -> 300, so the block reads like the CSV it came from."""
    return int(x) if float(x).is_integer() else x


def payload():
    accounts, lines, markup = pipe.load(HERE / "data")
    return {
        "accounts": [{"code": code, **{k: account[k] for k in ACCOUNT_FIELDS}}
                     for code, account in sorted(accounts.items())],
        "lines": [{**line, "amount": whole(line["amount"])} for line in lines],
        "markup": markup,
        "catches": pipe.WHAT_IT_CATCHES,
    }


def to_json(data):
    """One account or TB line per row, so a change to data/ is a readable diff."""
    parts = []
    for key, value in data.items():
        if isinstance(value, list):
            rows = ",\n".join("  " + json.dumps(v, ensure_ascii=False) for v in value)
            parts.append(f"{json.dumps(key)}: [\n{rows}\n]")
        else:
            parts.append(f"{json.dumps(key)}: {json.dumps(value, ensure_ascii=False)}")
    return ("{\n" + ",\n".join(parts) + "\n}").replace("</", "<\\/")


def main():
    template = TEMPLATE.read_text(encoding="utf-8")
    if template.count(SLOT) != 1:
        sys.exit(f"{TEMPLATE.name} must hold {SLOT} exactly once")
    data = payload()
    page = template.replace(SLOT, f"/*__DATA__*/{to_json(data)}/*__END_DATA__*/")
    PAGE.write_text(page, encoding="utf-8")
    print(f"Wrote {PAGE.name}: {len(data['accounts'])} accounts, {len(data['lines'])} TB lines, "
          f"markup {data['markup']:.0%}. Run test_pipeline.py to check it.")


if __name__ == "__main__":
    main()
