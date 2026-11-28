import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


MODELS = [
    ('A · 전체 모델', 'a_coefficients.csv', '로그 방문자 수'),
    ('B1 · 구조 기준선', None, '로그 방문자 수'),
    ('B2 · 잔차 설명', 'b2_gap_coefficients.csv', 'B1의 로그 잔차'),
]


def read_results(path, columns):
    frame = pd.read_csv(path, dtype={'region_code': str}, usecols=columns)
    if frame.empty or frame[columns].isna().any().any():
        raise ValueError(f'{path.name}에 필요한 결과가 비어 있습니다.')
    return frame


def coefficient_chart(frame, target):
    values = frame.iloc[::-1]
    figure = px.scatter(
        values, x='coef', y='label', color='0 포함 여부',
        error_x=values['ci_high'] - values['coef'],
        error_x_minus=values['coef'] - values['ci_low'],
        hover_data={'95% 신뢰구간': True, '해석': True, '0 포함 여부': False},
        labels={'coef': f'{target}에 대한 회귀계수', 'label': '변수'},
        color_discrete_map={'0 미포함': '#06756a', '0 포함': '#64748b'},
        height=max(420, 30 * len(values) + 110),
    )
    figure.update_yaxes(categoryorder='array', categoryarray=values['label'].tolist())
    figure.update_traces(marker_size=9)
    figure.add_vline(x=0, line_dash='dot', line_color='#64748b')
    figure.update_layout(legend_title_text='', yaxis_title=None)
    return figure


def render_coefficients(path, target):
    frame = read_results(path, [
        'label', 'coef', 'ci_low', 'ci_high', 'ci_pct', 'interpretation',
    ])
    includes_zero = frame['ci_low'].le(0) & frame['ci_high'].ge(0)
    frame['0 포함 여부'] = includes_zero.map({True: '0 포함', False: '0 미포함'})
    frame['95% 신뢰구간'] = frame['ci_pct']
    frame['해석'] = frame['interpretation']
    if target == 'B1의 로그 잔차':
        frame['해석'] = frame['해석'].str.replace('방문자 ', '실제/기대 비율 ', regex=False)
    st.plotly_chart(coefficient_chart(frame, target), width='stretch')
    st.caption('점은 회귀계수, 가로선은 부트스트랩 95% 신뢰구간입니다. 변수별 단위가 다르므로 계수 크기는 중요도 순위가 아닙니다.')


def visitor_chart(frame, code):
    figure = px.scatter(
        frame, x='expected_10k', y='visitors_10k', hover_name='지역명',
        custom_data=['region_code'],
        hover_data={'gap_pct': ':+.1f'},
        labels={'expected_10k': '기대 방문자 (만 명)', 'visitors_10k': '실제 방문자 (만 명)',
                'gap_pct': '기대 대비 차이 (%)'},
        log_x=True, log_y=True, height=500,
    )
    figure.update_traces(marker={'color': '#06756a', 'opacity': 0.65})
    low = frame[['expected_10k', 'visitors_10k']].min().min()
    high = frame[['expected_10k', 'visitors_10k']].max().max()
    figure.add_shape(type='line', x0=low, y0=low, x1=high, y1=high,
                     line={'dash': 'dot', 'color': '#64748b'}, layer='below')
    selected = frame.loc[code]
    figure.add_trace(go.Scatter(
        x=[selected['expected_10k']], y=[selected['visitors_10k']], mode='markers',
        marker={'size': 16, 'color': '#e88629', 'symbol': 'circle-open', 'line': {'width': 3}},
        customdata=[[code]], text=[selected['지역명']], hovertemplate='%{text}<extra></extra>',
        showlegend=False,
    ))
    figure.update_yaxes(scaleanchor='x', scaleratio=1)
    return figure


def select_region_from_chart():
    points = st.session_state.regression_scatter.selection.points
    if points:
        st.session_state.regression_region = points[0]['customdata'][0]


def open_region_detail(code):
    st.session_state.region_choice = code
    st.session_state.view = '지역 상세'


def render_baseline(path):
    frame = read_results(path, [
        'region_code', 'province', 'region', 'expected_10k', 'visitors_10k', 'gap_pct',
    ]).set_index('region_code', drop=False, verify_integrity=True)
    frame['지역명'] = frame['province'].str.cat(frame['region'], sep=' ')
    if (frame[['expected_10k', 'visitors_10k']] <= 0).any().any():
        raise ValueError(f'{path.name}의 방문자 값은 로그 축에서 양수여야 합니다.')
    codes = frame.sort_values('지역명').index.tolist()
    if st.session_state.get('regression_region') not in codes:
        st.session_state.regression_region = '51760' if '51760' in codes else codes[0]
    code = st.selectbox('시군구 검색', codes, format_func=frame['지역명'].get, key='regression_region')
    selected = frame.loc[code]
    actual, expected, gap = st.columns(3)
    actual.metric('실제 연평균 방문자', f"{selected['visitors_10k']:,.0f}만 명")
    expected.metric('기대 연평균 방문자', f"{selected['expected_10k']:,.0f}만 명")
    gap.metric('기대 대비 차이', f"{selected['gap_pct']:+.1f}%")
    st.plotly_chart(visitor_chart(frame, code), key='regression_scatter',
                    on_select=select_region_from_chart, selection_mode='points', width='stretch')
    st.caption('두 축은 로그 눈금입니다. 대각선 위의 지역은 실제 방문자가 기대치보다 많습니다. 점을 선택하면 위의 수치가 바뀝니다.')
    st.button('선택 지역의 상세 지표 보기', on_click=open_region_detail, args=(code,))


def render_regression(result_dir):
    st.subheader('이정우의 방문자 수 선형회귀')
    st.caption('2023~2025년 외지인·외국인 연평균 방문자 수를 분석한 저장 결과입니다.')
    labels = [model[0] for model in MODELS]
    choice = st.radio('모델', labels, index=1, horizontal=True, key='regression_model')
    idx = labels.index(choice)
    _, filename, target = MODELS[idx]
    try:
        summary = read_results(result_dir / 'model_summary.csv', ['model', 'n', 'r2'])
        model = summary.loc[summary['model'].str.startswith(f'{choice.split()[0]}_')]
        if len(model) != 1:
            raise ValueError(f'model_summary.csv에 {choice} 결과가 없습니다.')
        row = model.iloc[0]
        st.caption(f"분석 지역 {row['n']:,.0f}개 · 학습 자료 R² {row['r2']:.4f} · 설명 대상은 {target}입니다.")
        if filename:
            render_coefficients(result_dir / filename, target)
            st.caption('계수는 자료에서 관찰된 관계를 나타냅니다. 정책 효과를 확인하려면 별도의 분석이 필요합니다.')
        else:
            render_baseline(result_dir / 'b_gap_ranking.csv')
    except (OSError, ValueError) as error:
        st.warning(f'저장된 회귀 결과를 불러올 수 없습니다. {error}')
