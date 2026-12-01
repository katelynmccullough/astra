"""Preview free; explicit one-request live mode; replay cache free."""
import argparse
import getpass
import json
import os
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from engine.intelligence import load_reports,save_result,ExtractionError
from engine.intelligence_v3 import candidate_passages,extract_live_v3,load_cached_v3


def main():
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--preview',action='store_true')
    mode.add_argument('--live',action='store_true')
    mode.add_argument('--cached',action='store_true')
    args=parser.parse_args()
    path=ROOT/'data'/'milton_extraction_v3.json'
    try:
        reports=load_reports(ROOT/'data'/'milton_reports.json')
        if args.preview or not (args.live or args.cached):
            passages=candidate_passages(reports)
            for p in passages: print(f"\n[{p['passage_id']}] {p['text']}")
            print(f'\n{len(passages)} candidate passages. No API request made.')
            return 0
        if args.live:
            if path.exists(): raise ValueError('V3 cache exists. Use --cached. No API call made.')
            key=os.getenv('GEMINI_API_KEY') or getpass.getpass('Gemini API key (hidden; not saved): ').strip()
            print('Classifying candidate evidence in ONE request; no automatic retries...',flush=True)
            result=extract_live_v3(reports,key); save_result(path,result)
        else:
            result=load_cached_v3(path,reports)
        print(f"\nMode: {result['mode']} | Model: {result['model']}")
        print(f"Passages accounted for: {len(result['passage_audit'])}/{result['candidate_count']}")
        print(f"Findings with source/location checks passed: {len(result['findings'])}; rejected: {len(result['rejected'])}")
        for report in reports:
            rid=report['id']; rows=[f for f in result['findings'] if f['source_id']==rid]
            print(f'{rid}: {len(rows)} findings')
        for f in result['findings']:
            print(f"\n{f['id']} | {f['location']} | {f['hazard']} | {f['source_id']}\nObservation: {f['observation']}\nPassage: {f['passage_id']}")
        if result['missing_passages']: print('Unclassified passages (NOT negative findings):',', '.join(result['missing_passages']))
        for row in result['rejected']: print(f"Rejected {row['passage_id']}: {row['reason']}")
        print('\nProvider token usage (original live call):',json.dumps(result['usage']))
        print('All findings require semantic, duplicate and geographic review. No assignments made.')
        print('Result file:',path)
    except (OSError,ValueError,ExtractionError,KeyboardInterrupt) as exc:
        print(f'Extraction stopped: {exc}. Earlier caches unchanged.',file=sys.stderr); return 1
    return 0

if __name__=='__main__': raise SystemExit(main())
