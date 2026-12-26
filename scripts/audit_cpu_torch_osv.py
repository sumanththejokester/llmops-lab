"""Audit the CPU-only torch distribution through OSV.

pip-audit cannot resolve ``torch==...+cpu`` because that wheel is served by
the official PyTorch CPU index rather than PyPI. This check records the exact
installed build and fails closed if OSV reports a matching advisory. An empty
OSV result is not treated as proof that the package is vulnerability-free.
"""
from __future__ import annotations

import json
import sys
import urllib.request
from importlib import metadata


EXPECTED_VERSION = "2.14.0+cpu"
OSV_URL = "https://api.osv.dev/v1/query"


def main() -> int:
    try:
        distribution_version = metadata.version("torch")
    except metadata.PackageNotFoundError:
        print("torch is not installed", file=sys.stderr)
        return 1

    if distribution_version != EXPECTED_VERSION:
        print(f"unexpected torch distribution: {distribution_version}", file=sys.stderr)
        return 1

    try:
        import torch
    except ImportError as exc:
        print(f"torch import failed: {exc}", file=sys.stderr)
        return 1

    build = {
        "distribution_version": distribution_version,
        "torch_version": torch.__version__,
        "cuda_available": bool(torch.cuda.is_available()),
        "cuda_build": torch.version.cuda,
        "source": "https://download.pytorch.org/whl/cpu",
    }
    print(json.dumps(build, sort_keys=True))
    if build["cuda_available"] or build["cuda_build"] is not None:
        print("CPU-only torch verification failed", file=sys.stderr)
        return 1

    query = json.dumps(
        {
            "package": {"name": "torch", "ecosystem": "PyPI"},
            "version": distribution_version,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        OSV_URL,
        data=query,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            result = json.load(response)
    except (OSError, ValueError) as exc:
        print(f"OSV query failed closed: {exc}", file=sys.stderr)
        return 1

    vulnerabilities = result.get("vulns", [])
    print(json.dumps({"osv_matches": len(vulnerabilities)}, sort_keys=True))
    if vulnerabilities:
        print(json.dumps(vulnerabilities, sort_keys=True), file=sys.stderr)
        return 1

    print("OSV returned no matching torch advisory; this is not a vulnerability-free classification.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
