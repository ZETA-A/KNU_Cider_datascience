import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from charts import cluster_heatmap, cluster_name, profile_chart, profile_table, scatter
from data import MODEL_DIR, available_modes, load_data, transform_values, load_annual, add_changes, add_seasonality, input_revision
from engine import run_analysis
from exports import export_bundle
from regression import render_regression

st.set_page_config(page_title='전국 지역 비교', page_icon='◉', layout='wide')
SOURCE = MODEL_DIR / 'data/region_features.csv'


@st.cache_data
def read_source(revision):
    frame, catalog = load_data(SOURCE)
    annual = load_annual()
    frame, catalog = add_changes(frame, catalog, annual)
    frame, catalog = add_seasonality(frame, catalog)
    return frame, catalog, annual


@st.cache_data(show_spinner=False)
def analyze(values, catalog, settings):
    return run_analysis(values, catalog, **settings)


def select_scatter_region():
    points=st.session_state.national_scatter.selection.points
    if points:
        st.session_state.region_choice=points[0]['customdata'][0]
        st.session_state.view='지역 상세'


def csv_bytes(frame):
    return frame.to_csv(index=False).encode('utf-8-sig')


def main():
    st.title('전국 지역 비교')
    st.caption('지역의 규모와 구성, 서로 닮은 특성을 탐색합니다.')
    tabs = st.tabs(['전국 분포', '지역 상세', '군집 비교', '자료·분석 내역', '회귀분석 결과'],
                   key='view', on_change='rerun')
    if tabs[4].open:
        with tabs[4]:
            render_regression(MODEL_DIR.parent / 'Jeongu/visitor_regression/result')
    render_clusters(tabs)


def render_clusters(tabs):
    try:
        revision=input_revision()
        frame, catalog, annual = read_source(revision)
    except (ValueError, OSError) as error:
        if not tabs[4].open:
            st.error(str(error))
        return
    groups = list(dict.fromkeys(item['group'] for item in catalog.values()))
    with st.sidebar:
        st.header('분석 기준')
        chosen_groups = st.multiselect('분야',groups,default=['관광자원','숙박'])
        selected, modes, weights = [], {}, {}
        defaults = ['nature_count','culture_count','history_count','leisure_count','shopping_count',
                    'inn_count','general_hotel_count','tourist_hotel_count','residential_lodging_count']
        for group in chosen_groups:
            with st.expander(group,expanded=True):
                columns = [column for column, item in catalog.items() if item['group']==group]
                all_button, clear_button = st.columns(2)
                if all_button.button('전체 선택',key='all_'+group):
                    st.session_state['columns_'+group] = columns
                if clear_button.button('선택 해제',key='clear_'+group):
                    st.session_state['columns_'+group] = []
                chosen = st.multiselect('세부 지표',columns,default=[x for x in defaults if x in columns] or columns,
                                        format_func=lambda column:catalog[column]['label'],key='columns_'+group)
                selected += chosen
                weights[group] = st.slider('분야 가중치',0.0,3.0,1.0,.1,key='weight_'+group)
                if chosen:
                    common=[mode for mode in available_modes(catalog[chosen[0]]) if all(mode in available_modes(catalog[x]) for x in chosen)]
                    bulk=st.selectbox('분야 공통 단위',common,key='bulk_'+group)
                    if st.button('선택 지표에 일괄 적용',key='apply_'+group):
                        for column in chosen:
                            st.session_state['mode_'+column]=bulk
                for column in chosen:
                    choices = available_modes(catalog[column])
                    modes[column] = st.selectbox(catalog[column]['label']+' · 비교 단위',choices,
                                                 index=choices.index('구성비') if '구성비' in choices else 0,key='mode_'+column)
        st.caption('전체 수와 세부 유형을 함께 선택하면 같은 정보가 중복 반영될 수 있습니다. 인구·면적당 값은 최신 인구·면적을 분모로 사용합니다.')
        st.divider()
        missing = st.selectbox('결측 처리',['제외','중앙값 대체'],
                               help='제외: 선택 지표에 결측이 있는 지역 제외. 대체: 관측된 값이 하나 이상 있는 지역의 결측을 지표 중앙값으로 대체.')
        scaling = st.selectbox('스케일 조정',['표준화','Robust 스케일'],
                               help='표준화는 평균·표준편차, Robust는 중앙값·사분위 범위를 사용합니다. 이후 분야별 전체 분산을 가중치에 맞춥니다.')
        algorithm = st.selectbox('군집화',['K-means','DBSCAN'])
        k, eps, min_samples = 4, 1.0, 5
        if algorithm=='K-means':
            k=st.slider('군집 수 K',2,15,4)
        else:
            eps=st.number_input('이웃 반경 eps',min_value=.01,value=1.0,step=.1)
            min_samples=st.slider('최소 이웃 수 · 자신 포함',2,30,5)
        projection=st.selectbox('점 배치',['PCA','t-SNE'])
        perplexity=st.slider('t-SNE perplexity',2,80,25) if projection=='t-SNE' else 25
        seed=st.number_input('난수 시드',min_value=0,max_value=2147483647,value=42)
        submitted=st.button('분석 실행',type='primary',width='stretch',key='run_analysis',
                            disabled=tabs[4].open)
    if tabs[4].open:
        return
    settings=dict(missing=missing,scaling=scaling,algorithm=algorithm,k=k,eps=eps,
                  min_samples=min_samples,projection=projection,perplexity=perplexity,seed=seed,weights=weights)
    request=dict(selected=selected,modes=modes,settings=settings,revision=revision)
    fingerprint=json.dumps(request,sort_keys=True,ensure_ascii=False)
    if submitted or 'analysis' not in st.session_state or st.session_state.analysis[2]['revision'] != request['revision']:
        if not selected:
            st.warning('분야를 펼쳐 세부 지표를 선택하세요.')
            st.stop()
        try:
            values=transform_values(frame,catalog,selected,modes)
            with st.spinner('선택한 지표로 지역을 분석하고 있습니다.'):
                result=analyze(values,catalog,settings)
            st.session_state.analysis=(result,values,request,fingerprint)
            st.session_state.pop('last_point',None)
        except ValueError as error:
            st.error(str(error))
            st.stop()
    result, values, applied, applied_fingerprint=st.session_state.analysis
    if fingerprint!=applied_fingerprint:
        st.info('설정이 변경되었습니다. 아래는 이전 실행 결과입니다. 새 설정은 「분석 실행」을 눌러 반영하세요.')
    actual=applied['settings']
    st.caption(f"{actual['algorithm']} · {actual['projection']} · {actual['missing']} · {actual['scaling']} · 시드 {actual['seed']}")
    columns=st.columns(5)
    for column,label,value in zip(columns,['전체 지역','분석 지역','제외 지역','군집 수','군집 없는 지역'],
                                  [len(frame),len(result.labels),len(result.excluded),result.scores['clusters'],result.scores['noise']]):
        column.metric(label,value)
    with tabs[0]:
        st.plotly_chart(scatter(result,frame,actual['projection']),key='national_scatter',
                              on_select=select_scatter_region,selection_mode='points',width='stretch')
        st.caption('점을 선택하면 지역 상세에 반영됩니다. 점 사이 거리는 2차원 요약이며 원래 지표의 모든 관계를 보존하지 않습니다.')
        if actual['projection']=='PCA':
            st.caption(f"두 축의 설명 분산 합계: {sum(result.scores['pca_variance']):.1%}")
        else:
            st.caption('t-SNE는 주변 이웃을 살펴보는 표현입니다. 군집 간 거리·면적·방향을 발전 수준으로 해석하지 않습니다.')
        with st.expander('분석 지역 목록'):
            listing=frame.loc[result.labels.index,['지역명']].copy()
            listing['군집']=result.labels.map(cluster_name)
            st.dataframe(listing,width='stretch')
    with tabs[1]:
        code=st.selectbox('지역 검색',frame.index.tolist(),format_func=lambda x:frame.loc[x,'지역명'],key='region_choice')
        st.subheader(frame.loc[code,'지역명'])
        if code in result.labels:
            st.write(cluster_name(result.labels.loc[code]))
            replaced=int(result.imputed.loc[code].sum())
            if replaced:
                st.warning(f'이 지역은 선택 지표 {replaced}개를 중앙값으로 대체해 군집화했습니다. 아래 표에는 관측값만 표시합니다.')
        else:
            st.warning('분석 제외 · '+result.excluded.get(code,'관측값 부족'))
        selected_table=profile_table(frame,catalog,code,applied['selected'],values,applied['modes'])
        st.plotly_chart(profile_chart(selected_table),width='stretch')
        st.dataframe(selected_table.drop(columns='column'),hide_index=True,width='stretch')
        st.caption('백분위는 전국에서 해당 값이 확인되는 지역을 기준으로 동점의 중간 순위를 사용합니다. 높은 값이 좋다는 뜻은 아닙니다.')
        if not annual.empty:
            st.markdown('#### 연도별 변화')
            yearly_columns=[x for x in catalog if x in annual and catalog[x]['reference'] in ['annual_reference_year','business_reference_year']]
            yearly_metric=st.selectbox('연도별 지표',yearly_columns,format_func=lambda x:catalog[x]['label'])
            trend=annual.loc[annual.region_code.eq(code),['year',yearly_metric]].sort_values('year')
            yearly_fig=px.line(trend,x='year',y=yearly_metric,markers=True,labels={'year':'기준연도',yearly_metric:catalog[yearly_metric]['label']})
            yearly_fig.update_xaxes(dtick=1,tickformat='d')
            st.plotly_chart(yearly_fig,width='stretch')
            st.caption('연도별 통합 자료에 실제 값이 있는 해만 표시합니다. 사업체 2025년은 비워 둡니다.')
        st.markdown('#### 전체 지표')
        detail_groups=st.multiselect('상세 분야',groups,default=[x for x in applied['settings']['weights'] if x in groups])
        detail_columns=[x for x in catalog if catalog[x]['group'] in detail_groups]
        table=profile_table(frame,catalog,code,detail_columns)
        if not table.empty:
            st.plotly_chart(profile_chart(table),width='stretch')
            st.dataframe(table.drop(columns='column'),hide_index=True,width='stretch')
            st.download_button('지역 상세 CSV',csv_bytes(table.drop(columns='column')),f'region_{code}.csv','text/csv')
        compare=st.multiselect('함께 비교할 지역',frame.index.tolist(),default=[code],
                               format_func=lambda x:frame.loc[x,'지역명'],max_selections=8)
        if compare:
            comparisons=pd.concat([profile_table(frame,catalog,x,applied['selected'],values,applied['modes']).assign(지역명=frame.loc[x,'지역명']) for x in compare])
            fig=px.line(comparisons,x='지표',y='백분위',color='지역명',markers=True,range_y=[0,100])
            st.plotly_chart(fig,width='stretch')
            st.caption('각 지표는 개별적으로 전국 백분위로 변환됩니다. 값이 없는 지표는 연결하지 않습니다.')
    with tabs[2]:
        st.plotly_chart(cluster_heatmap(result,catalog),width='stretch')
        st.caption('분석에 포함된 지역들의 관측값으로 계산한 지표별 백분위의 군집 중앙값입니다. 대체값은 이 히트맵에 넣지 않습니다.')
        score=result.scores['silhouette']
        st.write('실루엣 계수: '+(f'{score:.3f}' if score is not None else '계산 불가'))
        st.caption('가중치를 적용한 원래 지표 공간에서 계산합니다. DBSCAN은 노이즈 지역을 제외합니다. 수업 외 보조 검증 지표이며 도시의 좋고 나쁨을 평가하지 않습니다.')
        cluster=st.selectbox('군집 상세',sorted(result.labels.unique()),format_func=cluster_name)
        members=result.labels.index[result.labels.eq(cluster)]
        st.dataframe(frame.loc[members,['지역명']],width='stretch')
        medians=result.values.loc[members, result.matrix.columns].median().rename(index=lambda x:catalog[x]['label']).rename('군집 중앙값')
        st.dataframe(medians,width='stretch')
    with tabs[3]:
        coverage=[]
        for column in applied['selected']:
            ref=catalog[column]['reference']
            references=frame[ref].dropna().astype(str).unique().tolist() if ref in frame else ['수집 시점 현황' if ref=='source_snapshot' else ref]
            coverage.append({'분야':catalog[column]['group'],'지표':catalog[column]['label'],
                             '비교 단위':applied['modes'][column],'유효 지역':int(values[column].notna().sum()),
                             '결측 지역':int(values[column].isna().sum()),'기준 시점':', '.join(references)})
        st.dataframe(pd.DataFrame(coverage),hide_index=True,width='stretch')
        if not result.excluded.empty:
            st.markdown('#### 제외 지역')
            st.dataframe(frame[['지역명']].join(result.excluded).loc[result.excluded.index],width='stretch')
        if result.removed:
            st.write('관측값이 없거나 분석 대상 내 변동이 없어 제외한 지표:',', '.join(catalog[x]['label'] for x in result.removed))
        st.write(f'중앙값 대체 셀: {int(result.imputed.sum().sum())}개')
        st.markdown('#### 분야별 영향력')
        st.write('스케일 조정 후 각 분야의 지표 전체 분산 합계를 해당 가중치에 맞춥니다. 가중치 0인 분야는 군집화에서 제외합니다.')
        st.dataframe(pd.DataFrame([{'분야':g,'가중치':w} for g,w in actual['weights'].items()]),hide_index=True)
        if actual['projection']=='PCA':
            st.markdown('#### PCA 축 계수')
            st.dataframe(result.loadings.rename(index=lambda x:catalog[x]['label']),width='stretch')
        st.markdown('#### 자료 해석')
        st.write('연도별 자료와 수집 시점 현황이 섞여 있습니다. 사업체는 2024년, 연도별 최신 자료는 주로 2025년이며 각 지표의 기준 시점을 확인하세요. 수집 시점 현황을 과거 연도 값으로 해석하지 않습니다.')
        st.write('문화유산·숙박·음식점·강수는 추정·재구성 자료를 포함합니다. 철도 0은 원본 목록에서 확인되는 역이 없다는 뜻이며, 폐역·화물역·운영상태 미확인을 실제 여객 접근성과 구분해야 합니다.')
        quality=[x for x in frame if x.endswith('_status') or x in ['quality_status','temperature_coverage','precipitation_blank_days','heritage_is_estimate']]
        st.dataframe(frame[['지역명',*quality]],width='stretch')
        with st.expander('지역별 통합 자료 전체 열'):
            st.dataframe(frame,width='stretch')
    bundle=export_bundle(result,frame,catalog,applied,SOURCE)
    st.download_button('분석 설정·결과 ZIP 다운로드',bundle,'region_analysis.zip','application/zip')


if __name__=='__main__':
    main()
