import pytest

import datacraft


def _loader_for(spec):
    return datacraft.loader.field_loader(spec)


def test_load_config_missing_config_ref_names_the_ref():
    spec = {"v": {"type": "values", "data": [1], "config": {"config_ref": "NOPE"}}}
    with pytest.raises(datacraft.SpecException, match="NOPE"):
        datacraft.entries(spec, 1)


def test_load_config_field_config_overrides_config_ref():
    spec = {
        "v": {"type": "values", "data": [1], "config": {"prefix": "local-", "config_ref": "CFG"}},
        "refs": {"CFG": {"type": "config_ref", "config": {"prefix": "shared-", "suffix": "-shared"}}}
    }
    assert datacraft.entries(spec, 1) == [{"v": "local-1-shared"}]


def test_load_config_does_not_modify_field_spec():
    field_spec = {"type": "values", "data": [1], "config": {"config_ref": "CFG"}}
    spec = {"v": field_spec, "refs": {"CFG": {"type": "config_ref", "config": {"suffix": "!"}}}}
    loader = _loader_for(spec)
    loaded_spec = loader.specs["v"]
    config = datacraft.utils.load_config(loaded_spec, loader, extra="value")
    assert config == {"config_ref": "CFG", "suffix": "!", "extra": "value"}
    assert loaded_spec["config"] == {"config_ref": "CFG"}
