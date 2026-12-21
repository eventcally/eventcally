#!/usr/bin/env python3
"""Group the repository's open Dependabot alerts into one row per package to bump.

Dependabot files one alert per advisory and manifest, so a single package often
has a dozen alerts (and a package.json + package-lock.json pair for the same
advisory). What matters for a bump is: which package, in which lockfile, needs
at least which version. This script answers exactly that.

Usage: python .claude/skills/dependabot-alerts/scripts/list_alerts.py [--json]
Needs an authenticated `gh` with access to the repo's security alerts.
"""

import json
import subprocess
import sys

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def version_key(v):
    parts = []
    for p in v.replace("-", ".").split("."):
        parts.append((0, int(p), "") if p.isdigit() else (1, 0, p))
    return parts


def fetch_alerts():
    out = subprocess.run(
        [
            "gh",
            "api",
            "--paginate",
            "--slurp",
            "repos/{owner}/{repo}/dependabot/alerts?state=open&per_page=100",
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return [alert for page in json.loads(out) for alert in page]


def group(alerts):
    rows = {}
    for a in alerts:
        pkg = a["dependency"]["package"]
        manifest = a["dependency"]["manifest_path"]
        # package.json and package-lock.json of one directory are one bump
        directory = manifest.rsplit("/", 1)[0] if "/" in manifest else "."
        key = (pkg["ecosystem"], directory, pkg["name"])
        row = rows.setdefault(
            key,
            {
                "ecosystem": pkg["ecosystem"],
                "directory": directory,
                "package": pkg["name"],
                "manifests": set(),
                "scope": set(),
                "relationship": set(),
                "severity": "low",
                "min_patched": None,
                "unpatched": [],
                "alerts": [],
                "advisories": set(),
            },
        )
        row["manifests"].add(manifest)
        row["scope"].add(a["dependency"].get("scope") or "?")
        row["relationship"].add(a["dependency"].get("relationship") or "?")
        row["alerts"].append(a["number"])
        row["advisories"].add(a["security_advisory"]["ghsa_id"])
        sev = a["security_advisory"]["severity"]
        if SEVERITY_ORDER.get(sev, 9) < SEVERITY_ORDER.get(row["severity"], 9):
            row["severity"] = sev
        patched = (a["security_vulnerability"].get("first_patched_version") or {}).get(
            "identifier"
        )
        if patched is None:
            row["unpatched"].append(a["number"])
        elif row["min_patched"] is None or version_key(patched) > version_key(
            row["min_patched"]
        ):
            # the highest "first patched" version fixes every advisory at once
            row["min_patched"] = patched
    result = []
    for row in rows.values():
        for k in ("manifests", "scope", "relationship", "advisories"):
            row[k] = sorted(row[k])
        row["alerts"].sort()
        result.append(row)
    result.sort(key=lambda r: (SEVERITY_ORDER.get(r["severity"], 9), r["package"]))
    return result


def main():
    rows = group(fetch_alerts())
    if "--json" in sys.argv:
        json.dump(rows, sys.stdout, indent=2)
        print()
        return
    if not rows:
        print("No open Dependabot alerts.")
        return
    print(
        f"{sum(len(r['alerts']) for r in rows)} open alerts in {len(rows)} packages\n"
    )
    for r in rows:
        target = r["min_patched"] or "NO PATCHED VERSION"
        print(
            f"[{r['severity']:8}] {r['ecosystem']:6} {r['directory']:10} "
            f"{r['package']} -> >= {target}"
        )
        print(
            f"           {', '.join(r['relationship'])} / {', '.join(r['scope'])}; "
            f"manifests: {', '.join(r['manifests'])}"
        )
        print(f"           alerts: {', '.join(f'#{n}' for n in r['alerts'])}")
        if r["unpatched"] and r["min_patched"]:
            print(
                f"           no fix yet for: {', '.join(f'#{n}' for n in r['unpatched'])}"
            )
        print()


if __name__ == "__main__":
    main()
