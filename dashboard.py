import streamlit as st
import pandas as pd
from datetime import datetime
import io

# 기존 모듈들 import
from data import data_loader
from analysis import analyzer
from charts import plotting

# 1. 데이터 로딩 함수 캐시 처리 (6시간)
@st.cache_data(ttl=21600)
def load_all_data():
    df = data_loader.load_and_preprocess_data()
    df_contact = data_loader.load_and_preprocess_contact_data()
    return df, df_contact

# 데이터프레임들을 엑셀 파일로 변환하는 함수
def generate_excel(df_cnt, df_ratio, df_mcnt, df_mratio):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df_cnt.to_excel(writer, sheet_name='df_cnt')
        df_ratio.to_excel(writer, sheet_name='df_ratio')
        df_mcnt.to_excel(writer, sheet_name='df_mcnt')
        df_mratio.to_excel(writer, sheet_name='df_mratio')
    return output.getvalue()

st.set_page_config(layout="wide")
st.title("대시보드")

# 데이터 로딩
try:
    df_raw, df_contact_raw = load_all_data()
except Exception as e:
    st.error(f"데이터 로딩 중 오류가 발생했습니다. db.database 설정을 확인해주세요: {e}")
    st.stop()

# 데이터가 비어있는지 확인
if df_raw.empty:
    st.warning("조회된 데이터가 없습니다. 데이터베이스에 최근 7일 내의 데이터가 있는지 확인해주세요.")
    st.stop()

# 2. 사이드바 필터
st.sidebar.header("필터")
min_date = df_raw['connected_at'].min().date()
max_date = df_raw['connected_at'].max().date()
st.sidebar.info(f"데이터 시작일: {min_date}")

start_date, end_date = st.sidebar.date_input(
    "날짜 선택",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

# 날짜 필터 적용
filtered_df = df_raw[(df_raw['connected_at'].dt.date >= start_date) & (df_raw['connected_at'].dt.date <= end_date)]

week_options = ['전체'] + sorted(filtered_df['week'].unique().tolist())
selected_week = st.sidebar.selectbox("주차 선택", options=week_options)

if selected_week != '전체':
    filtered_df = filtered_df[filtered_df['week'] == selected_week]

# --- 필터된 데이터로 분석 및 차트 생성 ---
# main.py의 로직을 여기에 적용
df_asp_age_cat = analyzer.cal_cnt_ratio(filtered_df, 'asp_name', 'age_cat')

# 날짜 포맷팅
if selected_week != '전체':
    week_start_date = filtered_df['connected_at'].min().date()
    week_end_date = filtered_df['connected_at'].max().date()
    date_range_str = f"({week_start_date.strftime('%m/%d')} ~ {week_end_date.strftime('%m/%d')})"
else:
    date_range_str = f"({start_date.strftime('%m/%d')} ~ {end_date.strftime('%m/%d')})"

# 주차 선택에 따라 데이터 필터링
if selected_week != '전체':
    df_contact_filtered = df_contact_raw[df_contact_raw['week'] == selected_week]
else:
    df_contact_filtered = df_contact_raw

df_cnt, df_ratio, df_mcnt, df_mratio = analyzer.generate_split_stats(df_contact_filtered, 'asp_name', ['depth_1','depth_2','depth_3'])

# Create all figures except fig8 initially
figs = {
    'fig1': plotting.plot_asp_age_heatmap(df_asp_age_cat, 'asp_name', 'age_cat', title=f"ASP별 연령대 비율 히트맵{date_range_str}"),
    'fig2': plotting.plot_age_comparison(df_asp_age_cat, 'asp_name', 'age_cat', title=f"ASP별 연령대 그룹비율{date_range_str}"),
    'fig3': plotting.plot_top_asp_by_age(df_asp_age_cat, 'asp_name', 'age_cat', title=f"연령대별 상위 5개 ASP{date_range_str}"),
    'fig4': plotting.plot_crosstab_heatmap(df_cnt.data, title=f'ASP별 문의 건수{date_range_str}'),
    'fig5': plotting.plot_crosstab_heatmap(df_ratio.data, title=f'ASP별 문의 비율(%){date_range_str}'),
    'fig6': plotting.plot_crosstab_heatmap(df_mcnt.data, title=f'민생지원금 문의 건수{date_range_str}'),
    'fig7': plotting.plot_crosstab_heatmap(df_mratio.data, title=f'민생지원금 비율(%){date_range_str}'),
}

# 3. 차트 표시
figure_order = ['fig8', 'fig4', 'fig6', 'fig1', 'fig2', 'fig3', 'fig5', 'fig7']

for fig_name in figure_order:
    with st.container():
        st.header(f"Figure: {fig_name}")

        if fig_name == 'fig8':
            # Add a checkbox to toggle between Top 10 and all data
            show_all_fig8 = st.checkbox("전체 ASP 보기", key='fig8_show_all', value=False)
            # Generate fig8 on the fly based on the checkbox state
            fig8 = plotting.plot_top_line_chart(filtered_df, 'asp_name', show_all=show_all_fig8)
            fig8.update_xaxes(tickformat="%y년 %m월 %d일")
            st.plotly_chart(fig8, use_container_width=True)
        else:
            fig = figs.get(fig_name)
            if fig:
                if fig_name == 'fig6':
                    st.plotly_chart(fig, use_container_width=True)
                    with st.expander("상세내용 보기"):
                        st.dataframe(df_mcnt)
                        st.markdown("---")
                elif fig_name == 'fig7':
                    st.plotly_chart(fig, use_container_width=True)
                    with st.expander("상세내용 보기"):
                        st.dataframe(df_mratio)
                else: # fig1, fig2, fig3, fig4, fig5
                    st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning(f"{fig_name}을 생성할 수 없습니다.")
        st.markdown("---")

# 4. 엑셀 파일 다운로드
st.header("데이터 다운로드")
excel_file = generate_excel(df_cnt, df_ratio, df_mcnt, df_mratio)
st.download_button(
    label="분석 데이터 다운로드",
    data=excel_file,
    file_name="analysis_results.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)
