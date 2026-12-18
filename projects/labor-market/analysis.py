"""Exploratory analysis of labor demand and supply in Taiwan's electronic
components industry, 2014-2023.

Reads data.xlsx (compiled from Taiwan's Ministry of Labor and DGBAS statistics),
prints the figures quoted in the case study and saves the four charts.

Run:  pip install -r requirements.txt  &&  python analysis.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).parent
DATA = HERE / "data.xlsx"
OUT = HERE / "images"
OUT.mkdir(exist_ok=True)

INK, SOFT, MUTED, ACCENT = "#1C2431", "#5B6472", "#C3C8D0", "#3457A6"
plt.rcParams.update({
    "font.size": 12,
    "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.edgecolor": MUTED, "figure.facecolor": "white",
})

# The survey answers are in Chinese; translate the occupation groups we chart.
OCCUPATIONS = {
    "技藝、機械設備操作及組裝人員": "Craft workers and machine operators",
    "技術員及助理專業人員": "Technicians and associate professionals",
    "服務及銷售工作人員": "Service and sales workers",
    "專業人員": "Professionals",
}


def load():
    """Return the three tables used in the analysis."""
    sub = pd.read_excel(DATA, sheet_name="2ndLayer", index_col=0).T.drop(index="Total")
    sub = sub.iloc[:, :3].astype(float)
    sub.columns = ["vacancy_rate", "production_value", "production_share"]
    demand = pd.read_excel(DATA, sheet_name="10yOfECM_D").dropna(subset=["Time"]).iloc[:10]
    supply = pd.read_excel(DATA, sheet_name="10yOfECM_S").dropna(subset=["Time"]).iloc[:10]
    return sub, demand.set_index("Time"), supply.set_index("Time")


def save(fig, name):
    fig.savefig(OUT / name, dpi=160, bbox_inches="tight", pad_inches=0.2)
    plt.close(fig)


def chart_industries(sub):
    """Step 1: screening index = share of output (%) / vacancy rate (%)."""
    top = (sub["production_share"] * 100 / sub["vacancy_rate"]).nlargest(6).iloc[::-1]
    names = (top.index.str.replace(" Manufacturing Industry", "")
                      .str.replace(" Industry", "").str.replace(" Products", ""))
    fig, ax = plt.subplots(figsize=(8, 3.5))
    colors = [ACCENT if n == "Electronic Components" else MUTED for n in names]
    ax.barh(names, top, color=colors, height=0.6)
    for y, v in enumerate(top):
        ax.text(v + 0.2, y, f"{v:.1f}", va="center")
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(length=0)
    save(fig, "1_screening_index.png")


def chart_vacancies(demand):
    """Step 2: do vacancies simply follow talent demand? Two panels, both from zero."""
    years = demand.index.astype(int)
    fig, (a, b) = plt.subplots(2, 1, figsize=(8, 5.2), sharex=True)
    vac = demand["JobVancancyNum"].astype(float) / 1000
    need = demand["TotalWorkforceForTheIndustry"].astype(float) / 1000  # employees + vacancies
    for ax, s, title in ((a, vac, "Job vacancies (thousands)"), (b, need, "Talent demand: employees plus vacancies (thousands)")):
        ax.bar(years, s, color=[ACCENT if y == 2021 else MUTED for y in years], width=0.6)
        ax.set_title(title, loc="left", fontsize=12, color=SOFT)
        ax.set_ylim(0, s.max() * 1.18)
        ax.set_yticks([])
        ax.tick_params(length=0)
        for y, v in zip(years, s):
            if y in (2014, 2020, 2021, 2023):
                ax.text(y, v + s.max() * 0.03, f"{v:.1f}" if s is vac else f"{v:.0f}", ha="center")
    b.set_xticks(years)
    fig.tight_layout(h_pad=1.5)
    save(fig, "2_vacancies_vs_demand.png")


def chart_workforce(supply):
    """Step 3: how large is each supply group? Average share of employees, 2014-2023."""
    groups = {
        "Other workers": "NonDegreeHoldersAndOlderAgeGroups",
        "Migrant workers": "ForeignMigrantWorkers",
        "New graduates (estimate)": "GraduatesEmployedInTheIndustry",
    }
    emp = supply["EmployeeNum"].astype(float)
    share = pd.Series({k: (supply[c].astype(float) / emp).mean() * 100 for k, c in groups.items()}).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 2.1))
    ax.barh(share.index, share, color=[MUTED if i == "Other workers" else ACCENT for i in share.index], height=0.6)
    for y, v in enumerate(share):
        ax.text(v + 1, y, f"{v:.1f}%", va="center")
    ax.set_xlim(0, 100)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(length=0)
    save(fig, "3_workforce_mix.png")
    return share


def chart_occupations(demand):
    """Step 4: which roles are named in the yearly top three for vacancies?"""
    cols = [c for c in demand if c.startswith("TypesOfJobVacancies")]
    counts = demand[cols].stack().map(OCCUPATIONS).value_counts().iloc[::-1]
    core = {"Craft workers and machine operators", "Technicians and associate professionals"}
    fig, ax = plt.subplots(figsize=(8, 2.6))
    ax.barh(counts.index, counts, color=[ACCENT if i in core else MUTED for i in counts.index], height=0.6)
    for y, v in enumerate(counts):
        ax.text(v + 0.15, y, f"{v} of 10 years" if v > 1 else "1 of 10 years", va="center")
    ax.set_xlim(0, 12)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(length=0)
    save(fig, "4_top_vacancy_roles.png")
    return counts


def main():
    sub, demand, supply = load()
    # First screen: the same index for every top-level sector, 2022 and 2023.
    for sheet in ("2022_1stLayer", "2023_1stLayer"):
        t = pd.read_excel(DATA, sheet_name=sheet, index_col=0)
        t = t.drop(columns=["Total", "industry", "Service industry"])  # subtotals
        print(sheet, "top sector:", pd.to_numeric(t.iloc[5], errors="coerce").idxmax())
    name = "Electronic Components Manufacturing Industry"
    # Screening index used in the project: production share / vacancy rate.
    index = (sub["production_share"] / sub["vacancy_rate"]).sort_values(ascending=False)
    print(f"Top industry on the screening index: {index.index[0]} ({index.iloc[0]:.3f} vs {index.iloc[1]:.3f})")
    # Robustness: the ranking should not depend on dividing by the vacancy rate.
    print("Top industry on share x vacancy rate:", (sub["production_share"] * sub["vacancy_rate"]).idxmax())
    print(f"Share of manufacturing output: {sub.loc[name, 'production_share']:.1%}")

    vac, emp = demand["JobVancancyNum"].astype(float), supply["EmployeeNum"].astype(float)
    mig = supply["ForeignMigrantWorkers"].astype(float)
    print(f"2021 vacancies: {vac[2020]:,.0f} -> {vac[2021]:,.0f} ({vac[2021] / vac[2020] - 1:+.1%})")
    need = demand["TotalWorkforceForTheIndustry"].astype(float)
    print(f"2021 talent demand: {need[2021] / need[2020] - 1:+.1%}")
    print(f"2021 employees: {emp[2021] / emp[2020] - 1:+.1%}; migrant workers: {mig[2021] - mig[2020]:+,.0f} ({mig[2021] / mig[2020] - 1:+.1%})")
    print(f"Average migrant share of employees: {(mig / emp).mean():.1%}")

    chart_industries(sub)
    chart_vacancies(demand)
    print(chart_workforce(supply).round(1).to_string())
    print(chart_occupations(demand).to_string())


if __name__ == "__main__":
    main()
