#!/usr/bin/env python3
"""Run compare.cinch's executable, report each library's median per case, and write the record.

The program times cinch-unicode, the unicode-normalization crate and Python's unicodedata in its own process, each around
one call per case and round (compare.cinch). This launches it 10 times, the method's independent unit
(cinch-ports portbench/README.md, "Integrity"), drops each launch's first round as warm-up, and prints
every library's median time per case and its ratio to cinch-unicode's. The libraries must give the same
answer, or the run fails. cinch-semver's bench/compare.py, adapted.

With --record, it also writes the run's record (cinch-ports' portbench/README.md): the context and
every measured round of every library. bench/record.py is a copy of cinch-ports' portbench/record.py;
its portbench/render.py makes the report and the README's speed section from the record.

Usage: compare.py COMPARE_EXE [--launches N] [--rounds N] [--record PATH --machine NAME [--host NAME]
                                    --compiler-tree DIR [--patches DIR] [--port-commit C] --opt N --lto KIND]
"""

import argparse
import os
import platform
import statistics
import subprocess
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I leaves the script's own directory off the path
import record  # noqa: E402 - bench/record.py, beside this file

OURS = "cinch-unicode"
WARMUP = 1
# Separate launches of the program are the method's independent unit (cinch-ports
# portbench/README.md, "Integrity").
LAUNCHES = 10
CASES = ("nfc/ascii", "nfc/composed", "nfc/decomposed", "nfd/composed", "nfkc/compatible", "nfc/marks", "is-nfc/composed")
# Each library gets a string of its own language, whose encoding it need not check.
INPUTS = {case: {name: "trusted" for name in (OURS, "unicode-normalization", "unicodedata")} for case in CASES}


def implementations():
    crates = HERE.parent / "routes" / "crates"
    return {
        OURS: {"role": "cinch", "package": OURS, "version": None, "build": {"opt_level": 2, "lto": "thin"}},
        "unicode-normalization": {
            "role": "rust", "package": "unicode-normalization",
            "version": record.crate_version(crates / "Cargo.lock", "unicode-normalization"),
            "build": record.cargo_profile(crates / "Cargo.toml"),
            "via": "cinch-bindings' crates route, one call a case: the form collected into a String (competitors/src/lib.rs), the crate's quick check first"},
        # The route embeds the machine's own python3, the one that runs this script.
        "unicodedata": {"role": "python", "package": "unicodedata", "version": f"CPython {platform.python_version()}",
                        "via": f"cinch-bindings' pypi route, CPython embedded; its tables are Unicode {unicodedata.unidata_version}"},
    }


def launch(exe, env, rounds, n):
    """The measured samples of one launch of the program, numbered `n`, each named as
    portbench's record.py takes them, and the answers each case gave."""
    env = {**env, **({"PORTBENCH_ROUNDS": str(rounds)} if rounds else {})}
    out = subprocess.run([exe], capture_output=True, text=True, check=False, env=env)
    if out.returncode:
        sys.exit(f"{exe} exited {out.returncode}: {out.stderr.strip()[-400:]}\n{out.stdout[-400:]}")
    answers, counts, samples = {}, {}, []
    for line in out.stdout.splitlines():
        case, name, ns, thread, process, cpu0, cpu1, answer = line.split()
        answers.setdefault(case, set()).add(int(answer))
        rnd = counts.get((case, name), 0) - WARMUP
        counts[(case, name)] = rnd + WARMUP + 1
        if rnd >= 0:  # each launch's first round warms up
            samples.append({"case": case, "implementation": name, "round": rnd, "ns": int(ns),
                            "answer": int(answer), "cpu_time": int(thread), "process_cpu_time": int(process),
                            "cpus": (int(cpu0), int(cpu1)), "launch": n})
    wrong = {c: a for c, a in answers.items() if len(a) != 1}
    if wrong:
        sys.exit(f"the libraries disagree: {wrong}\n{out.stdout}")
    return samples, answers


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("exe")
    ap.add_argument("--record", type=Path, help="write the run's record here")
    ap.add_argument("--machine", help="the VM's name")
    ap.add_argument("--host", help="the physical machine the VM runs on, which the VM cannot see")
    ap.add_argument("--launches", type=int, default=LAUNCHES, help=f"times the program is launched (default {LAUNCHES})")
    ap.add_argument("--rounds", type=int, help="rounds per launch, the warm-up included (default: compare.cinch's 21)")
    ap.add_argument("--compiler-tree", help="the Stage 3 tree compare.cinch was built with")
    ap.add_argument("--patches", help="the directory of patches that tree was built with")
    ap.add_argument("--port-commit", help="the port's commit, as the workstation read it")
    ap.add_argument("--opt", type=int, default=2)
    ap.add_argument("--lto", default="thin")
    args = ap.parse_args()
    if args.record:
        ctx = record.context(
            OURS, args.machine, args.exe, record.compiler(args.compiler_tree, args.patches),
            {"opt": args.opt, "lto": args.lto, "driver": "cinch-project"}, implementations(), WARMUP,
            "portbench's clocks (clocks.rs) around one call: CLOCK_MONOTONIC as real_time, the calling "
            "thread's CPU time as cpu_time, the process's as process_cpu_time",
            port_commit=args.port_commit, host=args.host,
            upstreams=record.upstreams(HERE.parent / "upstream.json"),
            notes="One call a case, on a text each library holds as its own string: 930,000 bytes of ASCII; 203,000 bytes of "
                  "seven scripts, in NFC, or the same text in NFD; 108,000 bytes of compatibility characters; and one letter "
                  "with 30,000 combining marks. All but the last repeat a sentence of 28 to 113 characters, so caches and "
                  "branch predictors do better than on a longer text. Every character is in Unicode 16.0, so the "
                  "libraries' versions of Unicode make no difference to the answers.")
    env = dict(os.environ)
    samples, answers = [], {}
    for n in range(args.launches):
        got, ans = launch(args.exe, env, args.rounds, n)
        samples += got
        for c, a in ans.items():
            answers.setdefault(c, set()).update(a)
    wrong = {c: a for c, a in answers.items() if len(a) != 1}
    if wrong:
        sys.exit(f"the launches disagree: {wrong}")
    print(f"{'case':16} {'library':22} {'median ms':>10} {'x ' + OURS:>17}  answer")
    for case in answers:
        names = dict.fromkeys(s["implementation"] for s in samples if s["case"] == case)
        medians = {n: statistics.median(s["ns"] / 1e6 for s in samples
                                        if s["case"] == case and s["implementation"] == n) for n in names}
        for name, ms in medians.items():
            print(f"{case:16} {name:22} {ms:10.2f} {ms / medians[OURS]:17.2f}  {next(iter(answers[case]))}", flush=True)
    if args.record:
        rounds = 1 + max(s["round"] for s in samples)
        record.write(args.record, ctx, samples, rounds, INPUTS)
        print(f"record: {args.record}", flush=True)


if __name__ == "__main__":
    main()
