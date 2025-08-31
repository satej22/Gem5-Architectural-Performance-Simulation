import json
import os
import shutil
import subprocess
import time
from pathlib import Path

MEM_SIZE = "1GiB"
GEM5_BIN = "build/X86/gem5.opt"
RUNNER = "./base_mm_configurable.py"
OUT_ROOT = "m5out_static"
ART_ROOT = "artifacts_static"
FILES_TO_COPY = ["stats.txt", "config.ini", "config.json", "console.log", "simout"]

CPUS = ["O3", "ATOMIC", "TIMING"]
FREQS = [
    "600MHz", "800MHz", "1000MHz", "1200MHz", "1400MHz",
    "1600MHz", "1800MHz", "2000MHz", "2200MHz",
    "2400MHz", "2600MHz", "2800MHz", "3000MHz", "3200MHz",
]

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GEM5_BIN_P = (PROJECT_ROOT / GEM5_BIN).resolve()
RUNNER_P = (PROJECT_ROOT / RUNNER).resolve()
OUT_ROOT_P = (PROJECT_ROOT / OUT_ROOT).resolve()
ART_ROOT_P = (PROJECT_ROOT / ART_ROOT).resolve()


def ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def run_one(cpu: str, freq: str) -> dict:
    """Run a single configuration and return a small result dict."""
    run_name = f"CPU={cpu}_FREQ={freq}_MEM={MEM_SIZE}"
    outdir = OUT_ROOT_P / run_name
    ensure_dir(outdir)

    console_log = outdir / "console.log"

    env = os.environ.copy()
    env.setdefault("LC_ALL", "C.UTF-8")
    env.setdefault("LANG", "C.UTF-8")
    env.setdefault("PYTHONUTF8", "1")

    cmd = [
        str(GEM5_BIN_P),
        "-d", str(outdir),
        str(RUNNER_P),
        "--freq", freq,
        "--cpu", cpu,
        "--mem-size", MEM_SIZE,
    ]

    start = time.time()
    with console_log.open("w", encoding="utf-8", errors="ignore") as logf:
        proc = subprocess.run(
            cmd, stdout=logf, stderr=subprocess.STDOUT, env=env, cwd=str(PROJECT_ROOT)
        )
    wall = time.time() - start

    return {
        "cpu": cpu,
        "freq": freq,
        "mem_size": MEM_SIZE,
        "outdir": str(outdir),
        "returncode": proc.returncode,
        "wall_seconds": wall,
        "cmd": " ".join(cmd),
    }


def copy_artifacts(outdir: Path, artdir: Path) -> None:
    ensure_dir(artdir)
    for name in FILES_TO_COPY:
        src = outdir / name
        if src.is_file():
            dst = artdir / name
            ensure_dir(dst.parent)
            try:
                shutil.copy2(src, dst)
            except Exception as e:
                (artdir / f"copy_warning_{name}.txt").write_text(str(e), encoding="utf-8")


def parse_stats(stats_path: Path) -> dict:
    """Very small stats.txt parser (numeric values only)."""
    stats = {}
    if not stats_path.is_file():
        return stats
    for line in stats_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        parts = s.split()
        if len(parts) < 2:
            continue
        k, v = parts[0], parts[1]
        try:
            if v.isdigit() or (v.startswith(("+", "-")) and v[1:].isdigit()):
                stats[k] = float(int(v))
            else:
                stats[k] = float(v)
        except Exception:
            # ignore non-numeric
            pass
    return stats


def main():
    if not GEM5_BIN_P.is_file():
        raise SystemExit(f"gem5 binary not found: {GEM5_BIN_P}")
    if not RUNNER_P.is_file():
        raise SystemExit(f"runner not found: {RUNNER_P}")

    ensure_dir(OUT_ROOT_P)
    ensure_dir(ART_ROOT_P)

    for cpu in CPUS:
        for freq in FREQS:
            print(f"[run] CPU={cpu} FREQ={freq} MEM={MEM_SIZE}")
            result = run_one(cpu, freq)

            run_name = f"CPU={cpu}_FREQ={freq}_MEM={MEM_SIZE}"
            outdir = OUT_ROOT_P / run_name
            artdir = ART_ROOT_P / run_name

            # copy selected outputs
            copy_artifacts(outdir, artdir)

            # write meta.json (adds a few parsed metrics if available)
            stats = parse_stats(outdir / "stats.txt")
            sim_seconds = stats.get("sim_seconds")
            sim_insts = stats.get("sim_insts")
            cycles = (
                    stats.get("system.cpu.numCycles")
                    or stats.get("system.switch_cpus.numCycles")
                    or stats.get("system.cpu_cluster.cpus0.numCycles")
            )
            ipc = (sim_insts / cycles) if (sim_insts and cycles and cycles > 0) else None

            meta = {
                **result,
                "artifact_dir": str(artdir),
                "sim_seconds": sim_seconds,
                "sim_insts": sim_insts,
                "cpu_cycles": cycles,
                "ipc": ipc,
            }
            (artdir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
            (artdir / "run_command.txt").write_text(result["cmd"] + "\n", encoding="utf-8")

    print("[done] Static sweep complete.")


main()
