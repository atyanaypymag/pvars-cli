'''Command line interface for pvars.'''

import argparse
import json
import sys
from pathlib import Path

from .scanner import scan_paths, summarize


def expand_inputs(patterns: list[str]) -> list[Path]:
    files: list[Path] = []
    seen: set[Path] = set()
    for pattern in patterns:
        path = Path(pattern)
        matches: list[Path]
        if any(ch in pattern for ch in '*?['):
            matches = sorted(path.parent.glob(path.name))
        elif path.is_dir():
            matches = sorted(path.glob('*.md'))
        else:
            matches = [path]
        for match in matches:
            if match.is_file() and match not in seen:
                seen.add(match)
                files.append(match)
    return files


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='pvars',
        description='Extract declared prompt variables and report unused names.',
    )
    parser.add_argument('paths', nargs='+', help='Prompt files, directories, or globs')
    parser.add_argument(
        '--strict',
        action='store_true',
        help='Exit with status 1 when unused, unknown, or invalid names are found',
    )
    parser.add_argument(
        '--json',
        action='store_true',
        help='Print the full scan report as JSON',
    )
    parser.add_argument(
        '--quiet',
        action='store_true',
        help='Suppress the human-readable report',
    )
    return parser


def _format_list(values: list[str]) -> str:
    return ', '.join(values) if values else '-'


def print_report(summary: dict[str, object]) -> None:
    for result in summary['files']:
        declared = _format_list(result['declared'])
        referenced = _format_list(result['referenced'])
        print(result['path'])
        print(f'  declared:   {declared}')
        print(f'  referenced: {referenced}')
        unused = _format_list(result['unused'])
        unknown = _format_list(result['unknown'])
        invalid = _format_list(result['invalid'])
        if result['unused']:
            print(f'  unused:     {unused}')
        if result['unknown']:
            print(f'  unknown:    {unknown}')
        if result['invalid']:
            print(f'  invalid:    {invalid}')
    file_count = len(summary['files'])
    unused_count = len(summary['unused'])
    unknown_count = len(summary['unknown'])
    invalid_count = len(summary['invalid'])
    print(
        f'summary: {file_count} file(s), '
        f'{unused_count} unused, '
        f'{unknown_count} unknown, '
        f'{invalid_count} invalid'
    )


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    files = expand_inputs(args.paths)
    if not files:
        print('pvars: no prompt files matched', file=sys.stderr)
        return 2
    summary = summarize(scan_paths(files))
    if args.json:
        print(json.dumps(summary, indent=2, sort_keys=True))
    elif not args.quiet:
        print_report(summary)
    if args.strict and not summary['ok']:
        return 1
    return 0
