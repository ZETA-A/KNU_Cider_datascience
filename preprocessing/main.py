import argparse
from pathlib import Path
import sys

from functions.pipelines import PIPELINES
from functions.run_preprocessing import run_preprocessing
from functions.copy_results import copy_results

BASE_DIR = Path(__file__).resolve().parent
RESULT_DIR = BASE_DIR / 'result'


def main():
    parser = argparse.ArgumentParser(description='기존 결과를 복사하고, 결과가 없으면 원본으로 전처리합니다.')
    parser.add_argument('modules', nargs='*', help='실행할 폴더명. 생략하면 전체 실행')
    args = parser.parse_args()
    unknown = set(args.modules) - PIPELINES.keys()
    if unknown:
        parser.error(f"알 수 없는 폴더: {', '.join(sorted(unknown))}")
    selected = set(args.modules) if args.modules else set(PIPELINES)
    if any(PIPELINES[name]['needs_codes'] for name in selected):
        selected.add('region_code')
    summary = []
    for name, config in PIPELINES.items():
        if name not in selected:
            continue
        folder = BASE_DIR / name
        outputs = [folder / 'data' / 'processed' / filename for filename in config['outputs']]
        existing = [path for path in outputs if path.is_file() and path.stat().st_size > 0]
        try:
            status, reason = process_module(folder, config, outputs, existing)
        except (OSError, ValueError) as error:
            status, reason = '실패', f'{type(error).__name__}: {error}'
        summary.append((name, status, reason))
        print(f'[{status}] {name}: {reason}', flush=True)
    print('\n처리 결과')
    for name, status, reason in summary:
        print(f'{name}: {status} ({reason})')
    copied_count = sum(len([f for f in PIPELINES[name]['outputs'] if (RESULT_DIR / f).is_file()])
                       for name in selected)
    print(f'결과 폴더: {RESULT_DIR} / CSV {copied_count}개')
    return int(any(status in {'실패', '누락'} for _, status, _ in summary))


def process_module(folder, config, outputs, existing):
    copied = copy_results(existing, outputs, RESULT_DIR)
    if len(existing) == len(outputs):
        status, reason = '복사', f'{len(copied)}개'
    else:
        status, reason = run_preprocessing(folder, config, BASE_DIR)
        if status == '실행':
            copied = copy_results(outputs, outputs, RESULT_DIR)
            status, reason = '전처리', f'{len(copied)}개'
        elif copied:
            reason += f' / 기존 결과 {len(copied)}개 복사'
    return status, reason


if __name__ == '__main__':
    sys.exit(main())
