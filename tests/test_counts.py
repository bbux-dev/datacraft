"""exercise all the different variations for count specification for multiple types"""
import json
import pytest
import datacraft

from . import builder

VALUES_SPECS = [
    (builder.values([1, 2, 3]), 2),
    (builder.values("one"),     2),
    (builder.values({"one": 0.7, "two": 0.3}, prefix="@"), 2),

    (builder.values([1, 2, 3]), 5),
    (builder.values("one"),     5),
    (builder.values({"one": 0.7, "two": 0.3}, prefix="@"), 5)
]


@pytest.mark.parametrize("field_spec, count", VALUES_SPECS)
def test_count_values(field_spec, count):
    if 'config' in field_spec:
        field_spec['config']['count'] = count
    else:
        field_spec['config'] = {'count': count}
    entries = datacraft.entries({"field": field_spec}, 2)
    values = [entry['field'] for entry in entries]
    for value in values:
        assert isinstance(value, list), "Spec " + json.dumps(field_spec) + " did not create list type in output"
        assert len(value) == count, "Spec " + json.dumps(field_spec) + " did not create list of size 2s"


def test_count_dist_uniform_includes_both_ends_evenly():
    from collections import Counter
    supplier = datacraft.suppliers.count_supplier(count_dist="uniform(start=1, end=3)")
    counts = Counter(supplier.next(i) for i in range(3000))
    assert set(counts) == {1, 2, 3}
    assert all(800 < count < 1200 for count in counts.values())


def test_count_dist_normal_is_rounded_and_never_negative():
    supplier = datacraft.suppliers.count_supplier(count_dist="normal(mean=1, stddev=1)")
    values = [supplier.next(i) for i in range(5000)]
    assert all(isinstance(v, int) and v >= 0 for v in values)
    # rounding to nearest keeps the mean, truncation shifted it down by about a half
    assert 0.9 < sum(values) / len(values) < 1.25


@pytest.mark.parametrize("field_spec", [
    {"type": "values", "data": [1, 2, 3]},
    {"type": "char_class", "data": "abc"},
])
def test_large_count_dist_with_as_list(field_spec):
    field_spec["config"] = {"count_dist": "uniform(start=12, end=20)", "as_list": True}
    entries = datacraft.entries({"field": field_spec}, 5)
    assert len(entries) == 5


def test_count_supplier_from_distribution_allows_any_iteration_order():
    supplier = datacraft.suppliers.values([1, 2, 3], count_dist="uniform(start=1, end=3)")
    supplier.next(20)
    assert supplier.next(0) is not None
