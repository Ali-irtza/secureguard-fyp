"""Scan a local C/C++ file without accounts, API keys, or network calls."""
import argparse
import sys
from pathlib import Path
from app.services.model_scanner.static_analyzer import analyze_file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    args = parser.parse_args()
    if args.file.suffix.lower() not in {'.c', '.h', '.cpp', '.cc', '.cxx', '.hpp', '.hxx'}:
        parser.error('Choose a C or C++ source file.')
    try:
        if args.file.stat().st_size > 5 * 1024 * 1024:
            parser.error('File exceeds the 5 MiB limit.')
        if not args.file.read_text(encoding='utf-8').strip():
            parser.error('Source file is empty.')
        result = analyze_file(str(args.file))
    except (OSError, ValueError, RuntimeError) as exc:
        print(f'Analysis incomplete: {exc}', file=sys.stderr)
        return 2
    print(result)
    print('\nStatic findings require review. No findings does not guarantee secure code.')
    return 1 if result.startswith('finding_') else 0


if __name__ == '__main__':
    raise SystemExit(main())
