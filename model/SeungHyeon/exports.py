import hashlib
import io
import json
import zipfile
from datetime import datetime, timezone
from importlib.metadata import version

from data import ROOT, input_paths


def export_bundle(result, frame, catalog, settings, source):
    output = frame[['province','region']].copy()
    output['cluster'] = result.labels
    output['included'] = output.index.isin(result.labels.index)
    output['excluded_reason'] = result.excluded
    output = output.join(result.points)
    output['imputed_cells'] = result.imputed.sum(axis=1)
    hashes={str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest() for path in input_paths() if path.exists()}
    metadata = dict(settings, input_sha256=hashes, created_at=datetime.now(timezone.utc).isoformat(),
                    source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                    scores=result.scores, removed_columns=result.removed,
                    versions={name:version(name) for name in ['pandas','numpy','scikit-learn','streamlit','plotly']})
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as archive:
        for name, data in {'regions':output,'observed_values':result.values,
                           'weighted_matrix':result.matrix,'imputed_cells':result.imputed,
                           'pca_loadings':result.loadings}.items():
            archive.writestr(name+'.csv',data.to_csv(encoding='utf-8-sig').encode('utf-8-sig'))
        archive.writestr('settings.json',json.dumps(metadata,ensure_ascii=False,indent=2,allow_nan=False))
        archive.writestr('catalog.json',json.dumps(catalog,ensure_ascii=False,indent=2))
    return buffer.getvalue()
