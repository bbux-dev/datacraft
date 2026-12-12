"""Main function for cli datacraft inference"""
import argparse
import json
import logging
import os
import sys

import datacraft.infer

_log = logging.getLogger(__name__)
_LOG_LEVELS = [
    "critical",
    "fatal",
    "error",
    "warning",
    "warn",
    "info",
    "debug",
    "off",
    "stop",
    "disable"
]


def process_files(filepaths, filetype, args):
    if filetype == "json":
        # a single file that was asked for must be valid, invalid files in a directory are skipped
        records = combine_json_records(filepaths, skip_invalid=bool(args.json_dir))
        return datacraft.infer.from_examples(records,
                                             limit=args.limit,
                                             limit_weighted=args.limit_weighted,
                                             duplication_threshold=args.duplication_threshold)
    elif filetype == "csv":
        results = {}
        for filepath in filepaths:
            result = datacraft.infer.csv_to_spec(filepath,
                                                 limit=args.limit,
                                                 limit_weighted=args.limit_weighted,
                                                 duplication_threshold=args.duplication_threshold)
            if result is None:
                raise ValueError(f'Unable to infer spec from {filepath}')
            duplicates = sorted(key for key in result if key in results and key != 'refs')
            if duplicates:
                _log.warning('Fields %s are in more than one csv file, using the ones from %s',
                             ', '.join(duplicates), filepath)
            results.update(result)
        return results
    else:
        raise ValueError(f"Unsupported file type: {filetype}")


def wrap_main():
    """wraps main with try except, exits with non zero status on error """
    try:
        main(sys.argv[1:])
    except Exception as exc:
        _log.error(str(exc))
        sys.exit(1)


def main(argv):
    """Runs the tool """
    parser = argparse.ArgumentParser(description="Infer Data Spec from given CSV or JSON sample data.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--csv', help='Path to CSV file', type=str)
    group.add_argument('--json', help='Path to JSON file', type=str)
    group.add_argument('--csv-dir', type=str,
                       help='Directory path containing CSV files, only .csv files are used. The fields from all of '
                            'the files are combined into a single spec')
    group.add_argument('--json-dir', type=str,
                       help='Directory path containing JSON files, only .json and .jsonl files are used')
    group.add_argument('--csv-select', help='Path to CSV file, infers a csv-select spec from file', type=str)
    parser.add_argument('--output', help='Output file to write results', type=str)
    parser.add_argument('--limit', dest='limit', type=int, default=0,
                        help='Max size of lists or weighted values to populate when unable to infer a more specific '
                             'type from data')
    parser.add_argument('--limit-weighted', dest='limit_weighted', action='store_true',
                        help='If weighted values are to be created, take top limit weights')
    parser.add_argument("-dt", "--duplication-threshold", dest='duplication_threshold',
                        type=valid_range,
                        default=0.2,
                        help="Duplication ratio above which the lists of values are considered significantly "
                             "duplicated. Value should be between 0 and 1 (inclusive). Measures the ratio of unique "
                             "items to total items")
    parser.add_argument('-l', '--log-level', dest='log_level', default="info", choices=_LOG_LEVELS,
                        help='Logging level verbosity, default is info')
    args = parser.parse_args(argv)

    files_to_process = []
    filetype = None

    _configure_logging(args.log_level)
    if args.csv_select:
        write_results(args, generate_csv_select(args))
        return
    elif args.csv:
        _log.info("Processing %s...", args.csv)
        files_to_process.append(args.csv)
        filetype = 'csv'
    elif args.json:
        _log.info("Processing %s...", args.json)
        files_to_process.append(args.json)
        filetype = 'json'
    elif args.csv_dir:
        _log.info("Processing CSVs from %s...", args.csv_dir)
        files_to_process = _files_with_extension(args.csv_dir, ('.csv',))
        filetype = 'csv'
    elif args.json_dir:
        _log.info("Processing JSONs from %s...", args.json_dir)
        files_to_process = _files_with_extension(args.json_dir, ('.json', '.jsonl'))
        filetype = 'json'

    results = process_files(files_to_process, filetype, args)
    write_results(args, results)


def _files_with_extension(directory, extensions):
    """ sorted paths of the files in the directory with one of the extensions """
    return [os.path.join(directory, filename) for filename in sorted(os.listdir(directory))
            if filename.lower().endswith(extensions)]


def generate_csv_select(args):
    return datacraft.infer.infer_csv_select(args.csv_select)


def write_results(args, results):
    if args.output:
        with open(args.output, 'w') as outfile:
            json.dump(results, outfile, indent=4)
    else:
        print(json.dumps(results, indent=4))


def valid_range(arg):
    try:
        value = float(arg)
    except ValueError:
        raise argparse.ArgumentTypeError(f"Invalid float value: {arg}")
    if 0 <= value <= 1:
        return value
    else:
        raise argparse.ArgumentTypeError(f"Value {arg} is out of range [0, 1]")


def _configure_logging(loglevel):
    if str(loglevel).lower() in ['off', 'stop', 'disable']:
        logging.disable(logging.CRITICAL)
    else:
        numeric_level = getattr(logging, loglevel.upper(), None)
        if not isinstance(numeric_level, int):
            raise ValueError(f'Invalid log level: {loglevel}')
        logging.basicConfig(
            format='%(levelname)s [%(asctime)s] %(message)s',
            level=numeric_level,
            datefmt='%d-%b-%Y %I:%M:%S %p'
        )


def combine_json_records(file_paths, skip_invalid=True):
    combined_records = []

    # List all files in the directory
    for file_name in file_paths:
        with open(file_name, 'r') as fp:
            content = fp.read()
        try:
            data = json.loads(content)
        except ValueError as err:
            # may be JSON lines, one record per line
            try:
                data = [json.loads(line) for line in content.splitlines() if line.strip() != '']
            except ValueError:
                if skip_invalid:
                    _log.warning("%s contains invalid JSON: %s.", file_name, err)
                    continue
                raise ValueError(f'{file_name} contains invalid JSON: {err}') from err
        if len(data) == 0:
            _log.warning(f"{file_name} contains empty data.")
            continue
        if isinstance(data, list):
            combined_records.extend(data)
        elif isinstance(data, dict):  # Assuming that individual records are dictionaries
            combined_records.append(data)
        else:
            _log.warning(f"{file_name} contains neither a list nor a dictionary and was skipped.")
    return combined_records


if __name__ == "__main__":
    wrap_main()
