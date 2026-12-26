"""Build the final Porsche_evo7.exe from your own original Porsche.exe, checking every step.

    python build_evo7.py <original Porsche.exe> <output folder>

Runs the separate build scripts in order and compares each result with the hash in Appendix B of the paper.
Stops at the first mismatch. The original exe is only read, never changed. Needs NASM on the PATH (step evo4)."""
import hashlib, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
VANILLA = "02437ddbf41af86dffe14251b28ed8889bd1c4c904fe77ff730d8912257ec90d"
# (script, input, output, first 16 hex digits of the expected SHA-256)
STEPS = [
    ("pu_patch.py", "vanilla", "grid9c", "9b48721b19a01479"),
    ("mk_evo2_exe.py", "grid9c", "evo2", "06233b5a0415d638"),
    ("mk_evo3_exe.py", "evo2", "evo3", "10863376652c5e13"),
    ("mk_evo4_exe.py", "evo3", "evo4", "73a93c8d15a2683e"),
    ("mk_evo5_exe.py", "evo4", "evo5", "1832309067cc750e"),
    ("mk_evo6_exe.py", "evo5", "evo6", "4dffa94aa2201dc3"),
    ("mk_evo7_exe.py", "evo6", "evo7", "e160499f6cf1e54d"),
]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main(original, out):
    if sha(original) != VANILLA:
        raise SystemExit("This is not the exe this project was built for (see the README). Nothing was written.")
    os.makedirs(out, exist_ok=True)
    path = {"vanilla": original}
    for script, src, dst, want in STEPS:
        path[dst] = os.path.join(out, "Porsche_%s.exe" % dst)
        extra = ["apply", "race_cap_15", "grid_9", "hud_9", "results_8rows"] if script == "pu_patch.py" else []
        subprocess.run([sys.executable, os.path.join(HERE, script), *extra, path[src], path[dst]],
                       check=True, stdout=subprocess.DEVNULL)
        got = sha(path[dst])[:16]
        if got != want:
            raise SystemExit("%s: hash %s, expected %s. Stopped." % (dst, got, want))
        print("%-7s %s  matches the paper" % (dst, got))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
