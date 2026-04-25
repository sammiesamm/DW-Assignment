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
        "dim_tag": pd.read_csv("Data/Dim_Tag.csv"),
        "bridge_tag": pd.read_csv("Data/Bridge_Game_Tag.csv"),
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
        "Average_playtime_forever"
    ]:
        if col in fact_release.columns:
            fact_release[col] = pd.to_numeric(fact_release[col], errors="coerce")
        if col in fact_market.columns:
            fact_market[col] = pd.to_numeric(fact_market[col], errors="coerce")

    base = fact_release.merge(fact_market, on=["AppID", "DateKey"], how="outer")
    base = base.merge(game, on="AppID", how="left")
    base = base.merge(time_df[["DateKey", "Year", "Month"]], on="DateKey", how="left")

    base = base[base["Estimated_owners"] != "0 - 0"].copy()
    base["Estimated_owners_short"] = base["Estimated_owners"].map(OWNER_MAP)
    base = base[base["Estimated_owners_short"].notna()].copy()

    for os_col in ["Windows", "Mac", "Linux"]:
        base[os_col] = pd.to_numeric(base[os_col], errors="coerce").fillna(0)

    bridge_genre = tables["bridge_genre"].copy()
    dim_genre = tables["dim_genre"].copy()
    game_genre = bridge_genre.merge(dim_genre, on="GenreID", how="left")

    bridge_tag = tables["bridge_tag"].copy()
    dim_tag = tables["dim_tag"].copy()
    game_tag = bridge_tag.merge(dim_tag, on="TagID", how="left")
    
    return base, game_genre, game_tag


def owner_reindexed(series):
    return series.reindex(OWNER_ORDER)


base_df, game_genre_df, game_tag_df = prepare_data()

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
st.info("""
        Biểu đồ thể hiện sự phân hóa dạng long-tail rõ ràng. Có tới 62.247 tựa game nằm ở mức đáy 0 - 20K owners. Ngược lại, chỉ có vỏn vẹn 6 tựa game đạt mốc 100M - 200M owners.
        """)

# total_by_owner = base_df.groupby("Estimated_owners_short")["AppID"].nunique()
# free_by_owner = base_df[base_df["Price"] == 0].groupby("Estimated_owners_short")["AppID"].nunique()
# free_pct = owner_reindexed((free_by_owner / total_by_owner) * 100).fillna(0)
# fig2 = px.bar(
#     free_pct.reset_index(),
#     x="Estimated_owners_short",
#     y="AppID",
#     labels={"Estimated_owners_short": "Số lượng người sở hữu", "AppID": "Tỷ lệ game free (%)"},
#     title="2) Tỷ lệ game miễn phí theo nhóm số lượng người sở hữu",
# )


# st.plotly_chart(fig2, width="stretch")

seasonality_df = base_df.groupby("Month")["AppID"].nunique().reset_index(name="GameCount")
seasonality_df = seasonality_df.sort_values("Month").dropna()

# Chuyển đổi số tháng sang chữ (tuỳ chọn cho đẹp)
month_map = {1:"Tháng 1", 2:"Tháng 2", 3:"Tháng 3", 4:"Tháng 4", 5:"Tháng 5", 6:"Tháng 6", 
             7:"Tháng 7", 8:"Tháng 8", 9:"Tháng 9", 10:"Tháng 10", 11:"Tháng 11", 12:"Tháng 12"}
seasonality_df["Month_Name"] = seasonality_df["Month"].map(month_map)

fig13 = px.bar(
    seasonality_df,
    x="Month_Name",
    y="GameCount",
    text_auto=True,
    labels={"Month_Name": "Tháng phát hành", "GameCount": "Số lượng game"},
    title="2) Xu hướng phát hành game theo Tháng"
)
st.plotly_chart(fig13, width="stretch")
st.info("""
Phát hành vào Quý 3 và Quý 4 mang lại cơ hội tiếp cận lượng người dùng lớn nhờ các kỳ Winter/Autumn Sale, nhưng rủi ro chìm nghỉm giữa hàng ngàn tựa game là rất cao. Đối với các Studio nhỏ có ngân sách Marketing hạn chế, Tháng 2 hoặc Tháng 3 là thời điểm an toàn hơn để ra mắt sản phẩm nhằm thu hút tối đa sự chú ý của giới truyền thông và người chơi.
""")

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


# ratings = base_df[(base_df["Positive"] > 4) & (base_df["Negative"] > 4)].copy()
# ratings["Positive_ratio"] = ratings["Positive"] / (ratings["Positive"] + ratings["Negative"])
# avg_positive = owner_reindexed(ratings.groupby("Estimated_owners_short")["Positive_ratio"].mean() * 100).fillna(0)
# fig4 = px.bar(
#     avg_positive.reset_index(),
#     x="Estimated_owners_short",
#     y="Positive_ratio",
#     labels={"Estimated_owners_short": "Số lượng người sở hữu", "Positive_ratio": "Tỷ lệ review tích cực (%)"},
#     title="4) Tỷ lệ review tích cực trung bình theo nhóm số lượng người sở hữu",
# )


# fig4.add_hline(y=70, line_dash="dash", line_color="red")
# st.plotly_chart(fig4, width="stretch")

tag_with_base = game_tag_df.merge(base_df[['AppID', 'Positive', 'Negative']], on='AppID', how='inner')
tag_stats = tag_with_base.groupby('TagName').agg(
    GameCount=('AppID', 'nunique'),
    TotalPositive=('Positive', 'sum'),
    TotalNegative=('Negative', 'sum')
).reset_index()

# Tính tỷ lệ đánh giá tích cực cho mỗi tag
tag_stats['Positive_Ratio'] = (tag_stats['TotalPositive'] / (tag_stats['TotalPositive'] + tag_stats['TotalNegative']) * 100).fillna(0)

# Lấy top 20 tag có nhiều game nhất
top_20_tags = tag_stats.sort_values(by='GameCount', ascending=False).head(20)

fig11 = px.treemap(
    top_20_tags,
    path=[px.Constant("Tất cả Nhãn dán"), 'TagName'],
    values='GameCount',
    color='Positive_Ratio',
    color_continuous_scale='RdBu',
    labels={'Positive_Ratio': 'Tỷ lệ tích cực (%)'},
    title="4) Top 20 Tag phổ biến & Tỷ lệ đánh giá tích cực"
)
st.plotly_chart(fig11, width="stretch")

st.info("""
Phát triển game Multiplayer mang lại rủi ro rất cao về đánh giá của người dùng (do các vấn đề server, gian lận, cộng đồng toxic). 
Nếu muốn xây dựng một hồ sơ Nhà phát triển có độ uy tín cao với các "Overwhelmingly Positive" reviews, các Studio nên nhắm vào các thị trường ngách an toàn như 2D, Puzzle hoặc Cute/Cozy games, nơi cộng đồng người chơi có xu hướng bao dung và ủng hộ hơn.
""")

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

st.info("""
Action là thể loại cốt lõi và là xu hướng của game thủ toàn cầu. 
Nếu muốn làm game để scale-up lên hàng chục triệu bản, yếu tố Hành động là bắt buộc phải có. 
Việc chỉ gắn mác "Indie" sẽ giới hạn trần phát triển của dự án ở mức dưới 5 triệu bản.
""")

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

st.info("""
Dữ liệu chứng minh rằng các dự án nhắm tới doanh thu trên 1 triệu bản không thể chỉ dừng lại ở việc hỗ trợ tiếng Anh. Việc đầu tư ngân sách để dịch thuật sang các ngôn ngữ trọng điểm (như tiếng Trung, tiếng Tây Ban Nha, tiếng Nga...) là khoản đầu tư sinh lời cao và là yếu tố phân loại giữa một game Indie cục bộ và một dự án toàn cầu.
""")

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

st.info("""
Nền tảng Windows là điểm xuất phát an toàn và tối ưu chi phí cho giai đoạn ra mắt. 
Việc phát triển game sang Mac và Linux ngay từ đầu có thể gây lãng phí tài nguyên cho các Studio nhỏ. 
Tuy nhiên, khi vòng đời game kéo dài và tệp người dùng Windows đã bão hòa, việc mở rộng sang Mac và Linux là chiến lược tất yếu để gia tăng giá trị của sản phẩm.
""")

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

st.info("""
Thập kỷ qua là thời kỳ hoàng kim của các nhà phát triển độc lập. 
Việc hạ rào cản phát hành trên Steam đã kích thích nguồn cung khổng lồ. Tuy nhiên, sự gia tăng chóng mặt về số lượng tuyệt đối cũng cảnh báo một thị trường đang tiến tới điểm bão hòa, đòi hỏi các dự án mới phải có chất lượng vượt trội để nổi bật.
""")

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

st.info("""
Thể loại game Indie không chỉ gia tăng về số lượng mà đã thực sự tái cấu trúc lại thị phần của Steam. 
Đối với các nhà đầu tư dài hạn, RPG và Strategy là những danh mục an toàn vì chúng sở hữu một tệp người chơi trung thành, ít bị biến động bởi các trào lưu ngắn hạn như các thể loại khác.
""")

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

st.info("""
Khi ra quyết định đầu tư vào một dự án có vòng đời phát triển 2-3 năm, Heatmap này là kim chỉ nam. 
Rót vốn vào game Thể thao hay Đua xe trên Steam mang rủi ro thương mại rất cao do quy mô thị trường hẹp. 
Nếu mục tiêu là giảm thiểu rủi ro, sự kết hợp giữa yếu tố Hành động (Action) và mô hình sản xuất tinh gọn của Indie, kết hợp thêm yếu tố Phiêu lưu (Adventure) sẽ tạo ra một sản phẩm "đúng thị hiếu" và có xác suất thành công cao nhất.
""")