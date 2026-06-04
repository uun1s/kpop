# Kpop.py
import streamlit as st
from pymongo import MongoClient
import pandas as pd
import altair as alt

# 🌟 雲端自動防錯：內建備用實證大數據
DEFAULT_CONCERTS = [
    {"concert_id": 1, "concert_name": "BLACKPINK《BORN PINK》高雄站", "attendance": 70000, "duration_days": 2, "year": 2023, "start_date": "2023-03-18", "end_date": "2023-03-19"},
    {"concert_id": 2, "concert_name": "Golden Wave in Taiwan K-pop 拼盤演唱會", "attendance": 40000, "duration_days": 1, "year": 2024, "start_date": "2024-04-13", "end_date": "2024-04-13"},
    {"concert_id": 3, "concert_name": "BLACKPINK 世界巡迴演唱會高雄站", "attendance": 60000, "duration_days": 2, "year": 2025, "start_date": "2025-10-18", "end_date": "2025-10-19"},
    {"concert_id": 4, "concert_name": "TWICE 世界巡迴演唱會高雄站", "attendance": 120000, "duration_days": 2, "year": 2025, "start_date": "2025-11-22", "end_date": "2025-11-23"}
]

DEFAULT_ACCOMMODATIONS = {
    "concert_price_premium": 5500,
    "quarterly_data": [
        {"year": 2023, "occupancy_rate": 53.49},
        {"year": 2024, "occupancy_rate": 58.25},
        {"year": 2025, "occupancy_rate": 67.64}
    ]
}

DEFAULT_STATION_FARES = [
    {"from_station": "台北", "single_fare": 1490},
    {"from_station": "板橋", "single_fare": 1460},
    {"from_station": "桃園", "single_fare": 1330},
    {"from_station": "新竹", "single_fare": 1200},
    {"from_station": "台中", "single_fare": 790},
    {"from_station": "台南", "single_fare": 140}
]

DEFAULT_MRT_TRAFFIC = {
    1: {"actual_mrt_day_traffic": 256252, "baseline_day_traffic": 123500},
    2: {"actual_mrt_day_traffic": 244195, "baseline_day_traffic": 154683},
    3: {"actual_mrt_day_traffic": 225000, "baseline_day_traffic": 160000},
    4: {"actual_mrt_day_traffic": 351267, "baseline_day_traffic": 160119} # TWICE 12月最新大數據
}

# 全域資料庫連線定義與防錯判定 (已修正移除舊版不支援的 timeout 參數)
@st.cache_resource
def check_db_connection():
    try:
        client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=1500)
        client.server_info() # 測試是否能真正連通本機 MongoDB
        return client["Kpop"], True
    except Exception:
        return None, False

db, is_db_connected = check_db_connection()

st.title("高雄 K-pop 演唱會經濟效益計算機")
st.write("數據來源：高雄觀光局, 台灣高鐵, 高雄捷運, 高雄市政府, Live Nation Taiwan 理想國")

if not is_db_connected:
    st.info("💡 提示：目前運行於雲端展示模式，已自動啟用內建實證大數據核心。")

# 1. 選擇演唱會場次
if is_db_connected:
    concert_docs = list(db.concerts.find())
    concert_list = [doc["concert_name"] for doc in concert_docs]
else:
    concert_list = [item["concert_name"] for item in DEFAULT_CONCERTS]

selected_concert_name = st.selectbox("🎯 請選擇要評估的演唱會：", concert_list)

if is_db_connected:
    current_concert = db.concerts.find_one({"concert_name": selected_concert_name})
else:
    current_concert = next(item for item in DEFAULT_CONCERTS if item["concert_name"] == selected_concert_name)

if current_concert is not None:
    attendance = current_concert["attendance"]
    duration_days = current_concert["duration_days"]
    concert_year = current_concert["year"]
    concert_id = current_concert["concert_id"]
    
    start_date = current_concert["start_date"]
    end_date = current_concert["end_date"]
    date_display = start_date if start_date == end_date else f"{start_date} ～ {end_date}"
    st.write(f"📊 人數： {attendance:,} 人 舉辦日期： {date_display}")
else:
    st.error("❌ 無法讀取資料核心！")
    st.stop()

# 2. 獲取高鐵出發車站選單
available_stations = [fare["from_station"] for fare in DEFAULT_STATION_FARES]
selected_station = st.selectbox("🚄 請選擇外縣市歌迷主要出發車站：", available_stations)

# 3. 調整控制桿參數
out_of_town_ratio = st.slider("外縣市粉絲比例 (%)", 10, 100, 75) / 100
stay_overnight_ratio = st.slider("外縣市粉絲留宿率 (%)", 10, 100, 60) / 100
pier2_visit_ratio = st.slider("🎤 順道觀光「駁二特區」的粉絲比例 (%)", 10, 100, 50) / 100

# 4. 精密公式運算核心
if st.button("計算"):
    # A. 住宿大數據調取
    if is_db_connected:
        hotel_doc = db.accommodations.find_one({"category": "高雄市整體觀光旅館"})
        try:
            hotel_year_data = next(item for item in hotel_doc["quarterly_data"] if item["year"] == concert_year)
        except StopIteration:
            hotel_year_data = hotel_doc["quarterly_data"][-1]
        official_occupancy = hotel_year_data["occupancy_rate"]
        room_premium_price = hotel_doc["concert_price_premium"]
    else:
        try:
            hotel_year_data = next(item for item in DEFAULT_ACCOMMODATIONS["quarterly_data"] if item["year"] == concert_year)
        except StopIteration:
            hotel_year_data = DEFAULT_ACCOMMODATIONS["quarterly_data"][-1]
        official_occupancy = hotel_year_data["occupancy_rate"]
        room_premium_price = DEFAULT_ACCOMMODATIONS["concert_price_premium"]
    
    # B. 交通與捷運大數據調取
    station_fare_info = next(item for item in DEFAULT_STATION_FARES if item["from_station"] == selected_station)
    real_hsr_round_trip = station_fare_info["single_fare"] * 2
    
    if is_db_connected:
        mrt_doc = db.transportations.find_one({"transport_type": "捷運"})
        mrt_traffic_data = next(item for item in mrt_doc["concert_weekend_traffic"] if item["concert_id"] == concert_id)
        avg_mrt_fare = mrt_doc["avg_ticket_fare"]
    else:
        mrt_traffic_data = DEFAULT_MRT_TRAFFIC[concert_id]
        avg_mrt_fare = 35

    mrt_growth_passengers = mrt_traffic_data["actual_mrt_day_traffic"] - mrt_traffic_data["baseline_day_traffic"]
    
    # C. 風景區人均花費設定
    avg_spending_pier2 = 600
    avg_spending_stadium = 150
    
    # 三大核心精密產值公式計算
    revenue_hotel = attendance * stay_overnight_ratio * room_premium_price * duration_days * (official_occupancy / 100)
    
    revenue_hsr = attendance * out_of_town_ratio * real_hsr_round_trip
    revenue_mrt = mrt_growth_passengers * avg_mrt_fare * duration_days
    revenue_transport = revenue_hsr + revenue_mrt
    
    revenue_pier2 = attendance * out_of_town_ratio * pier2_visit_ratio * avg_spending_pier2
    revenue_stadium = attendance * out_of_town_ratio * avg_spending_stadium
    revenue_tourism = revenue_pier2 + revenue_stadium
    
    grand_total_revenue = revenue_hotel + revenue_transport + revenue_tourism

    # 5. 前端指標輸出與「淺灰色小字公式」排版
    st.write(f"### 💰 演唱會可帶來的產值評估")
    
    st.metric("🏨 預估住宿總產值", f"NT$ {revenue_hotel:,.0f}")
    st.caption(f"↳ 演唱會人數 {attendance:,} 人  ×  留宿率 {int(stay_overnight_ratio*100)}％ × 房價＄{room_premium_price:,} ×  {duration_days} 天  × 官方住房率 {official_occupancy}%")
    st.write("") 
    
    st.metric("🚇 預估交通運輸營收 (含高鐵與捷運增量)", f"NT$ {revenue_transport:,.0f}")
    st.caption(f"↳ [演唱會人數 {attendance:,} 人  × 外縣市比例 {int(out_of_town_ratio*100)}％ × 高鐵來回票＄ {real_hsr_round_trip:,}] ＋ [高捷淨增量人次 {mrt_growth_passengers:,} 人 × 捷運票價＄{avg_mrt_fare} × {duration_days} 天]")
    st.write("") 
    
    st.metric("🛍️ 預估周邊觀光消費額", f"NT$ {revenue_tourism:,.0f}")
    st.caption(f"↳ 演唱會人數 {attendance:,} 人  × 外縣市比例 {int(out_of_town_ratio*100)}％ × [駁二順遊率 {int(pier2_visit_ratio*100)}％ × 駁二人均花費 ＄{avg_spending_pier2} ]")
    st.write("") 
    
    # 建立捷運運量對比資料表
    mrt_chart_df = pd.DataFrame({
        "指標": ["常態搭乘人次", "演唱會期間搭乘人次"],
        "搭乘人次": [mrt_traffic_data['baseline_day_traffic'], mrt_traffic_data['actual_mrt_day_traffic']]
    })
    mrt_chart_df = mrt_chart_df.sort_values(by="搭乘人次", ascending=True)
        
    st.write("### 📊 高雄捷運人流狀況")
    
    # 繪製橫向柱狀圖（淺藍與深紅配色）
    chart = alt.Chart(mrt_chart_df).mark_bar().encode(
        x=alt.X('搭乘人次:Q', axis=alt.Axis(title=None, labelColor='black')), 
        y=alt.Y(
            '指標:N', 
            sort=alt.EncodingSortField(field="搭乘人次", order="ascending"), 
            axis=alt.Axis(title=None, labelColor='black'),
            scale=alt.Scale(paddingInner=0.3)
        ), 
        color=alt.Color(
            '指標:N',
            scale=alt.Scale(
                domain=["常態搭乘人次", "演唱會期間搭乘人次"],
                range=["#79bddf", "#b80a0a"] 
            ),
            legend=None
        ),
        tooltip=['搭乘人次:Q']
    ).properties(
        height=alt.Step(45)
    )
    
    text = chart.mark_text(
        align='left',
        baseline='middle',
        dx=8, 
        color='black',
        fontSize=12,
        fontWeight='bold'
    ).encode(
        text=alt.Text('搭乘人次:Q', format=',')
    )
    
    final_chart = (chart + text).configure_axis(
        labelFontSize=12,
        grid=False               
    ).configure_view(
        strokeWidth=0            
    )
    
    st.altair_chart(final_chart, use_container_width=True)
    st.write("")
    
    # 6. 結論與總產值（置中大底框 + #dd0000深紅字）
    st.markdown(
        f"""
        <div style="
            text-align: center; 
            margin: 35px auto 15px auto; 
            display: block; 
            width: 100%;">
            <div style="
                background-color: #f0f2f6; 
                padding: 20px 40px; 
                border-radius: 8px; 
                display: inline-block;
                min-width: 65%;
                box-shadow: 0px 1px 3px rgba(0,0,0,0.05);">
                <span style="color: #dd0000; font-size: 26px; font-weight: bold; font-family: sans-serif;">
                    📊 預估經濟效益： NT$ {grand_total_revenue:,.0f} 元
                </span>
            </div>
        </div>
        """, 
        unsafe_allow_html=True
    )