import datacraft


def test_spec_acts_like_dictionary():
    raw = {
        "field": {"type": "uuid"}
    }

    spec = datacraft.DataSpec(raw)

    spec['key'] = ['a', 'b', 'c']
    assert 'key' in spec
    assert 'field' in spec

    spec.pop('field')
    assert 'field' not in spec

    del spec['key']
    assert 'key' not in spec

    # to get coverage for __repr__
    print(spec)


def test_spec_is_a_populated_dictionary():
    import copy
    import json
    raw = {"a": [1, 2], "b": [3]}
    spec = datacraft.parse_spec(raw)
    expected = {"a": {"type": "values", "data": [1, 2]}, "b": {"type": "values", "data": [3]}}

    assert len(spec) == 2
    assert list(spec) == ["a", "b"]
    assert dict(spec) == expected
    assert spec == expected
    assert spec != {}
    assert json.loads(json.dumps(spec)) == expected
    assert spec.copy() == expected
    assert dict(spec.raw_spec) == expected
    assert copy.deepcopy(spec) == expected
    assert [key for key in spec] == ["a", "b"]

    spec.update({"c": {"type": "values", "data": [4]}})
    assert "c" in spec.raw_spec
    assert spec.setdefault("d", {"type": "uuid"}) == {"type": "uuid"}
    assert next(spec.generator(1))["c"] == 4


def test_spec_pop_missing_key_returns_default():
    spec = datacraft.DataSpec({"a": [1]})
    assert spec.pop("zzz") is None
    assert spec.pop("zzz", 7) == 7
