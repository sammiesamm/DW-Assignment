import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(page_title="Steam Games Analysis Dashboard", layout="wide")
st.title("Steam Games Analysis Dashboard")

OWNER_MAP = {
    "0 - 20000": "0 - 20K",
    "20000 - 50000": "20K - 50K",
    "50000 - 100000": "50K - 100K",
    "100000 - 200000": "100K - 200K",
    "200000 - 500000": "200K - 500K",
    "500000 - 1000000": "500K - 1M",
    "1000000 - 2000000": "1M - 2M",
    "2000000 - 5000000": "2M - 5M",
    "5000000 - 10000000": "5M - 10M",
    "10000000 - 20000000": "10M - 20M",
    "20000000 - 50000000": "20M - 50M",
    "50000000 - 100000000": "50M - 100M",
    "100000000 - 200000000": "100M - 200M",
}

OWNER_ORDER = [
    "0 - 20K",
    "20K - 50K",
    "50K - 100K",
    "100K - 200K",
    "200K - 500K",
    "500K - 1M",
    "1M - 2M",
    "2M - 5M",
    "5M - 10M",
    "10M - 20M",
    "20M - 50M",
    "50M - 100M",
    "100M - 200M",
]

POPULAR_CATEGORIES = [
    "200K - 500K",
    "500K - 1M",
    "1M - 2M",
    "2M - 5M",
    "5M - 10M",
    "10M - 20M",
    "20M - 50M",
    "50M - 100M",
    "100M - 200M",
]


@st.cache_data
def load_tables():
    tables = {
        "game": pd.read_csv("Data/Dim_Game_Profile.csv"),
        "time": pd.read_csv("Data/Dim_Time.csv"),
        "fact_release": pd.read_csv("Data/Fact_Release_Economics.csv"),
        "fact_market": pd.read_csv("Data/Fact_Market_Reception.csv"),
        "dim_genre": pd.read_csv("Data/Dim_Genre.csv"),
        "bridge_genre": pd.read_csv("Data/Bridge_Game_Genre.csv"),
    }
    return tables


@st.cache_data
def prepare_data():
    tables = load_tables()

    game = tables["game"].copy()
    time_df = tables["time"].copy()
    fact_release = tables["fact_release"].copy()
    fact_market = tables["fact_market"].copy()

    for col in [
        "Price",
        "DLC_count",
        "Supported_language_count",
        "Peak_CCU",
        "Positive",
        "Negative",
        "Metacritic_score",
        "User_score",
        "Average_playtime_forever",
    ]:
        if col in fact_release.columns:
            fact_release[col] = pd.to_numeric(fact_release[col], errors="coerce")
        if col in fact_market.columns:
            fact_market[col] = pd.to_numeric(fact_market[col], errors="coerce")

    base = fact_release.merge(fact_market, on=["AppID", "DateKey"], how="outer")
    base = base.merge(game, on="AppID", how="left")
    base = base.merge(time_df[["DateKey", "Year"]], on="DateKey", how="left")

    base = base[base["Estimated_owners"] != "0 - 0"].copy()
    base["Estimated_owners_short"] = base["Estimated_owners"].map(OWNER_MAP)
    base = base[base["Estimated_owners_short"].notna()].copy()

    for os_col in ["Windows", "Mac", "Linux"]:
        base[os_col] = pd.to_numeric(base[os_col], errors="coerce").fillna(0)

    bridge_genre = tables["bridge_genre"].copy()
    dim_genre = tables["dim_genre"].copy()
    game_genre = bridge_genre.merge(dim_genre, on="GenreID", how="left")

    return base, game_genre


def owner_reindexed(series):
    return series.reindex(OWNER_ORDER)


base_df, game_genre_df = prepare_data()

st.markdown("### Tổng quan dữ liệu")
col_a, col_b, col_c = st.columns(3)
col_a.metric("Số lượng game phân tích", f"{base_df['AppID'].nunique():,} games")

st.markdown("---")
st.markdown("## Các biểu đồ")

chart1 = owner_reindexed(base_df.groupby("Estimated_owners_short")["AppID"].nunique())
fig1 = px.bar(
    chart1.reset_index(),
    x="Estimated_owners_short",
    y="AppID",
    labels={"Estimated_owners_short": "Số lượng người sở hữu", "AppID": "Số lượng game"},
    title="1) Phân bố số lượng game theo nhóm số lượng người sở hữu (estimated owners)",
)
st.plotly_chart(fig1, width="stretch")

total_by_owner = base_df.groupby("Estimated_owners_short")["AppID"].nunique()
free_by_owner = base_df[base_df["Price"] == 0].groupby("Estimated_owners_short")["AppID"].nunique()
free_pct = owner_reindexed((free_by_owner / total_by_owner) * 100).fillna(0)
fig2 = px.bar(
    free_pct.reset_index(),
    x="Estimated_owners_short",
    y="AppID",
    labels={"Estimated_owners_short": "Số lượng người sở hữu", "AppID": "Tỷ lệ game free (%)"},
    title="2) Tỷ lệ game miễn phí theo nhóm số lượng người sở hữu",
)
st.plotly_chart(fig2, width="stretch")

avg_price_all = owner_reindexed(base_df.groupby("Estimated_owners_short")["Price"].mean())
avg_price_paid = owner_reindexed(base_df[base_df["Price"] > 0].groupby("Estimated_owners_short")["Price"].mean())
price_df = pd.DataFrame(
    {
        "Số lượng người sở hữu": OWNER_ORDER,
        "Giá trung bình": avg_price_all.values,
        "Giá trung bình (loại trừ game miễn phí)": avg_price_paid.values,
    }
).fillna(0)
fig3 = px.bar(
    price_df.melt(id_vars="Số lượng người sở hữu", var_name="Metric", value_name="Price"),
    x="Số lượng người sở hữu",
    y="Price",
    color="Metric",
    barmode="group",
    title="3) Giá trung bình theo nhóm số lượng người sở hữu",
)
st.plotly_chart(fig3, width="stretch")

ratings = base_df[(base_df["Positive"] > 4) & (base_df["Negative"] > 4)].copy()
ratings["Positive_ratio"] = ratings["Positive"] / (ratings["Positive"] + ratings["Negative"])
avg_positive = owner_reindexed(ratings.groupby("Estimated_owners_short")["Positive_ratio"].mean() * 100).fillna(0)
fig4 = px.bar(
    avg_positive.reset_index(),
    x="Estimated_owners_short",
    y="Positive_ratio",
    labels={"Estimated_owners_short": "Số lượng người sở hữu", "Positive_ratio": "Tỷ lệ review tích cực (%)"},
    title="4) Tỷ lệ review tích cực trung bình theo nhóm số lượng người sở hữu",
)
fig4.add_hline(y=70, line_dash="dash", line_color="red")
st.plotly_chart(fig4, width="stretch")

genre_with_owner = game_genre_df.merge(
    base_df[["AppID", "Estimated_owners_short"]].drop_duplicates(),
    on="AppID",
    how="inner",
)
games_by_owner = base_df.groupby("Estimated_owners_short")["AppID"].nunique().replace(0, np.nan)
genre_owner_counts = (
    genre_with_owner.groupby(["GenreName", "Estimated_owners_short"])["AppID"].nunique().unstack(fill_value=0)
)
genre_owner_fraction = genre_owner_counts.divide(games_by_owner, axis=1).fillna(0)
overall_genre = genre_with_owner.groupby("GenreName")["AppID"].nunique().sort_values(ascending=False)
top12 = overall_genre.head(12).index

heatmap_data = (genre_owner_fraction.reindex(top12).reindex(columns=OWNER_ORDER) * 100)
fig5 = px.imshow(
    heatmap_data,
    text_auto=".1f",
    aspect="auto",
    labels={"x": "Số lượng người sở hữu", "y": "Thể loại", "color": "%"},
    title="5) Heatmap Top 12 thể loại theo nhóm owners (%)",
)
st.plotly_chart(fig5, width="stretch")

avg_lang = owner_reindexed(base_df.groupby("Estimated_owners_short")["Supported_language_count"].mean()).fillna(0)
fig6 = px.bar(
    avg_lang.reset_index(),
    x="Estimated_owners_short",
    y="Supported_language_count",
    labels={
        "Estimated_owners_short": "Số lượng người sở hữu",
        "Supported_language_count": "Số ngôn ngữ hỗ trợ trung bình",
    },
    title="6) Độ dài mô tả (thay thế): mức độ bản địa hóa theo nhóm số lượng người sở hữu",
)
st.plotly_chart(fig6, width="stretch")

os_support = owner_reindexed(
    base_df.groupby("Estimated_owners_short")[["Windows", "Mac", "Linux"]].mean() * 100
).fillna(0)
fig7 = px.bar(
    os_support.reset_index().melt(id_vars="Estimated_owners_short", var_name="OS", value_name="Support_pct"),
    x="Estimated_owners_short",
    y="Support_pct",
    color="OS",
    barmode="group",
    labels={"Estimated_owners_short": "Số lượng người sở hữu", "Support_pct": "Tỷ lệ hỗ trợ (%)"},
    title="7) Tỷ lệ hỗ trợ hệ điều hành theo nhóm số lượng người sở hữu",
)
st.plotly_chart(fig7, width="stretch")

popular = base_df[
    base_df["Estimated_owners_short"].isin(POPULAR_CATEGORIES)
    & base_df["Year"].between(2000, 2026, inclusive="both")
].copy()

popular_genre = game_genre_df.merge(popular[["AppID", "Year"]].drop_duplicates(), on="AppID", how="inner")

year_genre_count = popular_genre.groupby(["Year", "GenreName"])["AppID"].nunique().reset_index(name="GameCount")
top8 = (
    year_genre_count.groupby("GenreName")["GameCount"].sum().sort_values(ascending=False).head(8).index
)

line_count = year_genre_count[year_genre_count["GenreName"].isin(top8)]
fig8 = px.line(
    line_count,
    x="Year",
    y="GameCount",
    color="GenreName",
    markers=True,
    labels={"GenreName": "Thể loại", "GameCount": "Số lượng game", "Year": "Năm"},
    title="8) Xu hướng thể loại của game phổ biến theo năm (200K+ owners)",
)
st.plotly_chart(fig8, width="stretch")

popular_games_per_year = popular.groupby("Year")["AppID"].nunique().replace(0, np.nan)
year_genre_pct = year_genre_count.copy()
year_genre_pct["GamePct"] = year_genre_pct.apply(
    lambda x: (x["GameCount"] / popular_games_per_year.get(x["Year"], np.nan)) * 100,
    axis=1,
)
line_pct = year_genre_pct[year_genre_pct["GenreName"].isin(top8)]
fig9 = px.line(
    line_pct,
    x="Year",
    y="GamePct",
    color="GenreName",
    markers=True,
    labels={"GamePct": "Tỷ trọng game (%)", "GenreName": "Thể loại", "Year": "Năm"},
    title="9) Tỷ trọng thể loại của game phổ biến theo năm (200K+ owners)",
)
st.plotly_chart(fig9, width="stretch")

heat_year_genre = (
    line_pct.pivot(index="GenreName", columns="Year", values="GamePct").reindex(index=top8).fillna(0)
)
fig10 = px.imshow(
    heat_year_genre,
    text_auto=".1f",
    aspect="auto",
    labels={"x": "Năm", "y": "Thể loại", "color": "%"},
    title="10) Heatmap xu hướng Thể loại phổ biến theo năm",
)
st.plotly_chart(fig10, width="stretch")