import os
import subprocess
import sys

from functions.environment import hide_keys, read_environment


def run_preprocessing(folder, config, base_dir):
    if config['script'] is None:
        return '누락', '결과 CSV 없음. 해당 폴더의 수집 코드를 별도로 실행하세요.'
    if config['needs_codes']:
        code_dir = base_dir / 'region_code' / 'data' / 'processed'
        if any(not (code_dir / name).is_file() for name in ['region_codes.csv', 'region_crosswalk.csv']):
            return '누락', '공통 지역 코드 없음'
    raw_dir = folder / ('raw' if folder.name == 'business_establishments' else 'data/raw')
    if not raw_dir.exists() or not any(path.is_file() and 'archive' not in path.relative_to(raw_dir).parts for path in raw_dir.rglob('*')):
        return '누락', f'원본 없음: {raw_dir.relative_to(base_dir)}'
    script = folder / 'src' / config['script']
    if not script.is_file():
        return '실패', f'실행 파일 없음: {config["script"]}'
    print(f'[실행] {folder.name}', flush=True)
    environment = os.environ.copy()
    keys = read_environment(base_dir / '.env')
    environment.update(keys)
    environment['PYTHONPATH'] = str(base_dir.parent) + os.pathsep + environment.get('PYTHONPATH', '')
    environment['PREPROCESSING_OFFLINE'] = '1'
    with subprocess.Popen([sys.executable, '-u', str(script)], cwd=base_dir.parent,
                          env=environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, errors='replace') as process:
        last_line = ''
        for line in process.stdout:
            line = hide_keys(line, keys)
            last_line = line.strip() or last_line
            if line.startswith(('[LOAD]', '[CHECK]', '[SAVE]')):
                print(line.rstrip(), flush=True)
        code = process.wait()
    if code:
        if 'ModuleNotFoundError' in last_line:
            return '실패', f'종속성 누락. {folder.name}/requirements.txt 확인'
        if any(text in last_line for text in ['FileNotFoundError', '원본', 'No such file']):
            return '누락', '필요한 원본·참조 파일 없음'
        return '실패', last_line[:400] or f'종료 코드 {code}'
    missing = [name for name in config['outputs'] if not (folder / 'data' / 'processed' / name).is_file()
               or (folder / 'data' / 'processed' / name).stat().st_size == 0]
    if missing:
        return '실패', f'최종 CSV 미생성: {", ".join(missing)}'
    return '실행', ''
