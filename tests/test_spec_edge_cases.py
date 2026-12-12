"""Tests for specs where the schema and the type implementation used to disagree, or where an invalid spec
resulted in an error that was not a SpecException"""
import datetime
import time

import pytest

import datacraft


def _first(spec, **kwargs):
    return datacraft.entries(spec, 1, **kwargs)[0]


@pytest.mark.parametrize("cidr,prefix", [
    ("10.0.0.0/8", "10."),
    ("10.128.0.0/9", "10."),
    ("192.168.1.1/32", "192.168.1.1"),
])
def test_ip_precise_all_prefix_sizes_pass_schema(cidr, prefix):
    spec = {"ip": {"type": "ip.precise", "config": {"cidr": cidr, "sample": True}}}
    assert _first(spec, enforce_schema=True)["ip"].startswith(prefix)


def test_ip_precise_large_network_does_not_iterate_all_addresses():
    start = time.time()
    spec = {"ip": {"type": "ip.precise", "config": {"cidr": "10.0.0.0/8"}}}
    assert _first(spec)["ip"] == "10.0.0.0"
    assert time.time() - start < 1.0


@pytest.mark.parametrize("cidr", ["10.0.0.0/33", "10.0.0.1/8", "not-a-cidr"])
def test_ip_precise_invalid_cidr_is_spec_exception(cidr):
    spec = {"ip": {"type": "ip.precise", "config": {"cidr": cidr}}}
    with pytest.raises(datacraft.SpecException, match=cidr):
        _first(spec)


@pytest.mark.parametrize("field_type", ["masked", "regex_replace"])
def test_string_data_for_regex_replace_passes_schema(field_type):
    spec = {
        "ssn": {"type": field_type, "ref": "raw", "data": "NNN-NN-NNNN"},
        "refs": {"raw": ["123-45-6789"]}
    }
    assert _first(spec, enforce_schema=True)["ssn"] == "NNN-NN-NNNN"


@pytest.mark.parametrize("key", ["id:rownum?offset=5", "id:iteration?offset=5"])
def test_iteration_shorthand_offset_passes_schema(key):
    records = datacraft.entries({key: {}}, 2, enforce_schema=True)
    assert records == [{"id": 5}, {"id": 6}]


@pytest.mark.parametrize("field_type,scale", [
    ("date.epoch", 1),
    ("date.epoch.ms", 1000),
    ("date.epoch.millis", 1000),
])
def test_date_epoch_uses_config_ref(field_type, scale):
    spec = {
        "ts": {"type": field_type, "config": {"config_ref": "dates"}},
        "refs": {"dates": {"type": "config_ref", "config": {"start": "01-01-2020", "duration_days": 1}}}
    }
    lower = datetime.datetime(2019, 12, 30).timestamp() * scale
    upper = datetime.datetime(2020, 1, 4).timestamp() * scale
    for record in datacraft.entries(spec, 20):
        assert lower <= record["ts"] <= upper


@pytest.mark.parametrize("data", [
    [0, 10, -1],
    [0, 10, 0],
    [0, 10, 0.0],
    [0.0, 10.0, -0.5],
])
def test_range_step_must_be_positive(data):
    with pytest.raises(datacraft.SpecException, match="step"):
        _first({"field": {"type": "range", "data": data}})


@pytest.mark.parametrize("spec", [
    {"type": "unicode_range", "data": ["0041", "0030"]},
    {"type": "unicode_range", "data": ["0041", "0030"], "config": {"count": 3}},
    {"type": "char_class", "data": "abc", "config": {"exclude": "abc"}},
    {"type": "char_class", "data": "abc", "config": {"min": 5, "max": 2}},
    {"type": "cc-digits", "config": {"min": 5, "max": 2}},
])
def test_nothing_to_sample_from_is_spec_exception(spec):
    with pytest.raises(datacraft.SpecException):
        _first({"field": spec})


@pytest.mark.parametrize("cast,expected", [
    ("upper", "ABC"),
    ("zfill5", "00abc"),
    ("upper;zfill5", "00ABC"),
])
def test_all_casters_pass_schema(cast, expected):
    spec = {"field": {"type": "values", "data": "abc", "config": {"cast": cast}}}
    assert _first(spec, enforce_schema=True)["field"] == expected
