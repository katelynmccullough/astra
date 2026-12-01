"""Run the fixed report extraction from the repository root or any directory."""
import argparse
import getpass
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.intelligence import (DEFAULT_MODELS, ExtractionError, extract_live,
                                 load_cached, load_reports, save_result)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--cached', action='store_true', help='Explicitly reuse a prior Gemini result; no network call.')
    parser.add_argument('--model', help='Override primary Gemini model ID.')
    args = parser.parse_args()
    path = ROOT / 'data' / 'milton_extraction.json'
    try:
        reports = load_reports(ROOT / 'data' / 'milton_reports.json')
        if args.cached:
            result = load_cached(path, reports)
        else:
            key = os.getenv('GEMINI_API_KEY') or getpass.getpass('Gemini API key (hidden; not saved): ').strip()
            models = (args.model, *DEFAULT_MODELS) if args.model else DEFAULT_MODELS
            print(f'Analyzing {len(reports)} historical reports with Gemini...', flush=True)
            result = extract_live(reports, key, models)
            save_result(path, result)
        print(f"\nMode: {result['mode']} | Model: {result['model']} | Generated: {result['generated_utc']}")
        print(f"Evidence checks passed: {len(result['findings'])}; rejected: {len(result['rejected'])}")
        for item in result['findings']:
            print(f"\n{item['id']} | {item['location']} | {item['hazard']} | {item['source_id']}")
            print('Observation:', item['observation'])
            print('Assessment:', item['assessment'])
            print('Evidence:', item['evidence'])
        for item in result['rejected']:
            print(f"Rejected finding {item['index']}: {item['reason']}")
        print('\nAll findings require human review; no plan has been generated.')
        print('Saved result:' if not args.cached else 'Read cached result:', path)
    except (OSError, ValueError, ExtractionError) as exc:
        print(f'Extraction stopped: {exc}', file=sys.stderr)
        print('No new result saved. If a previous successful run exists, use --cached explicitly.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
