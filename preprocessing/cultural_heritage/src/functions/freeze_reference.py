import hashlib
import json


def freeze_reference(code_dir, raw_dir):
    sources = {
        'regions': code_dir / 'processed' / 'region_codes.csv',
        'crosswalk': code_dir / 'processed' / 'region_crosswalk.csv',
        'legal': code_dir / 'raw' / 'legal_region_codes.txt',
    }
    directory = raw_dir / 'reference'
    directory.mkdir(exist_ok=True)
    paths, metadata = {}, {}
    for name, source in sources.items():
        target = directory / source.name
        if not target.exists():
            target.write_bytes(source.read_bytes())
        paths[name] = target
        metadata[name] = dict(source=str(source), sha256=hashlib.sha256(target.read_bytes()).hexdigest())
    (directory / 'sources.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2))
    return paths
