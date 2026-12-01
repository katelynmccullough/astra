"""Offline by default. Use --live once to create a separate v2 cache."""
import argparse
import getpass
import json
import os
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.intelligence import load_reports, save_result, ExtractionError
from engine.intelligence_v2 import extract_live_v2, load_cached_v2


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--live', action='store_true', help='Allow one Gemini request; refuse to overwrite a successful cache.')
    parser.add_argument('--cached', action='store_true', help='Replay the saved result without API access (default).')
    args = parser.parse_args()
    if args.live and args.cached:
        parser.error('Choose either --live or --cached.')
    path = ROOT / 'data' / 'milton_extraction_v2.json'
    try:
        reports = load_reports(ROOT / 'data' / 'milton_reports.json')
        if args.live:
            if path.exists():
                raise ValueError('v2 cache already exists. Use --cached; no API call made.')
            key = os.getenv('GEMINI_API_KEY') or getpass.getpass('Gemini API key (hidden; not saved): ').strip()
            print('Analyzing all five reports in ONE API request (no automatic retries)...', flush=True)
            result = extract_live_v2(reports, key)
            save_result(path, result)
        else:
            if not path.exists():
                raise ValueError('No v2 cache yet. Run once with --live.')
            result = load_cached_v2(path, reports)
        print(f"\nMode: {result['mode']} | Model: {result['model']} | Generated: {result['generated_utc']}")
        print(f"Evidence checks passed: {len(result['findings'])}; rejected: {len(result['rejected'])}")
        for row in result['report_audit']:
            print(f"{row['source_id']}: {row['accepted']} accepted / {row['rejected']} rejected | {row['model_note']}")
        for row in result['findings']:
            print(f"\n{row['id']} | {row['location']} | {row['hazard']} | {row['source_id']}\nObservation: {row['observation']}\nAssessment: {row['assessment']}\nEvidence: {row['evidence']}")
        for row in result['rejected']:
            print(f"Rejected {row['source_id']} finding {row['index']}: {row['reason']}")
        print('\nProvider token usage (original live call):', json.dumps(result['usage']))
        print('All findings require review and geographic resolution; repeated observations are not separate missions.')
        print('Result file:', path)
    except (OSError, ValueError, ExtractionError) as exc:
        print(f'Extraction stopped: {exc}', file=sys.stderr)
        print('Original v1 result is unchanged.', file=sys.stderr)
        return 1
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
