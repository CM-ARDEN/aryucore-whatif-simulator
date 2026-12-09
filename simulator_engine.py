import io
import numpy as np
import pandas as pd


def generate_sample_data() -> pd.DataFrame:
    """Vitrin demo modu için örnek 6 aylık klinik/hizmet işletmesi verisi üretir."""
    data = [
        ("2026-01", "Standart Hizmet", 1500, 140, 350, 95000),
        ("2026-01", "İleri İşlem", 4200, 45, 1100, 65000),
        ("2026-02", "Standart Hizmet", 1500, 132, 350, 95000),
        ("2026-02", "İleri İşlem", 4200, 48, 1100, 65000),
        ("2026-03", "Standart Hizmet", 1550, 155, 360, 98000),
        ("2026-03", "İleri İşlem", 4300, 52, 1150, 67000),
        ("2026-04", "Standart Hizmet", 1550, 160, 360, 98000),
        ("2026-04", "İleri İşlem", 4300, 50, 1150, 67000),
        ("2026-05", "Standart Hizmet", 1600, 150, 380, 102000),
        ("2026-05", "İleri İşlem", 4500, 55, 1200, 70000),
        ("2026-06", "Standart Hizmet", 1600, 165, 380, 102000),
        ("2026-06", "İleri İşlem", 4500, 58, 1200, 70000),
    ]
    return pd.DataFrame(
        data,
        columns=[
            "Ay",
            "Kategori",
            "Birim_Fiyat",
            "Satis_Adedi",
            "Degisken_Maliyet_Birim",
            "Sabit_Gider_Payi",
        ],
    )


def validate_and_prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Yüklenen tablodaki temel sütunları doğrular ve satır bazlı finansal metrikleri ekler."""
    required_cols = {
        "Ay",
        "Kategori",
        "Birim_Fiyat",
        "Satis_Adedi",
        "Degisken_Maliyet_Birim",
        "Sabit_Gider_Payi",
    }
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Eksik sütunlar bulundu: {', '.join(missing)}")

    clean_df = df.copy()
    numeric_cols = [
        "Birim_Fiyat",
        "Satis_Adedi",
        "Degisken_Maliyet_Birim",
        "Sabit_Gider_Payi",
    ]
    for col in numeric_cols:
        clean_df[col] = pd.to_numeric(clean_df[col], errors="coerce").fillna(0.0)

    clean_df["Ciro"] = clean_df["Birim_Fiyat"] * clean_df["Satis_Adedi"]
    clean_df["Toplam_Degisken_Maliyet"] = (
        clean_df["Degisken_Maliyet_Birim"] * clean_df["Satis_Adedi"]
    )
    clean_df["Net_Kar"] = (
        clean_df["Ciro"]
        - clean_df["Toplam_Degisken_Maliyet"]
        - clean_df["Sabit_Gider_Payi"]
    )
    return clean_df


def run_what_if_simulation(
    df: pd.DataFrame,
    price_change_pct: float,
    volume_change_pct: float,
    var_cost_change_pct: float,
    fixed_cost_delta: float,
    initial_cash: float = 250000.0,
    n_simulations: int = 1000,
) -> dict:
    """
    Aylık karşılaştırma, kümülatif nakit akışı (runway), kategori kırılımı,
    duyarlılık matrisi ve Monte Carlo olasılık dağılımı üretir.
    """
    price_mult = 1.0 + (price_change_pct / 100.0)
    vol_mult = 1.0 + (volume_change_pct / 100.0)
    var_mult = 1.0 + (var_cost_change_pct / 100.0)

    sim_rows = df.copy()
    n_months = max(1, sim_rows["Ay"].nunique())
    n_rows_per_month = max(1, len(sim_rows) / n_months)

    sim_rows["Simule_Ciro"] = sim_rows["Ciro"] * price_mult * vol_mult
    sim_rows["Simule_Degisken"] = (
        sim_rows["Toplam_Degisken_Maliyet"] * var_mult * vol_mult
    )
    sim_rows["Simule_Sabit"] = np.maximum(
        0.0, sim_rows["Sabit_Gider_Payi"] + (fixed_cost_delta / n_rows_per_month)
    )
    sim_rows["Simule_Kar"] = (
        sim_rows["Simule_Ciro"]
        - sim_rows["Simule_Degisken"]
        - sim_rows["Simule_Sabit"]
    )

    category_summary = (
        sim_rows.groupby("Kategori", as_index=False)
        .agg(
            Mevcut_Ciro=("Ciro", "sum"),
            Simule_Ciro=("Simule_Ciro", "sum"),
            Mevcut_Kar=("Net_Kar", "sum"),
            Simule_Kar=("Simule_Kar", "sum"),
        )
        .sort_values("Simule_Kar", ascending=False)
    )

    monthly_base = (
        df.groupby("Ay", as_index=False)
        .agg(
            Mevcut_Ciro=("Ciro", "sum"),
            Mevcut_Degisken=("Toplam_Degisken_Maliyet", "sum"),
            Mevcut_Sabit=("Sabit_Gider_Payi", "sum"),
            Mevcut_Kar=("Net_Kar", "sum"),
            Toplam_Adet=("Satis_Adedi", "sum"),
        )
        .sort_values("Ay")
    )

    monthly_base["Simule_Ciro"] = monthly_base["Mevcut_Ciro"] * price_mult * vol_mult
    monthly_base["Simule_Degisken"] = (
        monthly_base["Mevcut_Degisken"] * var_mult * vol_mult
    )
    monthly_base["Simule_Sabit"] = np.maximum(
        0.0, monthly_base["Mevcut_Sabit"] + fixed_cost_delta
    )
    monthly_base["Simule_Kar"] = (
        monthly_base["Simule_Ciro"]
        - monthly_base["Simule_Degisken"]
        - monthly_base["Simule_Sabit"]
    )

    monthly_base["Mevcut_Kasa"] = initial_cash + monthly_base["Mevcut_Kar"].cumsum()
    monthly_base["Simule_Kasa"] = initial_cash + monthly_base["Simule_Kar"].cumsum()

    avg_monthly_sim_profit = monthly_base["Simule_Kar"].mean()
    if avg_monthly_sim_profit >= 0:
        runway_text = "Sınırsız (Pozitif)"
    else:
        burn_rate = abs(avg_monthly_sim_profit)
        runway_months = initial_cash / burn_rate if burn_rate > 0 else 999
        runway_text = f"{runway_months:.1f} Ay"

    avg_sim_rev = monthly_base["Simule_Ciro"].mean()
    avg_sim_var = monthly_base["Simule_Degisken"].mean()
    avg_sim_fixed = monthly_base["Simule_Sabit"].mean()

    contribution_margin_ratio = (
        (avg_sim_rev - avg_sim_var) / avg_sim_rev if avg_sim_rev > 0 else 0.0
    )
    breakeven_revenue = (
        avg_sim_fixed / contribution_margin_ratio
        if contribution_margin_ratio > 0
        else np.nan
    )

    price_grid = [-10, 0, 10, 15, 20, 30]
    volume_grid = [-25, -15, -8, 0, 10, 20]
    base_rev_sum = monthly_base["Mevcut_Ciro"].sum()
    base_var_sum = monthly_base["Mevcut_Degisken"].sum() * var_mult
    sim_fixed_sum = monthly_base["Simule_Sabit"].sum()

    heatmap_z = []
    for v_pct in volume_grid:
        row_vals = []
        v_m = 1.0 + (v_pct / 100.0)
        for p_pct in price_grid:
            p_m = 1.0 + (p_pct / 100.0)
            net_p = (base_rev_sum * p_m * v_m) - (base_var_sum * v_m) - sim_fixed_sum
            row_vals.append(round(net_p, 0))
        heatmap_z.append(row_vals)

    rng = np.random.default_rng(42)
    base_total_rev = monthly_base["Simule_Ciro"].sum()
    base_total_var = monthly_base["Simule_Degisken"].sum()
    base_total_fixed = monthly_base["Simule_Sabit"].sum()

    vol_shocks = rng.normal(1.0, 0.08, size=n_simulations)
    cost_shocks = rng.normal(1.0, 0.06, size=n_simulations)

    simulated_period_profits = (
        (base_total_rev * vol_shocks)
        - (base_total_var * vol_shocks * cost_shocks)
        - base_total_fixed
    )

    profit_probability = float(np.mean(simulated_period_profits > 0) * 100.0)

    return {
        "monthly": monthly_base,
        "category": category_summary,
        "base_total_profit": float(monthly_base["Mevcut_Kar"].sum()),
        "sim_total_profit": float(monthly_base["Simule_Kar"].sum()),
        "ending_cash": float(monthly_base["Simule_Kasa"].iloc[-1]),
        "runway_text": runway_text,
        "breakeven_revenue": float(breakeven_revenue) if not np.isnan(breakeven_revenue) else None,
        "avg_sim_revenue": float(avg_sim_rev),
        "mc_profits": simulated_period_profits,
        "profit_probability": profit_probability,
        "p10_profit": float(np.percentile(simulated_period_profits, 10)),
        "p90_profit": float(np.percentile(simulated_period_profits, 90)),
        "heatmap_x": [f"%{p:+d}" if p != 0 else "%0" for p in price_grid],
        "heatmap_y": [f"%{v:+d}" if v != 0 else "%0" for v in volume_grid],
        "heatmap_z": heatmap_z,
    }


def export_report_excel(results: dict) -> bytes:
    """Simülasyon özetini çok sayfalı temiz bir Excel raporu olarak üretir."""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        results["monthly"].to_excel(writer, sheet_name="Aylik_Nakit_ve_Kar", index=False)
        results["category"].to_excel(writer, sheet_name="Kategori_Analizi", index=False)
        heatmap_df = pd.DataFrame(
            results["heatmap_z"],
            index=[f"Hacim {y}" for y in results["heatmap_y"]],
            columns=[f"Fiyat {x}" for x in results["heatmap_x"]],
        )
        heatmap_df.to_excel(writer, sheet_name="Duyarlilik_Matrisi")
    return output.getvalue()