from datetime import datetime
import hashlib
from pathlib import Path
import shutil
import tempfile


def digest(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(chunk)
    return result.digest()


def copy_results(sources, expected, result_dir):
    result_dir.mkdir(parents=True, exist_ok=True)
    sources = set(sources)
    archive = result_dir / 'archive' / datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    copied = []
    for source in expected:
        target = result_dir / source.name
        available = source in sources and source.is_file() and source.stat().st_size > 0
        if target.exists() and (not available or digest(target) != digest(source)):
            archive.mkdir(parents=True, exist_ok=True)
            target.replace(archive / target.name)
        if not available:
            continue
        if not target.exists():
            with tempfile.NamedTemporaryFile(dir=result_dir, suffix='.tmp', delete=False) as stream:
                temporary = Path(stream.name)
            try:
                shutil.copy2(source, temporary)
                temporary.replace(target)
            finally:
                temporary.unlink(missing_ok=True)
        copied.append(target)
    return copied
