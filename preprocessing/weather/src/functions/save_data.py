from datetime import datetime


def save_data(frame, path, raw_dir):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    frame.to_csv(temporary, index=False, encoding='utf-8-sig')
    if path.exists():
        archive = raw_dir / 'archive' / datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        archive.mkdir(parents=True, exist_ok=True)
        path.rename(archive / path.name)
    temporary.replace(path)
    print(f'[SAVE] {path.name} {frame.shape}')
