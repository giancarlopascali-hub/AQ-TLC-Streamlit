"""Run the full dependency audit and check one documented, inapplicable advisory."""
import json
from pathlib import Path
import subprocess
import sys


def main():
    audit = subprocess.run(
        [sys.executable, "-m", "pip_audit", "-r", sys.argv[1], "--format=json"],
        stdout=subprocess.PIPE, text=True,
    )
    if audit.returncode == 0:
        return 0
    if audit.returncode != 1 or not audit.stdout.strip():
        return audit.returncode
    report = json.loads(audit.stdout)
    findings = [(pkg, issue) for pkg in report["dependencies"] for issue in pkg.get("vulns", [])]
    for pkg, issue in findings:
        print(pkg["name"], pkg["version"], issue["id"], "Fix versions:", issue["fix_versions"])
    if len(findings) != 1 or any("skip_reason" in pkg for pkg in report["dependencies"]):
        return 1

    # https://github.com/advisories/GHSA-rr9w-vmjp-9cg9
    # The app decodes RGB pixels. It does not perform Pillow ImageMath arithmetic.
    # Stop accepting this finding as soon as a fix or an affected code path exists.
    pkg, issue = findings[0]
    ids = {issue["id"], *issue.get("aliases", [])}
    if (pkg["name"].lower() != "pillow" or pkg["version"] != "13.0.0"
            or "CVE-2026-137940" not in ids or issue["fix_versions"]):
        return 1
    sources = subprocess.check_output(["git", "ls-files", "-z", "*.py"]).decode().split("\0")
    if any("imagemath" in Path(name).read_text(encoding="utf-8").lower()
           for name in sources if name and Path(name).resolve() != Path(__file__).resolve()):
        return 1
    print("::warning::Pillow 13.0.0 CVE-2026-137940 has no published fix. "
          "AQ-TLC does not use ImageMath. Upgrade Pillow when a fix is available.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
