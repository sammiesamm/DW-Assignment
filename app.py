import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Steam Games Dashboard", layout="wide")
st.title("🎮 Dashboard Phân tích Trò chơi điện tử Steam")
st.markdown("Dữ liệu được trực quan hóa từ Data Warehouse (Kiến trúc Galaxy Schema)[cite: 4].")

# Hàm đọc file CSV tĩnh
@st.cache_data
def load_data(filename):
    return pd.read_csv(filename)

# --- BIỂU ĐỒ 1 ---
st.subheader("1. Xu hướng Lượng người chơi đồng thời (Peak CCU) theo Năm")
df_ccu = load_data('ccu_data.csv')
fig1 = px.line(df_ccu, x='Year', y='Total_Peak_CCU', markers=True, 
               labels={'Total_Peak_CCU': 'Tổng Peak CCU', 'Year': 'Năm Phát Hành'})
st.plotly_chart(fig1, width='stretch')

# --- BIỂU ĐỒ 2 ---
st.subheader("2. Mức độ hỗ trợ đa nền tảng qua các năm")
df_platform = load_data('platform_data.csv')
df_melted = df_platform.melt(id_vars=['Year'], 
                             value_vars=['Windows_Support', 'Mac_Support', 'Linux_Support'],
                             var_name='Platform', value_name='Number_of_Games')
fig2 = px.bar(df_melted, x='Year', y='Number_of_Games', color='Platform', barmode='group')
st.plotly_chart(fig2, width='stretch')