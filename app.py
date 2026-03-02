import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os

# ==========================================
# 1. ĐỌC DỮ LIỆU TỪ FILE CSV MỚI
# ==========================================
@st.cache_data
def load_data():
    file_path = 'du_lieu_quan_tri_dao_tao.csv'
    
    if not os.path.exists(file_path):
        st.error(f"⚠️ Không tìm thấy file '{file_path}'. Vui lòng chạy lại script Python để tạo dữ liệu!")
        return pd.DataFrame()
        
    df = pd.read_csv(file_path)
    return df

df = load_data()

if df.empty:
    st.stop()

# ==========================================
# 2. CẤU HÌNH TRANG & SIDEBAR (Phân quyền & Bộ lọc)
# ==========================================
st.set_page_config(page_title="Dashboard Quản Trị Đào Tạo", layout="wide", page_icon="🎓")
st.title("🎓 Dashboard Quản Trị Đào Tạo")

st.sidebar.header("🛠️ Tùy chỉnh & Phân quyền")
vai_tro = st.sidebar.radio("Đăng nhập với vai trò:", ("Lãnh đạo khoa", "Giảng viên", "Sinh viên"))

st.sidebar.markdown("---")
st.sidebar.subheader("📌 Bộ lọc Dữ liệu")

# Xử lý logic lọc dựa trên vai trò
if vai_tro == "Lãnh đạo khoa":
    st.sidebar.success("🔑 Quyền truy cập: Toàn bộ khoa")
    df_filtered = df.copy()
    
    # Lãnh đạo được chọn Năm học và Môn học
    nam_filter = st.sidebar.multiselect("Năm học:", options=sorted(df['Năm_Học'].unique()), default=sorted(df['Năm_Học'].unique()))
    df_filtered = df_filtered[df_filtered['Năm_Học'].isin(nam_filter)]
    
elif vai_tro == "Giảng viên":
    gv_list = df['Giảng_Viên'].dropna().unique()
    gv_duoc_chon = st.sidebar.selectbox("Tên giảng viên:", sorted(gv_list))
    st.sidebar.info(f"Hiển thị lớp do {gv_duoc_chon} phụ trách.")
    
    # Lọc các lớp do GV này dạy (bao gồm cả điểm trung bình Khoa/Trường của các lớp đó)
    df_filtered = df[df['Giảng_Viên'] == gv_duoc_chon]
    
else: # Sinh viên
    st.sidebar.info("Xem thông tin để đăng ký học phần.")
    # Sinh viên chọn trực tiếp Môn học và Năm muốn học
    nam_sv_chon = st.sidebar.selectbox("Năm học dự kiến:", sorted(df['Năm_Học'].unique(), reverse=True))
    df_filtered = df[df['Năm_Học'] == nam_sv_chon]

# Bộ lọc Môn học chung cho cả 3 vai trò
mon_hoc_list = ["Tất cả"] + list(df_filtered['Môn_Học'].unique())
mon_hoc_filter = st.sidebar.selectbox("📖 Môn học:", mon_hoc_list)

if mon_hoc_filter != "Tất cả":
    df_filtered = df_filtered[df_filtered['Môn_Học'] == mon_hoc_filter]

# ==========================================
# 3. HIỂN THỊ KPI (CHỈ SỐ VẬN HÀNH)
# ==========================================
st.markdown("### 📊 Các Chỉ Số Vận Hành Chính")
df_van_hanh = df_filtered[df_filtered['Nhóm_Chỉ_Tiêu'] == 'Chỉ số Vận hành']

if not df_van_hanh.empty:
    col1, col2, col3, col4 = st.columns(4)
    
    tong_sv = df_van_hanh[df_van_hanh['Chỉ_Tiêu_Đánh_Giá'] == 'Số lượng Sinh viên']['Kết_Quả'].sum()
    tong_lop = df_van_hanh[df_van_hanh['Chỉ_Tiêu_Đánh_Giá'] == 'Số Lớp học']['Kết_Quả'].sum()
    diem_tb = df_van_hanh[df_van_hanh['Chỉ_Tiêu_Đánh_Giá'] == 'Điểm Đánh giá TB']['Kết_Quả'].mean()
    ty_le_dat = df_van_hanh[df_van_hanh['Chỉ_Tiêu_Đánh_Giá'] == 'Tỷ lệ Đạt môn']['Kết_Quả'].mean() * 100

    col1.metric("Tổng Số Sinh Viên", f"{int(tong_sv):,}")
    col2.metric("Tổng Số Lớp Học", int(tong_lop))
    col3.metric("Điểm Đánh Giá TB", f"{diem_tb:.2f} / 8.0" if pd.notna(diem_tb) else "N/A")
    col4.metric("Tỷ Lệ Đạt Môn TB", f"{ty_le_dat:.1f}%" if pd.notna(ty_le_dat) else "N/A")
else:
    st.warning("Không có dữ liệu Vận hành cho bộ lọc này.")

st.markdown("---")

# ==========================================
# 4. BIỂU ĐỒ BAR CHARTS (Xu hướng theo năm)
# ==========================================
if vai_tro != "Sinh viên" and not df_van_hanh.empty:
    st.subheader("📈 Xu Hướng Lớp Học & Lượt Đăng Ký Theo Năm")
    
    chi_tieu_plot = ['Số lượng Sinh viên', 'Lượt Đăng ký', 'Số Lớp học']
    df_trend = df_van_hanh[df_van_hanh['Chỉ_Tiêu_Đánh_Giá'].isin(chi_tieu_plot)]
    
    if not df_trend.empty:
        df_agg = df_trend.groupby(['Năm_Học', 'Chỉ_Tiêu_Đánh_Giá'])['Kết_Quả'].sum().reset_index()
        fig_trend = px.bar(
            df_agg, x="Năm_Học", y="Kết_Quả", color="Chỉ_Tiêu_Đánh_Giá", 
            barmode="group", text_auto='.0f',
            color_discrete_sequence=['#2ecc71', '#3498db', '#f39c12'],
            labels={"Năm_Học": "Năm Học", "Kết_Quả": "Số lượng", "Chỉ_Tiêu_Đánh_Giá": "Chỉ tiêu"}
        )
        fig_trend.update_layout(height=350, xaxis_type='category')
        st.plotly_chart(fig_trend, use_container_width=True)
    st.markdown("---")

# ==========================================
# 5. BIỂU ĐỒ KHẢO SÁT GIẢNG DẠY (DUMBBELL PLOT)
# ==========================================
st.subheader("🎯 Kết Quả Khảo Sát Đánh Giá Giảng Dạy (Thang 8.0)")
df_khao_sat = df_filtered[df_filtered['Nhóm_Chỉ_Tiêu'] == 'Khảo sát Giảng dạy']

if not df_khao_sat.empty:
    # Tính trung bình điểm theo câu hỏi và đối tượng so sánh
    df_survey_agg = df_khao_sat.groupby(['Chỉ_Tiêu_Đánh_Giá', 'Đối_Tượng_So_Sánh'])['Kết_Quả'].mean().reset_index()
    
    fig_dumbbell = go.Figure()
    cau_hoi_list = df_survey_agg['Chỉ_Tiêu_Đánh_Giá'].unique()

    # 5.1. Vẽ đường ngang (thanh xám) kết nối min-max
    for ch in cau_hoi_list:
        df_ch = df_survey_agg[df_survey_agg['Chỉ_Tiêu_Đánh_Giá'] == ch]
        fig_dumbbell.add_trace(go.Scatter(
            x=[df_ch['Kết_Quả'].min(), df_ch['Kết_Quả'].max()],
            y=[ch, ch],
            mode='lines',
            line=dict(color='#e0e0e0', width=4),
            showlegend=False,
            hoverinfo='skip'
        ))

    # 5.2. Vẽ điểm chấm cho từng đối tượng
    color_map = {"Trung bình Khoa": "#95a5a6", "Trung bình Trường": "#bdc3c7"}
    
    for doi_tuong in df_survey_agg['Đối_Tượng_So_Sánh'].unique():
        df_dt = df_survey_agg[df_survey_agg['Đối_Tượng_So_Sánh'] == doi_tuong]
        
        # Nếu là giảng viên cụ thể, tô màu xanh rực rỡ để làm nổi bật
        color = color_map.get(doi_tuong, "#2980b9") 
        size = 12 if doi_tuong in color_map else 16 # Làm chấm của GV to hơn chút
        
        fig_dumbbell.add_trace(go.Scatter(
            x=df_dt['Kết_Quả'],
            y=df_dt['Chỉ_Tiêu_Đánh_Giá'],
            mode='markers+text',
            name=doi_tuong,
            marker=dict(size=size, color=color, line=dict(width=1, color='white')),
            text=df_dt['Kết_Quả'].round(1),
            textposition="top center",
            textfont=dict(size=11, color=color)
        ))

    fig_dumbbell.update_layout(
        xaxis=dict(range=[5.5, 8.5], title="Điểm Đánh Giá (Tối đa 8.0)", dtick=0.5),
        yaxis=dict(title="", autorange="reversed"), # Đảo ngược trục Y để câu hỏi số 1 lên đầu
        height=500,
        margin=dict(l=20, r=20, t=40, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, title="Chú giải: "),
        plot_bgcolor='white'
    )
    
    # Thêm grid line cho dễ nhìn
    fig_dumbbell.update_xaxes(showgrid=True, gridwidth=1, gridcolor='#f0f0f0')
    
    st.plotly_chart(fig_dumbbell, use_container_width=True)
else:
    st.info("💡 Không có dữ liệu khảo sát phù hợp với các bộ lọc hiện tại.")