import json
import os

import catalogue
import pytest

import datacraft
from datacraft import __main__ as entrypoint

test_dir = f'{os.path.dirname(os.path.realpath(__file__))}/data'


def test_parse_empty_args():
    with pytest.raises(datacraft.SpecException):
        entrypoint.main([])


def test_parse_custom_code():
    entrypoint.main(['-c', os.path.join(test_dir, 'custom.py'), '--inline', '{}'])

    # verify string_reverser is now in registry
    handler = datacraft.registries.lookup_type('string_reverser')
    assert handler is not None


def test_parse_defaults_file():
    args = ['--defaults', os.path.join(test_dir, 'new_defaults.json'), '--inline', '{}']
    _test_default_is_changed('date_format', args, "%Y-%m-%d")


def test_parse_set_defaults():
    args = ['--set-defaults', 'date_format=%Y-%m-%d', '--inline', '{}']
    _test_default_is_changed('date_format', args, "%Y-%m-%d")


def test_parse_set_default_invalid_ignored():
    args = ['--set-defaults', 'incorrect_format', 'is_valid=should_exist', '--inline', '{}']
    entrypoint.main(args)
    with pytest.raises(catalogue.RegistryError):
        datacraft.registries.get_default('incorrect_format')


def test_parse_sample_mode():
    args = ['--sample-lists', '--inline', '{}']
    _test_default_is_changed('sample_mode', args, True)


def _test_default_is_changed(key, args, expected):
    orig_value = datacraft.registries.get_default(key)
    entrypoint.main(args)
    new_value = datacraft.registries.get_default(key)
    # reset default in registry
    datacraft.registries.set_default(key, orig_value)
    assert orig_value != new_value
    assert new_value == expected, f'{key} changed with args {args}, expected {expected}, but got {new_value}'


def test_parse_debug_spec(tmpdir):
    args = ['--debug-spec', '-o', str(tmpdir), '--inline', '{foo: [1,2,3]}']
    entrypoint.main(args)
    assert os.path.exists(os.path.join(tmpdir, 'generated-0'))


def test_parse_debug_spec_yaml(tmpdir):
    args = ['--debug-spec-yaml', '-o', str(tmpdir), '--inline', '{foo: [1,2,3]}']
    entrypoint.main(args)
    assert os.path.exists(os.path.join(tmpdir, 'generated-0'))


def test_parse_debug_defaults(tmpdir):
    args = ['--debug-defaults', '-o', str(tmpdir)]
    entrypoint.main(args)
    assert os.path.exists(os.path.join(tmpdir, 'dataspec_defaults.json'))


def test_parse_debug_defaults(tmpdir):
    args = ['--debug-defaults', '-o', str(tmpdir)]
    entrypoint.main(args)
    assert os.path.exists(os.path.join(tmpdir, 'dataspec_defaults.json'))


def test_parse_apply_raw(tmpdir):
    args = ['-o', str(tmpdir),
            '--apply-raw',
            '-t', os.path.join(test_dir, 'template.jinja'),
            '--inline', '{"A": 1, "B":2, "C": 3}']
    entrypoint.main(args)
    assert os.path.exists(os.path.join(tmpdir, 'generated-0'))


def test_parse_template_output(tmpdir):
    args = ['-o', str(tmpdir),
            '-t', os.path.join(test_dir, 'template.jinja'),
            '--inline', '{"A": 1, "B":2, "C": 3}']
    entrypoint.main(args)
    assert os.path.exists(os.path.join(tmpdir, 'generated-0'))


def test_parse_template_output_inline(tmpdir):
    args = ['-o', str(tmpdir),
            '-t', 'A:{{ A }}, B:{{ B }}, C:{{ C }}',
            '--inline', '{"A": 1, "B":2, "C": 3}']
    entrypoint.main(args)
    assert os.path.exists(os.path.join(tmpdir, 'generated-0'))


def test_parse_format_output(tmpdir):
    args = ['-o', str(tmpdir),
            '--format', 'json',
            '--inline', '{"A": 1, "B":2, "C": 3}']
    entrypoint.main(args)
    assert os.path.exists(os.path.join(tmpdir, 'generated-0'))


def test_parse_spec_and_inline_invalid():
    args = ['--spec', os.path.join(test_dir, 'spec.json'),
            '--inline', '{"A": 1, "B":2, "C": 3}']
    with pytest.raises(datacraft.SpecException):
        entrypoint.main(args)


def test_parse_spec_invalid_path():
    args = ['--spec', os.path.join(test_dir, 'spec_not_there.json')]
    with pytest.raises(datacraft.SpecException, match='spec_not_there.json'):
        entrypoint.main(args)


def test_parse_spec_not_json_or_yaml():
    args = ['--spec', os.path.join(test_dir, 'blank_file')]
    with pytest.raises(datacraft.SpecException):
        entrypoint.main(args)


def test_parse_spec_yaml_format(tmpdir):
    args = ['--spec', os.path.join(test_dir, 'spec.yaml'),
            '-o', str(tmpdir),
            '-i', '5']
    entrypoint.main(args)
    assert os.path.exists(os.path.join(tmpdir, 'generated-0'))


def test_parse_inline_yaml(tmpdir):
    args = ['-o', str(tmpdir),
            '--format', 'json',
            '--inline', '{A: 1, B: [2, 4, 6], C: 3}',
            '-i', '5']
    entrypoint.main(args)
    assert os.path.exists(os.path.join(tmpdir, 'generated-0'))


def test_parse_inline_yaml_blank_string():
    args = ['--format', 'json',
            '--inline', ' ']
    with pytest.raises(datacraft.SpecException):
        entrypoint.main(args)


def test_wrap_main(tmpdir):
    args = ['test_main.py',
            '-o', str(tmpdir),
            '--format', 'json',
            '--inline', ' ']
    import sys
    sys.argv = args
    # blank spec is an error, which should be visible to the caller of the command
    with pytest.raises(SystemExit) as exc_info:
        entrypoint.wrap_main()
    assert exc_info.value.code == 1


def test_server(tmpdir, mocker):
    mocker.patch('datacraft.server.run', side_effect=ModuleNotFoundError())
    args = ['--format', 'json',
            '--inline', '{A: 1, B: [2, 4, 6], C: 3}',
            '-i', '5', '--server']
    entrypoint.main(args)


def test_var_file_not_there(tmpdir):
    args = ['--format', 'json',
            '--inline', '{ {{ first }}: 1, {{ second }}: [2, 4, 6], {{ third }}: 3}',
            '-i', '5',
            '-o', str(tmpdir),
            '--var-file', '/cant/find/vars.json']
    with pytest.raises(datacraft.SpecException, match='/cant/find/vars.json'):
        entrypoint.main(args)
    assert not os.path.exists(os.path.join(tmpdir, 'generated-0'))


def test_var_file(tmpdir):
    args = ['--format', 'json',
            '--inline', '{ {{ first }}: 1, {{ second }}: [2, 4, 6], {{ third }}: 3}',
            '-i', '5',
            '-o', str(tmpdir),
            '--var-file', os.path.join(test_dir, 'vars.json')]
    entrypoint.main(args)
    assert os.path.exists(os.path.join(tmpdir, 'generated-0'))


def test_var_args(tmpdir):
    args = ['--format', 'json',
            '--inline', '{ {{ first }}: 1, {{ second }}: [2, 4, 6], {{ third }}: 3}',
            '-i', '5',
            '-o', str(tmpdir),
            '--vars', 'first=a', 'second=b', 'third=c']
    entrypoint.main(args)
    assert os.path.exists(os.path.join(tmpdir, 'generated-0'))


def test_parse_template_spec_with_vars(tmpdir):
    args = ['--spec', os.path.join(test_dir, 'templated_spec.json'),
            '--vars', 'pet_count=2',
            '-i', '5',
            '-o', str(tmpdir)]
    entrypoint.main(args)
    assert os.path.exists(os.path.join(tmpdir, 'generated-0'))


def test_parse_not_json_or_yaml(tmpdir):
    args = ['--spec', os.path.join(test_dir, 'not_json_or_yaml.blah'),
            '-i', '5',
            '-o', str(tmpdir)]
    with pytest.raises(datacraft.SpecException):
        entrypoint.main(args)


def test_var_args_not_all_defined(tmpdir):
    args = ['--format', 'json',
            '--inline', '{ {{ first }}: 1, {{ second }}: [2, 4, 6], {{ third }}: 3}',
            '-i', '5',
            '-o', str(tmpdir),
            '--vars', 'first=a', 'third=c']  # missing second
    with pytest.raises(datacraft.SpecException):
        entrypoint.main(args)


def test_var_args_not_all_defined_no_assignment(tmpdir):
    args = ['--format', 'json',
            '--inline', '{ {{ first }}: 1, {{ second }}: [2, 4, 6], {{ third }}: 3}',
            '-i', '5',
            '-o', str(tmpdir),
            '--vars', 'first=a', 'second', 'third=c']  # missing second
    with pytest.raises(datacraft.SpecException):
        entrypoint.main(args)


format_key_tests = [
    ('--type-list', 'type_list.txt'),
    ('--type-help', 'type_help.txt'),
    ('--cast-list', 'cast_list.txt'),
    ('--format-list', 'format_list.txt'),
]


@pytest.mark.parametrize("info_flag,filename", format_key_tests)
def test_write_info_file_created(info_flag, filename, tmpdir):
    args = [info_flag, '-o', str(tmpdir)]
    entrypoint.main(args)
    assert os.path.exists(os.path.join(tmpdir, filename))


def test_type_help_with_filter(tmpdir):
    args = ['--type-help', 'calculate', 'sample', '-o', str(tmpdir)]
    entrypoint.main(args)
    assert os.path.exists(os.path.join(tmpdir, 'type_help.txt'))


def test_wrap_main_success_does_not_exit(mocker, capsys):
    mocker.patch('sys.argv', ['datacraft', '--inline', '{"a": [1]}', '-i', '1', '-f', 'json', '-x', '-l', 'off'])
    entrypoint.wrap_main()
    assert json.loads(capsys.readouterr().out) == [{"a": 1}]


@pytest.mark.parametrize("args", [
    ['--spec', '/no/such/spec.json'],
    ['--inline', '{"a": {"type": "not_a_real_type"}}'],
    ['--inline', '{"a": [1]}', '--var-file', '/no/such/vars.json'],
    ['--inline', '{"a": [1]}', '--defaults', '/no/such/defaults.json'],
])
def test_wrap_main_exits_non_zero_on_error(args, mocker):
    mocker.patch('sys.argv', ['datacraft', '-i', '1', '-l', 'off'] + args)
    with pytest.raises(SystemExit) as exc_info:
        entrypoint.wrap_main()
    assert exc_info.value.code == 1


def test_module_entry_point_exits_non_zero_without_traceback():
    import subprocess
    import sys
    repo_root = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
    result = subprocess.run([sys.executable, '-m', 'datacraft', '--spec', '/no/such/spec.json', '-i', '1'],
                            cwd=repo_root, capture_output=True, text=True)
    assert result.returncode == 1
    assert 'Traceback' not in result.stderr
    assert '/no/such/spec.json' in result.stderr


def test_records_are_formatted_once(capsys):
    calls = []

    @datacraft.registry.formats('counted-for-test')
    def _counted(record):
        calls.append(record)
        return str(record)

    entrypoint.main(['--inline', '{"a": [1, 2, 3]}', '-i', '3', '-f', 'counted-for-test', '-x', '-r', '1'])
    assert len(calls) == 3
    assert capsys.readouterr().out.splitlines() == ["{'a': 1}", "{'a': 2}", "{'a': 3}"]


def test_generated_records_are_written_when_later_iteration_fails(capsys):
    class _FailsOnThird(datacraft.ValueSupplierInterface):
        def next(self, iteration):
            if iteration == 2:
                raise datacraft.SupplierException('boom')
            return iteration

    @datacraft.registry.types('boom-test')
    def _fails_on_third(_, __):
        return _FailsOnThird()

    with pytest.raises(datacraft.SupplierException):
        entrypoint.main(['--inline', '{"a": {"type": "boom-test"}}', '-i', '5', '-f', 'json', '-x'])
    assert json.loads(capsys.readouterr().out) == [{"a": 0}, {"a": 1}]


@pytest.mark.parametrize("format_args,expected", [
    (['-f', 'csv'], '1\n'),
    (['-t', os.path.join(test_dir, 'template.jinja')], None),
])
def test_line_oriented_output_to_stdout_is_streamed(format_args, expected, capsys):
    from datacraft import cli
    args = cli.parseargs(['--inline', '{"a": [1, 2, 3]}', '-i', '3', '-x'] + format_args)
    generator = cli.process_args(args)
    next(generator)
    # first record is written before the remaining ones are generated
    first = capsys.readouterr().out
    assert first != ''
    if expected:
        assert first == expected
    list(generator)
    assert capsys.readouterr().out.count('\n') >= 2
