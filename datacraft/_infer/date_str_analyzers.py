"""Looks for common date strings"""
import datetime
import re
from typing import Any, Dict, Generator, List

import datacraft
from datacraft import RefsAggregator, ValueListAnalyzer
from .regex_str_analyzers import RegexStringAnalyzer

# Regular expression patterns for the date formats
DATE_PATTERN = re.compile(r'^\d{2}-\d{2}-\d{4}$')
DATE_ISO_PATTERN = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$')
DATE_ISO_MS_PATTERN = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}$')
DATE_ISO_US_PATTERN = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}$')

KEY_TO_PATTERN = {
    "date": DATE_PATTERN,
    "date.iso": DATE_ISO_PATTERN,
    "date.iso.ms": DATE_ISO_MS_PATTERN,
    "date.iso.us": DATE_ISO_US_PATTERN
}

# format of the date type when none is specified
_DATE_FORMAT = '%d-%m-%Y'


def _parse(value: str):
    """ parses the value as one of the known date formats, None if it has the shape of a date but is not one """
    try:
        if DATE_PATTERN.match(value):
            return datetime.datetime.strptime(value, _DATE_FORMAT)
        return datetime.datetime.fromisoformat(value)
    except ValueError:
        return None


class DateAnalyzer(RegexStringAnalyzer):
    """ Regex based analyzer that also verifies the values are real dates """

    def compatibility_score(self, values: Generator[str, None, None]) -> float:
        values_list = list(values)
        if super().compatibility_score(v for v in values_list) == ValueListAnalyzer.NOT_COMPATIBLE:
            return ValueListAnalyzer.NOT_COMPATIBLE
        if any(_parse(value) is None for value in values_list):
            return ValueListAnalyzer.NOT_COMPATIBLE
        return ValueListAnalyzer.TOTALLY_COMPATIBLE

    def generate_spec(self, name: str, values: List[Any], refs: RefsAggregator, **kwargs) -> Dict[str, Any]:
        result = super().generate_spec(name, values, refs, **kwargs)
        if result.get('type') == 'date':
            # keep the range of dates that was observed, default is dates around today
            dates = sorted(set(_parse(value) for value in values))
            if len(dates) > 1:
                result['config'] = {
                    'start': dates[0].strftime(_DATE_FORMAT),
                    'end': dates[-1].strftime(_DATE_FORMAT)
                }
        return result


@datacraft.registry.analyzers('date')
def _date_analyzer() -> datacraft.ValueListAnalyzer:
    return DateAnalyzer(KEY_TO_PATTERN)
