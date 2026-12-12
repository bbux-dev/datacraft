import os
from pathlib import Path

import datacraft.template_engines as engines


def test_basic_template():
    dir_path = Path(os.path.dirname(os.path.realpath(__file__)))
    engine = engines.for_file(dir_path / 'data' / 'template.jinja')

    rendered = engine.process({'A': 1, 'B': 2, 'C': 3, '_internal': {'_iteration': 1}})

    assert 'A:1, B:2, C:3' in rendered


def test_string_template_does_not_html_escape():
    engine = engines.string("{{ url }}")
    assert engine.process({"url": "http://a.b/?x=1&y='2'"}) == "http://a.b/?x=1&y='2'"
