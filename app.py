import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from simulator_engine import (
    export_report_excel,
    generate_sample_data,
    run_what_if_simulation,
    validate_and_prepare,
)

st.set_page_config(
    page_title="ARYU | What-If Kârlılık ve Nakit Akışı Simülatörü",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.8rem; padding-bottom: 2.5rem; }
    .aryu-badge {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 6px;
        background-color: #0F2942;
        color: #60A5FA;
        font-size: 0.78rem;
        font-weight: 600;
        letter-spacing: 0.05em;
        margin-bottom: 0.4rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "price_pct" not in st.session_state:
    st.session_state.price_pct = 15
if "volume_pct" not in st.session_state:
    st.session_state.volume_pct = -8
if "var_cost_pct" not in st.session_state:
    st.session_state.var_cost_pct = 10
if "fixed_delta" not in st.session_state:
    st.session_state.fixed_delta = 25000


def apply_preset(price: int, volume: int, var_cost: int, fixed: int) -> None:
    st.session_state.price_pct = price
    st.session_state.volume_pct = volume
    st.session_state.var_cost_pct = var_cost
    st.session_state.fixed_delta = fixed


st.markdown('<div class="aryu-badge">ARYU DATA SCIENCE & ANALYTICS</div>', unsafe_allow_html=True)
st.title('"Ne Olursa Ne Olur?" Kârlılık ve Nakit Akışı Simülatörü')
st.caption(
    "Verileriniz hiçbir sunucuda saklanmaz; yalnızca tarayıcı oturumunuzda işlenir. "
    "Kendi Excel/CSV dosyanızı yükleyin veya hazır senaryolarla finansal dayanıklılığınızı test edin."
)

with st.sidebar:
    st.header("1. Veri Kaynağı")
    uploaded_file = st.file_uploader(
        "Gelir-Gider Tablosu (CSV veya XLSX)",
        type=["csv", "xlsx"],
        help="Sütunlar: Ay, Kategori, Birim_Fiyat, Satis_Adedi, Degisken_Maliyet_Birim, Sabit_Gider_Payi",
    )

    sample_df = generate_sample_data()
    csv_template = sample_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Örnek Şablonu İndir (CSV)",
        data=csv_template,
        file_name="aryu_whatif_sablon.csv",
        mime="text/csv",
        use_container_width=True,
    )

    st.divider()
    st.header("2. Kasa & Senaryo Kontrolü")
    initial_cash = st.number_input(
        "Mevcut Başlangıç Kasası (₺)",
        min_value=0,
        max_value=50000000,
        value=250000,
        step=25000,
        help="Nakit dayanma süresi (runway) hesabı için başlangıç nakit rezerviniz.",
    )

    st.slider("Fiyat Değişimi (%)", min_value=-30, max_value=50, step=1, key="price_pct")
    st.slider("Satış / Müşteri Hacmi (%)", min_value=-50, max_value=50, step=1, key="volume_pct")
    st.slider("Birim Malzeme/Değişken Maliyet (%)", min_value=-20, max_value=60, step=1, key="var_cost_pct")
    st.number_input(
        "Aylık Sabit Gider Farkı (₺)",
        min_value=-500000,
        max_value=1000000,
        step=5000,
        key="fixed_delta",
        help="Yeni personel maaşı/kira artışını (+) ya da tasarrufu (-) olarak girin.",
    )

try:
    if uploaded_file is not None:
        raw_df = pd.read_csv(uploaded_file) if uploaded_file.name.endswith(".csv") else pd.read_excel(uploaded_file)
        st.info(f"Yüklenen dosya işleniyor: **{uploaded_file.name}**")
    else:
        raw_df = sample_df
        st.info("Şu an **Örnek İşletme Verisi** ile simülasyon görüntüleniyor. Sol menüden kendi dosyanızı yükleyebilirsiniz.")

    prepared_df = validate_and_prepare(raw_df)
except Exception as exc:
    st.error(f"Dosya okunurken hata oluştu: {exc}")
    st.stop()

st.markdown("**Hızlı Senaryo Testleri:**")
btn_col1, btn_col2, btn_col3, btn_col4 = st.columns(4)
with btn_col1:
    st.button(
        "Enflasyon Koruması (+%20 Zam)",
        on_click=apply_preset,
        args=(20, -10, 18, 30000),
        use_container_width=True,
    )
with btn_col2:
    st.button(
        "Agresif Büyüme (+%25 Hacim)",
        on_click=apply_preset,
        args=(5, 25, 8, 60000),
        use_container_width=True,
    )
with btn_col3:
    st.button(
        "Kriz / Daralma (-%30 Hacim)",
        on_click=apply_preset,
        args=(-5, -30, 15, 0),
        use_container_width=True,
    )
with btn_col4:
    st.button(
        "Sıfırla (Mevcut Durum)",
        on_click=apply_preset,
        args=(0, 0, 0, 0),
        use_container_width=True,
    )

results = run_what_if_simulation(
    df=prepared_df,
    price_change_pct=st.session_state.price_pct,
    volume_change_pct=st.session_state.volume_pct,
    var_cost_change_pct=st.session_state.var_cost_pct,
    fixed_cost_delta=st.session_state.fixed_delta,
    initial_cash=initial_cash,
)

st.divider()

profit_diff = results["sim_total_profit"] - results["base_total_profit"]
k1, k2, k3, k4, k5 = st.columns(5)

k1.metric("Mevcut Dönem Kârı", f"{results['base_total_profit']:,.0f} ₺")
k2.metric("Simüle Edilen Kâr", f"{results['sim_total_profit']:,.0f} ₺", delta=f"{profit_diff:,.0f} ₺")
k3.metric("Dönem Sonu Kasa", f"{results['ending_cash']:,.0f} ₺")
k4.metric("Nakit Dayanma (Runway)", results["runway_text"])
k5.metric("Kârda Kalma Olasılığı", f"%{results['profit_probability']:.1f}")

tab1, tab2, tab3 = st.tabs([
    "1. Kârlılık & Nakit Akışı Eğrileri",
    "2. Duyarlılık Matrisi & Kategori Kırılımı",
    "3. Olasılık Dağılımı (Monte Carlo) & Rapor",
])

monthly_df = results["monthly"]

with tab1:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Aylık Net Kâr Karşılaştırması")
        fig_line = go.Figure()
        fig_line.add_trace(
            go.Scatter(
                x=monthly_df["Ay"],
                y=monthly_df["Mevcut_Kar"],
                mode="lines+markers",
                name="Mevcut Durum",
                line=dict(color="#94A3B8", width=2.5, dash="dash"),
            )
        )
        fig_line.add_trace(
            go.Scatter(
                x=monthly_df["Ay"],
                y=monthly_df["Simule_Kar"],
                mode="lines+markers",
                name="Yeni Senaryo",
                line=dict(color="#2563EB", width=3.5),
            )
        )
        fig_line.add_hline(y=0, line_dash="dot", line_color="#EF4444", annotation_text="Zarar Sınırı (0 ₺)")
        fig_line.update_layout(
            template="plotly_dark",
            height=370,
            margin=dict(l=20, r=20, t=30, b=20),
            yaxis_title="Net Kâr (₺)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig_line, use_container_width=True)

    with c2:
        st.subheader("Kümülatif Kasa (Nakit Rezervi) Seyri")
        fig_cash = go.Figure()
        fig_cash.add_trace(
            go.Scatter(
                x=monthly_df["Ay"],
                y=monthly_df["Mevcut_Kasa"],
                mode="lines+markers",
                name="Mevcut Kasa",
                line=dict(color="#94A3B8", width=2.5, dash="dash"),
            )
        )
        fig_cash.add_trace(
            go.Scatter(
                x=monthly_df["Ay"],
                y=monthly_df["Simule_Kasa"],
                mode="lines+markers",
                name="Simüle Kasa",
                fill="tozeroy",
                fillcolor="rgba(37, 99, 235, 0.15)",
                line=dict(color="#10B981", width=3.5),
            )
        )
        fig_cash.add_hline(y=0, line_dash="dot", line_color="#EF4444", annotation_text="Nakit Tükenme Sınırı")
        fig_cash.update_layout(
            template="plotly_dark",
            height=370,
            margin=dict(l=20, r=20, t=30, b=20),
            yaxis_title="Kasadaki Nakit (₺)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig_cash, use_container_width=True)

with tab2:
    h1, h2 = st.columns([3, 2])
    with h1:
        st.subheader("Fiyat – Hacim Duyarlılık Matrisi (Dönem Net Kârı)")
        fig_heat = go.Figure(
            data=go.Heatmap(
                z=results["heatmap_z"],
                x=results["heatmap_x"],
                y=results["heatmap_y"],
                colorscale="RdYlGn",
                zmid=0,
                text=[[f"{val:,.0f} ₺" for val in row] for row in results["heatmap_z"]],
                texttemplate="%{text}",
                hovertemplate="Fiyat Değişimi: %{x}<br>Hacim Değişimi: %{y}<br>Net Kâr: %{text}<extra></extra>",
            )
        )
        fig_heat.update_layout(
            template="plotly_dark",
            height=400,
            margin=dict(l=20, r=20, t=30, b=20),
            xaxis_title="Fiyat Değişimi (%)",
            yaxis_title="Satış / Müşteri Hacmi Değişimi (%)",
        )
        st.plotly_chart(fig_heat, use_container_width=True)

    with h2:
        st.subheader("Hizmet / Kategori Bazlı Kâr Katkısı")
        cat_df = results["category"]
        fig_bar = go.Figure()
        fig_bar.add_trace(
            go.Bar(
                x=cat_df["Kategori"],
                y=cat_df["Mevcut_Kar"],
                name="Mevcut Kâr",
                marker_color="#64748B",
            )
        )
        fig_bar.add_trace(
            go.Bar(
                x=cat_df["Kategori"],
                y=cat_df["Simule_Kar"],
                name="Simüle Kâr",
                marker_color="#2563EB",
            )
        )
        fig_bar.update_layout(
            template="plotly_dark",
            barmode="group",
            height=400,
            margin=dict(l=20, r=20, t=30, b=20),
            yaxis_title="Net Kâr (₺)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig_bar, use_container_width=True)

with tab3:
    m1, m2 = st.columns([3, 2])
    with m1:
        st.subheader("Belirsizlik Altında Kâr Dağılımı (1.000 Monte Carlo Senaryosu)")
        fig_hist = go.Figure()
        fig_hist.add_trace(
            go.Histogram(
                x=results["mc_profits"],
                nbinsx=35,
                marker_color="#3B82F6",
                opacity=0.85,
            )
        )
        fig_hist.add_vline(x=0, line_dash="dash", line_color="#EF4444", annotation_text="Başabaş (0 ₺)")
        fig_hist.update_layout(
            template="plotly_dark",
            height=360,
            margin=dict(l=20, r=20, t=30, b=20),
            xaxis_title="Dönem Sonu Net Kâr (₺)",
            yaxis_title="Senaryo Sayısı",
        )
        st.plotly_chart(fig_hist, use_container_width=True)

    with m2:
        st.subheader("Yönetici Özeti & Excel Çıktısı")
        if results["breakeven_revenue"]:
            st.metric("Aylık Kritik Başabaş Cirosu", f"{results['breakeven_revenue']:,.0f} ₺")
        st.write(f"- **En Kötü %10 Olasılık (P10):** {results['p10_profit']:,.0f} ₺")
        st.write(f"- **En İyi %10 Olasılık (P90):** {results['p90_profit']:,.0f} ₺")

        excel_bytes = export_report_excel(results)
        st.download_button(
            label="Tam Simülasyon Raporunu İndir (XLSX)",
            data=excel_bytes,
            file_name="aryu_whatif_simulasyon_raporu.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

st.subheader("Otomatik Karar Özeti")
if results["breakeven_revenue"]:
    margin_safety = ((results["avg_sim_revenue"] - results["breakeven_revenue"]) / results["avg_sim_revenue"]) * 100
    if margin_safety > 0:
        st.success(
            f"Yeni senaryoda aylık ortalama cironuz ({results['avg_sim_revenue']:,.0f} ₺), "
            f"kritik başabaş sınırının ({results['breakeven_revenue']:,.0f} ₺) **%{margin_safety:.1f} üzerinde** kalıyor. "
            f"Dönem sonunda kasadaki nakdiniz **{results['ending_cash']:,.0f} ₺** seviyesine ulaşıyor."
        )
    else:
        st.warning(
            f"Dikkat: Yeni senaryoda aylık ortalama cironuz ({results['avg_sim_revenue']:,.0f} ₺), "
            f"kritik başabaş sınırının ({results['breakeven_revenue']:,.0f} ₺) **%{abs(margin_safety):.1f} altında** kalıyor. "
            f"Mevcut kasa rezerviyle nakit dayanma süreniz: **{results['runway_text']}**."
        )

st.divider()
with st.expander("Yüklenen / Aktif Veri Tablosunu İncele"):
    st.dataframe(prepared_df, use_container_width=True, hide_index=True)