from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import RobustScaler, StandardScaler


@dataclass
class Analysis:
    values: pd.DataFrame
    matrix: pd.DataFrame
    labels: pd.Series
    points: pd.DataFrame
    excluded: pd.Series
    imputed: pd.DataFrame
    removed: list
    scores: dict
    loadings: pd.DataFrame


def run_analysis(values, catalog, weights, missing='제외', scaling='표준화',
                 algorithm='K-means', k=4, eps=1.0, min_samples=5,
                 projection='PCA', perplexity=25, seed=42):
    active = [column for column in values if weights.get(catalog[column]['group'], 1) > 0]
    if not active:
        raise ValueError('가중치가 0보다 큰 지표를 선택하세요.')
    selected = values[active].replace([np.inf, -np.inf], np.nan).copy()
    removed = selected.columns[selected.nunique().le(1)].tolist()
    selected = selected.drop(columns=removed)
    if selected.empty:
        raise ValueError('선택한 지표에서 관측된 값이 없습니다.')
    keep = selected.notna().all(axis=1) if missing == '제외' else selected.notna().any(axis=1)
    excluded = pd.Series({
        code: ', '.join(catalog[column]['label'] for column in selected.columns if pd.isna(row[column]))
        for code, row in selected.loc[~keep].iterrows()
    }, name='누락 지표', dtype=str)
    included = selected.loc[keep].copy()
    if len(included) < 3:
        raise ValueError(f'분석 가능한 지역이 {len(included)}개입니다. 지표나 결측 처리 방식을 바꾸세요.')
    imputed = included.isna()
    filled = included.fillna(included.median()) if missing != '제외' else included
    constant = filled.columns[filled.nunique().le(1)].tolist()
    removed += constant
    filled = filled.drop(columns=constant)
    if filled.shape[1] < 2:
        raise ValueError('변동이 있는 지표가 2개 이상 필요합니다.')
    scaler = StandardScaler() if scaling == '표준화' else RobustScaler()
    matrix = pd.DataFrame(scaler.fit_transform(filled), index=filled.index, columns=filled.columns)
    for group in {catalog[column]['group'] for column in matrix}:
        columns = [column for column in matrix if catalog[column]['group'] == group]
        energy = matrix[columns].var(ddof=0).sum()
        matrix[columns] *= np.sqrt(weights.get(group, 1) / energy) if energy > 0 else 0
    if algorithm == 'K-means':
        distinct = len(matrix.drop_duplicates())
        if not 2 <= k < len(matrix) or k > distinct:
            raise ValueError(f'K는 2 이상, 분석 지역 수 미만이며 서로 다른 관측치 수({distinct}) 이하여야 합니다.')
        model = KMeans(n_clusters=k, random_state=seed, n_init=20)
    else:
        if eps <= 0 or min_samples < 2:
            raise ValueError('DBSCAN 반경은 양수, 최소 이웃 수는 2 이상이어야 합니다.')
        model = DBSCAN(eps=eps, min_samples=min_samples)
    labels = pd.Series(model.fit_predict(matrix), index=matrix.index, name='cluster')
    clustered = labels.ge(0)
    groups = labels[clustered].nunique()
    score = None
    if 2 <= groups < int(clustered.sum()):
        score = float(silhouette_score(matrix.loc[clustered], labels[clustered]))
    pca = PCA(n_components=2, random_state=seed).fit(matrix)
    if projection == 'PCA':
        coordinates = pca.transform(matrix)
    else:
        if not 1 <= perplexity < len(matrix):
            raise ValueError('t-SNE perplexity는 1 이상, 분석 지역 수 미만이어야 합니다.')
        coordinates = TSNE(n_components=2, perplexity=perplexity, random_state=seed,
                           init='pca', learning_rate='auto').fit_transform(matrix)
    points = pd.DataFrame(coordinates, index=matrix.index, columns=['x', 'y'])
    loadings = pd.DataFrame(pca.components_.T, index=matrix.columns, columns=['PC1', 'PC2'])
    return Analysis(included[matrix.columns], matrix, labels, points, excluded, imputed[matrix.columns], removed,
                    {'silhouette': score, 'clusters': int(groups), 'noise': int(labels.eq(-1).sum()),
                     'pca_variance': pca.explained_variance_ratio_.tolist()}, loadings)
