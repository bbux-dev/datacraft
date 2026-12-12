import argparse
import os
import pytest
from datacraft._infer import __main__ as entrypoint

test_dir = f'{os.path.dirname(os.path.realpath(__file__))}/data'


# Test with no arguments
def test_no_args():
    with pytest.raises(SystemExit):  # Assuming the program exits with no args
        entrypoint.main([])


# Test CSV input
def test_csv_input():
    csv_file = os.path.join(test_dir, 'test.csv')
    entrypoint.main(['--csv', csv_file])


# Test JSON input
def test_json_input():
    json_file = os.path.join(test_dir, 'to_infer_from.json')
    entrypoint.main(['--json', json_file])


# Test CSV directory input
def test_csv_dir_input():
    csv_dir = os.path.join(test_dir, 'csvs')
    entrypoint.main(['--csv-dir', csv_dir])


# Test JSON directory input
def test_json_dir_input():
    json_dir = os.path.join(test_dir, 'jsons')
    entrypoint.main(['--json-dir', json_dir])


# Test output file
def test_output_file(tmpdir):
    output_file = os.path.join(tmpdir, 'output.txt')
    csv_file = os.path.join(test_dir, 'test.csv')
    entrypoint.main(['--csv', csv_file, '--output', output_file])

    assert os.path.exists(output_file)


# Test limit option
def test_limit_option():
    csv_file = os.path.join(test_dir, 'test.csv')
    entrypoint.main(['--csv', csv_file, '--limit', '10'])


# Test duplication threshold
def test_duplication_threshold():
    csv_file = os.path.join(test_dir, 'test.csv')
    entrypoint.main(['--csv', csv_file, '-dt', '0.5'])


@pytest.mark.parametrize('threshold', [1.5, "foo"])
def test_invalid_duplication_thresholds(threshold):
    with pytest.raises(argparse.ArgumentTypeError):
        entrypoint.valid_range(threshold)


# Test log level
def test_log_level():
    csv_file = os.path.join(test_dir, 'test.csv')
    entrypoint.main(['--csv', csv_file, '-l', 'debug'])


def test_wrap_main_exits_non_zero_on_error(mocker):
    mocker.patch('sys.argv', ['infer-spec', '--csv', '/no/such/file.csv', '-l', 'off'])
    with pytest.raises(SystemExit) as exc_info:
        entrypoint.wrap_main()
    assert exc_info.value.code == 1


def test_json_lines_input(tmpdir, capsys):
    import json
    path = tmpdir.join('records.jsonl')
    path.write('{"a": 1}\n{"a": 5}\n\n')
    entrypoint.main(['--json', str(path), '-l', 'off'])
    assert json.loads(capsys.readouterr().out) == {"a": {"type": "rand_int_range", "data": [1, 5]}}


def test_invalid_json_file_is_an_error(tmpdir):
    path = tmpdir.join('bad.json')
    path.write('{"a": ')
    with pytest.raises(ValueError, match='bad.json'):
        entrypoint.main(['--json', str(path), '-l', 'off'])


def test_dirs_only_use_files_with_matching_extension(tmpdir, capsys):
    import json
    tmpdir.join('a.csv').write('id,name\n1,a\n2,b\n')
    tmpdir.join('notes.txt').write('this is not, a csv file\n"unbalanced')
    tmpdir.join('b.json').write('[{"other": 1}]')
    entrypoint.main(['--csv-dir', str(tmpdir), '-l', 'off'])
    assert set(json.loads(capsys.readouterr().out)) == {"id", "name"}
    entrypoint.main(['--json-dir', str(tmpdir), '-l', 'off'])
    assert set(json.loads(capsys.readouterr().out)) == {"other"}


def test_csv_dir_warns_when_files_share_column_names(tmpdir, caplog):
    tmpdir.join('a.csv').write('id,name\n1,a\n2,b\n')
    tmpdir.join('b.csv').write('id,city\n10,x\n20,y\n')
    import logging
    logging.disable(logging.NOTSET)
    with caplog.at_level(logging.WARNING):
        entrypoint.main(['--csv-dir', str(tmpdir), '--output', str(tmpdir.join('out.json'))])
    assert any('id' in record.getMessage() and 'more than one' in record.getMessage() for record in caplog.records)
