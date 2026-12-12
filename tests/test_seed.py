"""Tests for reproducible generation with a seed"""
import os
import random
import subprocess
import sys

import pytest

import datacraft
from datacraft import __main__ as entrypoint

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
DATA_DIR = os.path.join(ROOT, 'tests', 'data')

# one of each kind of thing that uses randomness, dates have a fixed start so they do not depend on the current time
SPEC = {
    "id": {"type": "uuid"},
    "id3": {"type": "uuid", "config": {"variant": 3}},
    "id5": {"type": "uuid", "config": {"variant": 5}},
    "weighted": {"200": 0.5, "404": 0.3, "500": 0.2},
    "sampled": {"type": "values", "data": ["a", "b", "c", "d"], "config": {"sample": True}},
    "subset": {"type": "sample", "data": [1, 2, 3, 4, 5, 6], "config": {"count": 3}},
    "number": {"type": "rand_range", "data": [0, 1000]},
    "integer": {"type": "integer"},
    "word": {"type": "cc-word", "config": {"min": 4, "max": 12}},
    "letters": {"type": "char_class", "data": "abcdef", "config": {"mean": 4, "stddev": 1, "min": 1, "max": 6}},
    "unicode": {"type": "unicode_range", "data": ["0041", "005A"], "config": {"count": 5}},
    "ip": {"type": "ip"},
    "ip_precise": {"type": "ip.precise", "config": {"cidr": "10.0.0.0/8", "sample": True}},
    "mac": {"type": "net.mac"},
    "geo": {"type": "geo.pair"},
    "dist": {"type": "distribution", "data": "normal(mean=10, stddev=3)"},
    "many": {"type": "values", "data": [1, 2, 3], "config": {"count_dist": "uniform(start=1, end=3)", "as_list": True}},
    "day": {"type": "date", "config": {"start": "01-01-2020", "duration_days": 300}},
    "ts": {"type": "date.iso", "config": {"start": "2020-01-01T00:00:00", "format": "%Y-%m-%dT%H:%M:%S",
                                          "duration_days": 300}},
    "epoch": {"type": "date.epoch", "config": {"start": "01-01-2020", "duration_days": 300}},
    "status": {"type": "csv", "config": {"datafile": "test.csv", "headers": True, "column": 1, "sample": True}},
    "one_of": {"type": "weighted_ref", "data": {"A": 0.5, "B": 0.5}},
    "refs": {"A": ["a1", "a2"], "B": ["b1", "b2"]},
}


def _entries(**kwargs):
    return datacraft.entries(SPEC, 25, data_dir=DATA_DIR, **kwargs)


def test_same_seed_gives_same_records():
    assert _entries(seed=42) == _entries(seed=42)


def test_every_random_field_is_covered_by_the_seed():
    first, second = _entries(seed=1), _entries(seed=2)
    for key in SPEC:
        if key == "refs":
            continue
        assert [r[key] for r in first] != [r[key] for r in second], f"{key} did not change with the seed"


def test_no_seed_is_not_reproducible():
    assert _entries() != _entries()


def test_no_seed_leaves_random_state_alone():
    random.seed(99)
    expected = random.random()
    random.seed(99)
    list(datacraft.generator({"a": ["x", "y"]}, 3))
    assert random.random() == expected


def test_seed_works_for_all_api_entry_points():
    from dataclasses import dataclass

    @dataclass
    class Entry:
        number: float

    spec = {"number": {"type": "rand_range", "data": [0, 1000]}}
    assert list(datacraft.generator(spec, 5, seed=7)) == datacraft.entries(spec, 5, seed=7)
    assert datacraft.record_entries(Entry, spec, 5, seed=7) == list(datacraft.record_generator(Entry, spec, 5, seed=7))
    assert list(datacraft.parse_spec(spec).generator(5, seed=7)) == datacraft.entries(spec, 5, seed=7)
    assert datacraft.values_for(spec["number"], 5, seed=7) == datacraft.values_for(spec["number"], 5, seed=7)


def test_seed_can_be_a_string():
    spec = {"number": {"type": "rand_range", "data": [0, 1000]}}
    assert datacraft.entries(spec, 5, seed="release-1") == datacraft.entries(spec, 5, seed="release-1")
    assert datacraft.entries(spec, 5, seed="release-1") != datacraft.entries(spec, 5, seed="release-2")


def test_seeded_uuid4_is_a_valid_version_4_uuid():
    import uuid
    for record in datacraft.entries({"id": {"type": "uuid"}}, 20, seed=3):
        parsed = uuid.UUID(record["id"])
        assert parsed.version == 4
        assert parsed.variant == uuid.RFC_4122


def test_cli_seed(capsys):
    args = ['--inline', '{"n": {"type": "rand_range", "data": [0, 1000]}, "id:uuid": {}}', '-i', '5',
            '-f', 'json', '-x', '-l', 'off']
    outputs = []
    for seed in ('11', '11', '12'):
        entrypoint.main(args + ['--seed', seed])
        outputs.append(capsys.readouterr().out)
    assert outputs[0] == outputs[1]
    assert outputs[0] != outputs[2]


def test_cli_seed_is_reproducible_across_processes(tmpdir):
    import json
    spec_path = tmpdir.join('spec.json')
    spec_path.write(json.dumps(SPEC))
    outputs = []
    # hash seed changes the order of sets and string hashes between processes
    for hash_seed in ('1', '2'):
        env = dict(os.environ, PYTHONHASHSEED=hash_seed)
        result = subprocess.run(
            [sys.executable, '-c',
             'import sys; import datacraft._registered_types.entrypoint as e; e.load_custom(); '
             'from datacraft.__main__ import wrap_main; wrap_main()',
             '-s', str(spec_path), '-d', DATA_DIR, '-i', '20', '-f', 'json', '-x', '-l', 'off', '--seed', '5'],
            cwd=ROOT, env=env, capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        outputs.append(result.stdout)
    assert outputs[0] == outputs[1]
    assert len(json.loads(outputs[0])) == 20


def test_cli_seed_must_be_a_number():
    with pytest.raises(SystemExit):
        entrypoint.main(['--inline', '{"a": [1]}', '--seed', 'abc'])
