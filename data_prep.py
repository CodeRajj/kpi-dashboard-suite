"""
Executive KPI Dashboard Suite — Data Preparation
Author: Rajvirsinh Rathod
Description: Python data pipeline that prepares, cleans, and structures multi-source
             operational data for the 15-dashboard Power BI suite built at Ishitva Robotics.
             This script handles extraction, joins, and metric computation.
             The Power BI .pbix file consumes the outputs directly.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

np.random.seed(42)


# ── SYNTHETIC DATA GENERATORS ─────────────────────────────────────────────────
# In production: replace each with SQL queries to the source database.

def load_sales_data(months: int = 18) -> pd.DataFrame:
    dates = pd.date_range(end=datetime.now(), periods=months * 30, freq='D')
    regions = ['Dubai', 'Abu Dhabi', 'Sharjah', 'Northern Emirates']
    products = ['HMI Unit', 'IIOT Gateway', 'Control Panel', 'Sensor Array', 'Software License']

    rows = []
    for _ in range(2500):
        date = np.random.choice(dates)
        product = np.random.choice(products)
        region = np.random.choice(regions)
        unit_price = {'HMI Unit': 4500, 'IIOT Gateway': 8200, 'Control Panel': 3100,
                      'Sensor Array': 1800, 'Software License': 650}[product]
        qty = np.random.randint(1, 20)
        discount = np.random.choice([0, 0.05, 0.10, 0.15], p=[0.5, 0.25, 0.15, 0.10])
        rows.append({
            'date': pd.Timestamp(date),
            'region': region,
            'product': product,
            'salesperson': np.random.choice(['Ahmed K.', 'Sara M.', 'Raj V.', 'Fatima H.', 'John D.']),
            'quantity': qty,
            'unit_price': unit_price,
            'discount_pct': discount,
            'revenue': unit_price * qty * (1 - discount),
            'cost': unit_price * qty * 0.62,
        })
    return pd.DataFrame(rows)


def load_operations_data(months: int = 18) -> pd.DataFrame:
    dates = pd.date_range(end=datetime.now(), periods=months, freq='MS')
    machines = [f'Machine-{i:02d}' for i in range(1, 11)]
    rows = []
    for date in dates:
        for machine in machines:
            base_uptime = np.random.uniform(88, 99)
            rows.append({
                'month': date,
                'machine': machine,
                'uptime_pct': base_uptime + np.random.uniform(-2, 2),
                'units_produced': int(np.random.normal(1200, 150)),
                'defect_rate_pct': np.random.uniform(0.5, 3.5),
                'maintenance_hours': np.random.uniform(4, 24),
                'energy_kwh': np.random.uniform(800, 1600),
            })
    return pd.DataFrame(rows)


def load_hr_data() -> pd.DataFrame:
    depts = ['Engineering', 'Sales', 'Operations', 'Finance', 'IT', 'HR']
    rows = []
    for dept in depts:
        headcount = np.random.randint(8, 35)
        rows.append({
            'department': dept,
            'headcount': headcount,
            'attrition_pct': np.random.uniform(5, 18),
            'avg_tenure_months': np.random.uniform(14, 48),
            'open_positions': np.random.randint(0, 5),
            'training_hours_avg': np.random.uniform(12, 40),
            'satisfaction_score': np.random.uniform(3.2, 4.7),
        })
    return pd.DataFrame(rows)


# ── METRIC COMPUTATION ────────────────────────────────────────────────────────
def compute_sales_kpis(sales: pd.DataFrame) -> dict:
    sales['gross_profit'] = sales['revenue'] - sales['cost']
    sales['gross_margin'] = sales['gross_profit'] / sales['revenue']

    # MTD vs prior month
    now = sales['date'].max()
    mtd = sales[sales['date'].dt.month == now.month]
    prior_month = sales[sales['date'].dt.month == (now.month - 1)]

    return {
        'total_revenue':       round(sales['revenue'].sum(), 0),
        'gross_profit':        round(sales['gross_profit'].sum(), 0),
        'gross_margin_pct':    round(sales['gross_margin'].mean() * 100, 1),
        'mtd_revenue':         round(mtd['revenue'].sum(), 0),
        'prior_month_revenue': round(prior_month['revenue'].sum(), 0),
        'revenue_mom_growth':  round((mtd['revenue'].sum() / max(prior_month['revenue'].sum(), 1) - 1) * 100, 1),
        'avg_deal_size':       round(sales.groupby(['date', 'salesperson'])['revenue'].sum().mean(), 0),
        'top_product':         sales.groupby('product')['revenue'].sum().idxmax(),
        'top_region':          sales.groupby('region')['revenue'].sum().idxmax(),
    }


def compute_ops_kpis(ops: pd.DataFrame) -> dict:
    return {
        'avg_uptime_pct':      round(ops['uptime_pct'].mean(), 1),
        'total_units':         int(ops['units_produced'].sum()),
        'avg_defect_rate_pct': round(ops['defect_rate_pct'].mean(), 2),
        'avg_maintenance_hrs': round(ops['maintenance_hours'].mean(), 1),
        'oee_estimate':        round(ops['uptime_pct'].mean() * (1 - ops['defect_rate_pct'].mean()/100), 1),
    }


def compute_hr_kpis(hr: pd.DataFrame) -> dict:
    return {
        'total_headcount':     int(hr['headcount'].sum()),
        'avg_attrition_pct':   round(hr['attrition_pct'].mean(), 1),
        'open_positions':      int(hr['open_positions'].sum()),
        'avg_satisfaction':    round(hr['satisfaction_score'].mean(), 2),
        'avg_training_hrs':    round(hr['training_hours_avg'].mean(), 1),
    }


# ── SUMMARY DASHBOARD PLOT ────────────────────────────────────────────────────
def plot_executive_summary(sales: pd.DataFrame, ops: pd.DataFrame, hr: pd.DataFrame,
                            sales_kpis: dict, ops_kpis: dict, hr_kpis: dict):
    fig = plt.figure(figsize=(20, 12))
    fig.patch.set_facecolor('#f5f0e8')
    fig.suptitle('Executive KPI Dashboard — Business Overview', fontsize=16,
                 fontweight='bold', y=0.99)

    gs = gridspec.GridSpec(3, 4, figure=fig, hspace=0.55, wspace=0.4)

    def kpi_card(ax, value, label, delta=None):
        ax.set_facecolor('#ffffff')
        ax.text(0.5, 0.58, str(value), ha='center', va='center', fontsize=22,
                fontweight='bold', color='#c9a84c', transform=ax.transAxes)
        if delta is not None:
            color = '#2d6a4f' if delta >= 0 else '#b85c38'
            ax.text(0.5, 0.35, f"{'▲' if delta >= 0 else '▼'} {abs(delta)}%",
                    ha='center', va='center', fontsize=9, color=color, transform=ax.transAxes)
        ax.text(0.5, 0.13, label, ha='center', va='center', fontsize=8,
                color='#7a7a7a', transform=ax.transAxes, fontfamily='monospace')
        ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values(): s.set_edgecolor('#e0d8cc')

    # KPI cards
    kpi_card(fig.add_subplot(gs[0, 0]),
             f"AED {sales_kpis['total_revenue']/1e6:.1f}M", "Total Revenue",
             sales_kpis['revenue_mom_growth'])
    kpi_card(fig.add_subplot(gs[0, 1]),
             f"{sales_kpis['gross_margin_pct']}%", "Gross Margin")
    kpi_card(fig.add_subplot(gs[0, 2]),
             f"{ops_kpis['avg_uptime_pct']}%", "Machine Uptime")
    kpi_card(fig.add_subplot(gs[0, 3]),
             f"{ops_kpis['avg_defect_rate_pct']}%", "Defect Rate")

    # Revenue by product
    ax_prod = fig.add_subplot(gs[1, :2])
    ax_prod.set_facecolor('#ffffff')
    prod_rev = sales.groupby('product')['revenue'].sum().sort_values()
    ax_prod.barh(prod_rev.index, prod_rev.values / 1e3, color='#c9a84c', edgecolor='white')
    ax_prod.set_title('Revenue by Product (AED 000s)', fontweight='bold', fontsize=10)
    ax_prod.set_xlabel("AED '000", fontsize=8)
    ax_prod.grid(axis='x', alpha=0.3)

    # Monthly revenue trend
    ax_trend = fig.add_subplot(gs[1, 2:])
    ax_trend.set_facecolor('#ffffff')
    monthly = sales.groupby(sales['date'].dt.to_period('M'))['revenue'].sum()
    ax_trend.fill_between(range(len(monthly)), monthly.values / 1e3, alpha=0.3, color='#c9a84c')
    ax_trend.plot(range(len(monthly)), monthly.values / 1e3, color='#c9a84c', linewidth=2)
    ax_trend.set_title("Monthly Revenue Trend (AED '000)", fontweight='bold', fontsize=10)
    ax_trend.set_xticks(range(0, len(monthly), 2))
    ax_trend.set_xticklabels([str(m) for m in monthly.index[::2]], rotation=30, fontsize=7)
    ax_trend.grid(axis='y', alpha=0.3)

    # Uptime heatmap proxy (machine x month)
    ax_ops = fig.add_subplot(gs[2, :2])
    ax_ops.set_facecolor('#ffffff')
    pivot = ops.pivot_table(index='machine', columns=ops['month'].dt.strftime('%b %y'),
                            values='uptime_pct', aggfunc='mean')
    im = ax_ops.imshow(pivot.values, cmap='YlOrBr', aspect='auto', vmin=85, vmax=100)
    ax_ops.set_yticks(range(len(pivot.index))); ax_ops.set_yticklabels(pivot.index, fontsize=7)
    ax_ops.set_xticks(range(len(pivot.columns))); ax_ops.set_xticklabels(pivot.columns, rotation=45, fontsize=6)
    ax_ops.set_title('Machine Uptime % (Heatmap)', fontweight='bold', fontsize=10)
    plt.colorbar(im, ax=ax_ops, shrink=0.8)

    # HR
    ax_hr = fig.add_subplot(gs[2, 2:])
    ax_hr.set_facecolor('#ffffff')
    hr_sorted = hr.sort_values('satisfaction_score')
    colors_hr = ['#b85c38' if s < 3.5 else '#c9a84c' if s < 4.2 else '#2d6a4f'
                 for s in hr_sorted['satisfaction_score']]
    ax_hr.barh(hr_sorted['department'], hr_sorted['satisfaction_score'], color=colors_hr)
    ax_hr.axvline(4.0, color='#7a7a7a', linestyle='--', linewidth=1, label='Target (4.0)')
    ax_hr.set_xlim(0, 5)
    ax_hr.set_title('Employee Satisfaction by Department', fontweight='bold', fontsize=10)
    ax_hr.set_xlabel('Score (out of 5)', fontsize=8)
    ax_hr.legend(fontsize=8)
    ax_hr.grid(axis='x', alpha=0.3)

    plt.savefig('executive_kpi_dashboard.png', dpi=150, bbox_inches='tight')
    print("Saved: executive_kpi_dashboard.png")


# ── POWER BI EXPORT ───────────────────────────────────────────────────────────
def export_for_powerbi(sales, ops, hr, sales_kpis, ops_kpis, hr_kpis):
    sales.to_csv('pb_sales_detail.csv', index=False)
    ops.to_csv('pb_operations.csv', index=False)
    hr.to_csv('pb_hr.csv', index=False)

    summary = pd.DataFrame([{
        **{f"sales_{k}": v for k, v in sales_kpis.items()},
        **{f"ops_{k}": v for k, v in ops_kpis.items()},
        **{f"hr_{k}": v for k, v in hr_kpis.items()},
        'report_date': datetime.now().date()
    }])
    summary.to_csv('pb_kpi_summary.csv', index=False)
    print("Power BI CSVs exported: pb_sales_detail, pb_operations, pb_hr, pb_kpi_summary")


# ── MAIN ──────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("Loading datasets...")
    sales = load_sales_data()
    ops   = load_operations_data()
    hr    = load_hr_data()

    print("Computing KPIs...")
    sk = compute_sales_kpis(sales)
    ok = compute_ops_kpis(ops)
    hk = compute_hr_kpis(hr)

    print("\n── Sales KPIs ─────────────────────────────────────────────")
    for k, v in sk.items(): print(f"  {k:<30} {v}")
    print("\n── Operations KPIs ────────────────────────────────────────")
    for k, v in ok.items(): print(f"  {k:<30} {v}")
    print("\n── HR KPIs ────────────────────────────────────────────────")
    for k, v in hk.items(): print(f"  {k:<30} {v}")

    print("\nGenerating executive dashboard...")
    plot_executive_summary(sales, ops, hr, sk, ok, hk)

    print("\nExporting for Power BI...")
    export_for_powerbi(sales, ops, hr, sk, ok, hk)
