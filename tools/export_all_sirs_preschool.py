"""Export all preschool content from SIRS: self-work, olympiad, training, diag."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    scripts = [
        "tools/export_selfwork_from_sirs.py",
        "tools/export_sirs_preschool_lessons.py",
    ]
    for script in scripts:
        print(f"\n{'=' * 60}\n{script}\n{'=' * 60}")
        r = subprocess.run([sys.executable, str(ROOT / script)], cwd=ROOT)
        if r.returncode != 0:
            sys.exit(r.returncode)
    print("\nAll preschool exports completed.")


if __name__ == "__main__":
    main()
