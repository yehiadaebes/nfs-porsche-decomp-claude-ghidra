"""Checks that need no game files. They use small made-up inputs."""
import struct
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for folder in ("archives", "track_pipeline", "real_road", "data_tables", "exe_patching"):
    sys.path.insert(0, str(ROOT / "tools" / folder))

import gp
import pu_loc
import pu_patch
from refpack import unrefpack
from rp_enc import refpack_literal


@pytest.mark.parametrize("size", [0, 1, 3, 4, 111, 112, 113, 5000])
def test_compress_then_unpack_gives_the_same_bytes(size):
    data = bytes((i * 7) % 256 for i in range(size))
    unpacked, stated_length = unrefpack(refpack_literal(data))
    assert unpacked == data and stated_length == size


def test_every_patch_keeps_the_file_the_same_length():
    for name, (_, pairs) in pu_patch.PATCHES.items():
        for before, after in pairs:
            assert len(before) == len(after), name


def test_patch_is_refused_when_its_bytes_are_missing(tmp_path):
    wrong, out = tmp_path / "wrong.exe", tmp_path / "out.exe"
    wrong.write_bytes(bytes(4096))
    done = subprocess.run([sys.executable, ROOT / "tools/exe_patching/pu_patch.py", "apply", "race_cap_15", wrong, out],
                          capture_output=True)
    assert done.returncode != 0 and not out.exists()


def test_full_build_is_refused_for_a_different_exe(tmp_path):
    wrong, out = tmp_path / "wrong.exe", tmp_path / "build"
    wrong.write_bytes(bytes(4096))
    done = subprocess.run([sys.executable, ROOT / "tools/exe_patching/build_evo7.py", wrong, out], capture_output=True)
    assert done.returncode != 0 and not out.exists()


def test_text_file_round_trip(tmp_path):
    first, second = tmp_path / "a.loc", tmp_path / "b.loc"
    table = dict(hsz=20, ver=1, idx=[(1, 0), (2, 1)], langs=[[b"Pikes Peak", b"Nagao Pass"]])
    pu_loc.write(table, first)
    read = pu_loc.read(first)
    assert read["langs"] == table["langs"] and read["idx"] == table["idx"]
    pu_loc.write(read, second)
    assert first.read_bytes() == second.read_bytes()


def test_archive_listing(tmp_path):
    body, name = b"hello", b"file.txt\0"
    header = 16 + 8 + len(name)
    archive = tmp_path / "x.viv"
    archive.write_bytes(b"BIGF" + struct.pack(">III", header + len(body), 1, header)
                        + struct.pack(">II", header, len(body)) + name + body)
    subprocess.run([sys.executable, ROOT / "tools/archives/viv_extract.py", archive, "*", tmp_path / "out"], check=True)
    assert (tmp_path / "out" / "file.txt").read_bytes() == body


@pytest.mark.parametrize("route", ["nagao_pass", "haruna", "pikes_peak", "pikes_peak_full"])
def test_gps_routes_load(route):
    tracks, _, _ = gp.load(route + ".gpx")
    metres = gp.tom(tracks[0], tracks[0][0])
    assert len(metres) > 100 and tuple(metres[0]) == (0, 0)
