import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

COLORS = px.colors.qualitative.Safe


def cluster_name(value):
    return '군집 없음 · 노이즈' if value == -1 else f'군집 {value + 1}'


def scatter(result, frame, projection):
    points = result.points.join(frame[['지역명']])
    points['지역코드'] = points.index
    points['군집'] = result.labels.map(cluster_name)
    palette = {cluster_name(i): COLORS[i % len(COLORS)] for i in sorted(result.labels.unique())}
    palette['군집 없음 · 노이즈'] = '#98a2b3'
    if projection == 'PCA':
        variance = result.scores['pca_variance']
        labels = {'x': f'주성분 1 · {variance[0]:.1%}', 'y': f'주성분 2 · {variance[1]:.1%}'}
    else:
        labels = {'x': 't-SNE 1', 'y': 't-SNE 2'}
    fig = px.scatter(points, x='x', y='y', color='군집', hover_name='지역명',
                     custom_data=['지역코드'], color_discrete_map=palette, labels=labels,
                     category_orders={'군집':[cluster_name(i) for i in sorted(result.labels.unique())]})
    fig.update_traces(marker={'size': 10, 'opacity': .85, 'line': {'width': .7, 'color': 'white'}})
    fig.update_layout(height=600, template='plotly_white', margin=dict(l=20,r=20,t=20,b=20),
                      legend=dict(orientation='h', y=1.08), clickmode='event+select')
    return fig


def profile_table(frame, catalog, code, columns=None, transformed=None, modes=None):
    values = transformed if transformed is not None else frame[list(catalog)]
    rows = []
    for column in columns if columns is not None else catalog:
        metadata = catalog[column]
        series = values[column].dropna()
        value = values.loc[code,column]
        percentile = np.nan
        if pd.notna(value) and len(series):
            percentile = 100 * (series.lt(value).sum() + .5 * series.eq(value).sum()) / len(series)
        ref = metadata['reference']
        reference = frame.loc[code,ref] if ref in frame else '수집 시점 현황' if ref=='source_snapshot' else ref
        mode = (modes or {}).get(column,'실제 값')
        rows.append({'분야': metadata['group'], '지표': metadata['label'], '값': value,
                     '전국 중앙값': series.median() if len(series) else np.nan, '백분위': percentile,
                     '단위': metadata['unit'] if mode == '실제 값' else '%' if mode == '구성비' else mode,
                     '비교 지역 수': len(series), '기준 시점': str(reference), 'column': column})
    return pd.DataFrame(rows)


def profile_chart(table):
    ordered = table.iloc[::-1]
    fig = go.Figure()
    for row in ordered.itertuples(index=False):
        if pd.notna(row.백분위):
            fig.add_trace(go.Scatter(x=[50,row.백분위], y=[row.지표,row.지표], mode='lines',
                                     line=dict(color='#d5dde5',width=2), hoverinfo='skip', showlegend=False))
    fig.add_trace(go.Scatter(x=ordered['백분위'], y=ordered['지표'], mode='markers',
                             marker=dict(color='#147d92',size=9), showlegend=False,
                             customdata=ordered[['값','전국 중앙값','단위','비교 지역 수']],
                             hovertemplate='%{y}<br>값 %{customdata[0]:,.2f} %{customdata[2]}<br>중앙값 %{customdata[1]:,.2f}<br>백분위 %{x:.1f}<br>비교 지역 %{customdata[3]}개<extra></extra>'))
    fig.add_vline(x=50,line_color='#a0aebb',line_dash='dot')
    fig.update_layout(template='plotly_white',height=max(350, len(table)*29+80),
                      margin=dict(l=20,r=20,t=20,b=30),xaxis=dict(range=[0,100],title='전국 백분위 · 높을수록 값이 큼'),
                      yaxis=dict(automargin=True))
    return fig


def cluster_heatmap(result, catalog):
    ranked = result.values.rank().sub(.5).div(result.values.count()).mul(100)
    means = ranked.groupby(result.labels).median()
    means.index = means.index.map(cluster_name)
    means.columns = [catalog[x]['label'] for x in means.columns]
    fig = px.imshow(means, zmin=0, zmax=100, color_continuous_scale='Teal', aspect='auto',
                    labels=dict(x='지표',y='군집',color='중앙 백분위'))
    fig.update_layout(height=max(340,80+len(means)*55), margin=dict(l=20,r=20,t=20,b=20))
    return fig
