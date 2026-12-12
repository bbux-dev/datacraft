import decimal

import pytest

import datacraft
from . import builder


def test_geo_lat_default_precision():
    spec = _geo_lat_spec()
    _test_geo_spec_falls_in_range(spec, 'lat', -90.0, 90.0, -4)


def test_geo_lat_precision():
    spec = _geo_lat_spec(precision=1)
    _test_geo_spec_falls_in_range(spec, 'lat', -90.0, 90.0, -1)


def test_geo_long_precision():
    spec = _geo_long_spec(precision=3)
    _test_geo_spec_falls_in_range(spec, 'long', -180.0, 180.0, -3)


def test_geo_long_invalid_precision():
    spec = _geo_long_spec(precision=3.3)
    with pytest.raises(datacraft.SpecException):
        datacraft.loader.field_loader(spec).get('long').next(0)


def test_geo_long_precision_shorthand():
    spec = {"long:geo.long?precision=2": {}}
    _test_geo_spec_falls_in_range(spec, 'long', -180.0, 180.0, -2)


def _test_geo_spec_falls_in_range(spec, key, start, end, exponent):
    supplier = datacraft.loader.field_loader(spec).get(key)
    value = supplier.next(0)
    _verify_in_range_and_has_precision(value, start, end, exponent)


def test_geo_spec_pair_default_order():
    spec = _geo_pair_spec(precision=1)
    supplier = datacraft.loader.field_loader(spec).get('pair')
    value = supplier.next(0)
    parts = value.split(',')
    _verify_long(parts[0], -1)
    _verify_lat(parts[1], -1)


def test_geo_spec_pair_lat_first():
    spec = _geo_pair_spec(precision=2, lat_first="yes")
    supplier = datacraft.loader.field_loader(spec).get('pair')
    value = supplier.next(0)
    parts = value.split(',')
    _verify_long(parts[1], -2)
    _verify_lat(parts[0], -2)


def test_geo_spec_pair_reduced_ranges():
    start_lat = 0.0
    end_lat = 75.0
    start_long = -180.0
    end_long = -90.0
    spec = _geo_pair_spec(
        start_lat=start_lat,
        end_lat=end_lat,
        start_long=start_long,
        end_long=end_long)

    supplier = datacraft.loader.field_loader(spec).get('pair')
    value = supplier.next(0)
    parts = value.split(',')
    _verify_in_range_and_has_precision(parts[0], start_long, end_long, -4)
    _verify_in_range_and_has_precision(parts[1], start_lat, end_lat, -4)


def test_geo_spec_pair_reduced_ranges_bbox():
    start_lat = -90
    end_lat = -45.0
    start_long = 90.0
    end_long = 180.0

    spec = _geo_pair_spec(bbox=[start_long, start_lat, end_long, end_lat])

    supplier = datacraft.loader.field_loader(spec).get('pair')
    value = supplier.next(0)
    parts = value.split(',')
    _verify_in_range_and_has_precision(parts[0], start_long, end_long, -4)
    _verify_in_range_and_has_precision(parts[1], start_lat, end_lat, -4)


def test_geo_spec_pair_invalid_bbox():
    spec = _geo_pair_spec(bbox='1,2,3,4')
    with pytest.raises(datacraft.SpecException):
        datacraft.loader.field_loader(spec).get('pair').next(0)


def test_geo_pair_as_list():
    start_lat = -45.0
    end_lat = 45.0
    start_long = 50.0
    end_long = 60.0

    spec = _geo_pair_spec(bbox=[start_long, start_lat, end_long, end_lat], as_list=True)

    supplier = datacraft.loader.field_loader(spec).get('pair')
    value = supplier.next(0)
    assert isinstance(value, list)
    _verify_in_range_and_has_precision(value[0], start_long, end_long, -4)
    _verify_in_range_and_has_precision(value[1], start_lat, end_lat, -4)


def _verify_lat(value, exponent):
    _verify_in_range_and_has_precision(value, -90.0, 90.0, exponent)


def _verify_long(value, exponent):
    _verify_in_range_and_has_precision(value, -180.0, 180.0, exponent)


def _verify_in_range_and_has_precision(value, start, end, exponent):
    as_decimal = decimal.Decimal(str(value))
    assert as_decimal >= start
    assert as_decimal <= end
    assert as_decimal.as_tuple().exponent >= exponent, f'value has wrong exponent {value}, expected {exponent}'


def _geo_lat_spec(**config):
    return builder.spec_builder() \
        .add_field('lat', builder.geo_lat(**config)) \
        .build()


def _geo_long_spec(**config):
    return builder.spec_builder() \
        .add_field('long', builder.geo_long(**config)) \
        .build()


def _geo_pair_spec(**config):
    return builder.spec_builder() \
        .add_field('pair', builder.geo_pair(**config)) \
        .build()


def test_geo_long_default_range_covers_full_globe():
    values = [r["long"] for r in datacraft.entries({"long": {"type": "geo.long"}}, 500)]
    assert all(-180 <= v <= 180 for v in values)
    # with latitude bounds these would never be produced
    assert any(v > 90 for v in values)
    assert any(v < -90 for v in values)


def test_geo_pair_default_longitude_covers_full_globe():
    spec = {"pair": {"type": "geo.pair", "config": {"as_list": True}}}
    longs = [r["pair"][0] for r in datacraft.entries(spec, 500)]
    lats = [r["pair"][1] for r in datacraft.entries(spec, 500)]
    assert any(abs(v) > 90 for v in longs)
    assert all(abs(v) <= 90 for v in lats)
