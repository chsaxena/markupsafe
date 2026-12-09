import argparse
import hashlib
import json
import sys
import sysconfig
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def is_under(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect objective wheel facts.")
    parser.add_argument("--target", required=True)
    parser.add_argument("--baseline-run-id", required=True)
    parser.add_argument("--artifact-id", required=True)
    parser.add_argument("--wheel", required=True)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    wheel_path = Path(args.wheel).resolve()
    workspace_path = Path(args.workspace).resolve()
    actual_sha = sha256_file(wheel_path)

    venv_prefix = Path(sys.prefix).resolve()
    site_dirs = [
        Path(p).resolve()
        for p in {sysconfig.get_path("purelib"), sysconfig.get_path("platlib")}
        if p
    ]

    import markupsafe

    pkg_path = Path(markupsafe.__file__).resolve()
    pkg_in_venv_site = any(is_under(pkg_path, sd) for sd in site_dirs)
    pkg_in_workspace = is_under(pkg_path, workspace_path)

    escape_inner = getattr(markupsafe, "_escape_inner", None)
    escape_inner_module = getattr(escape_inner, "__module__", None)

    speedups_importable = False
    extension_path = None
    ext_in_venv_site = False
    native_inner_matches_speedups = False
    try:
        import markupsafe._speedups as speedups

        speedups_importable = True
        ext_file = getattr(speedups, "__file__", None)
        if ext_file:
            ext_p = Path(ext_file).resolve()
            extension_path = str(ext_p)
            ext_in_venv_site = any(is_under(ext_p, sd) for sd in site_dirs)
        native_inner_matches_speedups = (
            escape_inner is getattr(speedups, "_escape_inner", object())
        )
    except Exception:
        pass

    sample = '<script>alert("x")</script>'
    actual_out = str(markupsafe.escape(sample))

    report = {
        "schema_version": 1,
        "target": args.target,
        "baseline_run_id": args.baseline_run_id,
        "artifact_id": args.artifact_id,
        "wheel_file": wheel_path.name,
        "actual_sha256": actual_sha,
        "installed": True,
        "python_isolated_mode": bool(getattr(sys.flags, "isolated", 0)),
        "venv_prefix": str(venv_prefix),
        "import_path": str(pkg_path),
        "pkg_in_venv_site": pkg_in_venv_site,
        "pkg_in_workspace": pkg_in_workspace,
        "speedups_importable": speedups_importable,
        "extension_path": extension_path,
        "ext_in_venv_site": ext_in_venv_site,
        "escape_inner_module": escape_inner_module,
        "native_inner_matches_speedups": native_inner_matches_speedups,
        "behavior_input": sample,
        "behavior_output": actual_out,
    }

    Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
