"""
tax_shares_and_rates_v3.py
==========================

Figures D1 to D3 follow the tax bill from 1979 to 2022.  A group's
share of that bill can differ substantially from its tax rate, even
though the same tax dollars go into both calculations.

Example: a group pays $20 of the $100 collected nationwide.  It pays
20% of all taxes.  If it had $80 of income before taxes, it paid 25%
of its own income.

How we count households
-----------------------
Each quintile holds about a fifth of the people, but the number of
households varies.  To get dollars for a whole group, we multiply its
household average by its household count.  National totals here mean
the dollars the panel assigns to the households we include.

We take the first four quintiles directly from the panel.  For the top
fifth, we add four groups: percentiles 81-90, 91-95, 96-99 and the top
1%.  Readers can then trace the top fifth's total back to the four
amounts in the detail chart.

Why rebuild a row the panel already has?  The original top fifth starts
with CPS earnings.  Its four parts start with CBO market income.  Their
household counts and assigned taxes also differ from the original row.
We save both calculations in tax_share_basis_check.csv.  We leave the
smaller IRS groups out of both because they count returns, not households.

How to read the figures
-----------------------
D1 compares each fifth's share of earnings, income before taxes and
taxes in 2022.  The enlarged bar breaks down the top fifth's bill.
Its widths refer to the top fifth alone.  The labels still refer to
the country as a whole.

Example: suppose the top fifth pays 60% of all taxes and one group
pays half of that.  Its segment fills half the enlarged bar but reads
30%.  Before rounding, the four labels sum to the top fifth's national
share, not to 100%.

D2 splits 2022 tax revenue into nine categories.  The table beside it
uses a different denominator: each quintile's earnings plus government
and private transfers.  The last column subtracts the bottom fifth's
rate from the top fifth's in percentage points, before rounding.

D3 tracks the top fifth's share of four bills: federal individual
income tax, all federal taxes, state and local taxes, and all taxes
combined.  The panel includes state unemployment deposits in the
federal subtotal.

The federal income tax line can cross 100%.  In 2020 and 2021 the
bottom four fifths together received more in refundable credits than
they owed in federal individual income tax before those credits.
That left the national balance smaller than the top fifth's payment.

Only the state and local series and the combined series include state
income tax.  Before 1991 the tax panel works backward from 1991 CPS
shares using changes in TAXSIM shares.  We draw that part with dashes.
The break between 2003 and 2004 marks a switch from allocating state
income taxes by liabilities before credits to liabilities after credits.
Neither observation is missing.

The two group tables also show net tax shares.  We subtract government
benefits from each group's taxes and divide by national net taxes.
A group that gets more back than it pays has negative net taxes.
Private transfers count toward income but don't come from government.
Refundable credits have already reduced the tax bill.

Input: output/top_percentile_taxes_transfers_panel.csv

Outputs in the same directory:
    tax_shares_by_quintile.csv
    tax_shares_inside_top_quintile.csv
    tax_mix_and_effective_rates.csv
    tax_share_basis_check.csv
    fig_all_tax_shares_2022.png
    fig_tax_mix_and_rates_2022.png
    fig_top_quintile_tax_shares_1979_2022.png

Set OUTPUT_DIR to read and write in another folder. We use the saved
panel without modifying it or running TAXSIM again.
"""

import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import to_rgb
from matplotlib.patches import Rectangle, Polygon
import numpy as np
import pandas as pd


# The script can run from the project root, src/ or output/.
PANEL = "top_percentile_taxes_transfers_panel.csv"
HERE = Path(__file__).resolve().parent
# Use OUTPUT_DIR if set. Otherwise save everything beside the first panel we find.
if os.getenv("OUTPUT_DIR"):
    OUT = Path(os.environ["OUTPUT_DIR"]).expanduser()
else:
    choices = [HERE, HERE / "output"] + [p / "output" for p in HERE.parents]
    OUT = next((p for p in choices if (p / PANEL).is_file()), HERE / "output")
if not (OUT / PANEL).is_file():
    raise SystemExit(f"Cannot find {PANEL}. Put it in output/ or set OUTPUT_DIR.")

YEAR = 2022
YEARS = range(1979, 2023)
FIFTHS = ["Bottom", "Second", "Middle", "Fourth", "Top"]
UPPER = ["81-90 pctile", "91-95 pctile", "96-99 pctile", "Top 1 percent"]
# The four upper groups replace the top row. Adding both would count it twice.
EIGHT = FIFTHS[:4] + UPPER

# Leave out fed_other. Its component taxes already appear below.
TAXES = {
    "Individual income":          ["fed_pit", "sl_income"],
    "Payroll & social insurance": ["fed_payroll", "fed_social_other"],
    "State and local sales":      ["sl_sales"],
    "Corporate income":           ["fed_corporate", "sl_corporate"],
    "Business property":          ["sl_business_property"],
    "Owner-occupied homes":       ["sl_property"],
    "Federal excise & customs":   ["fed_excise", "fed_customs"],
    "Other state and local":      ["sl_mv_other"],
    "Federal estate and gift":    ["fed_estate"],
}
# A repeated field would count a tax twice.  The dollar checks below
# also catch a component left out of the list.
parts = [part for items in TAXES.values() for part in items]
if len(parts) != len(set(parts)):
    raise ValueError("A tax appears in more than one category.")

panel = pd.read_csv(OUT / PANEL)
money = ["earned_income", "govt_transfers", "priv_transfers",
         "income_after_transfers_taxes", "total_taxes", "fed_total", "sl_total"] + parts
columns = ["n_households"] + money


def share(amount, total):
    # Keep negative amounts.  A zero total makes the share undefined,
    # even if the group's own amount is zero.
    return 100 * amount / total if total != 0 else np.nan


def group_row(year, name, group, totals):
    """Report one group's dollar totals, national shares and tax rates for a year."""
    info = {"year": year, "group": name, "households": group.n_households}
    for field in ["earned_income", "pretax_income", "fed_pit", "fed_total",
                  "sl_total", "total_taxes", "govt_transfers", "net_taxes"]:
        info[field + "_dollars"] = group[field]
        info[field + "_share_pct"] = share(group[field], totals[field])
    # The national bill tells us the group's share.  Its own income
    # tells us the rate it paid.
    info["all_tax_rate_pct"] = share(group.total_taxes, group.pretax_income)
    # Example: a $100 state and local bill less a $20 federal refund
    # leaves $80 in total taxes.  The state and local share is 125%.
    info["state_local_pct_of_group_tax"] = share(group.sl_total, group.total_taxes)
    return info


fifths, upper, rates, checks = [], [], [], []
for year in YEARS:
    by_year = panel.loc[panel.income_year == year].set_index("group")
    if not by_year.index.is_unique:
        raise ValueError(f"Repeated group in {year}.")
    # We need eight household groups for the figures and a ninth row,
    # the original top fifth, for the comparison only.
    g = by_year.loc[EIGHT + ["Top"], columns].copy()
    if not np.isfinite(g.to_numpy()).all() or (g.n_households <= 0).any():
        raise ValueError(f"Check household counts and amounts in {year}.")
    if not by_year.loc[g.index, "source"].eq("CBO households").all():
        raise ValueError(f"A return-based group was selected in {year}.")

    # Check each level of government separately before multiplying by
    # household counts.  Offsetting errors could hide in the grand total.
    for level in ["fed", "sl"]:
        detail = [c for c in parts if c.startswith(level + "_")]
        if not g[detail].sum(axis=1).eq(g[level + "_total"]).all():
            raise ValueError(f"Check the {level} tax components in {year}.")
    if not (g.fed_total + g.sl_total).eq(g.total_taxes).all():
        raise ValueError(f"Taxes do not add up in {year}.")
    # Pretax income already includes transfers. Subtracting taxes should
    # bring us back to the panel's final income.
    before = g.earned_income + g.govt_transfers + g.priv_transfers
    if not (before - g.total_taxes).eq(g.income_after_transfers_taxes).all():
        raise ValueError(f"Income does not reconcile in {year}.")

    # Convert averages to group totals. Example: 1,000 households paying
    # $500 on average account for $500,000 of the national tax bill.
    dollars = g[money].mul(g.n_households, axis=0)
    dollars["n_households"] = g.n_households
    dollars["pretax_income"] = before * g.n_households
    # Private support changes income, not net taxes.  Subtracting
    # refundable credits here would give households credit twice.
    dollars["net_taxes"] = dollars.total_taxes - dollars.govt_transfers
    all_groups = dollars.loc[EIGHT].sum()
    top = dollars.loc[UPPER].sum()
    # Keep the original Top row in dollars for the comparison file.
    # Only the copy used to build the quintile tables gets the new total.
    q = dollars.loc[FIFTHS].copy()
    q.loc["Top"] = top
    if (q.pretax_income <= 0).any() or not q.sum().eq(all_groups).all():
        raise ValueError(f"Check the quintile totals for {year}.")

    for name in FIFTHS:
        fifths.append(group_row(year, name, q.loc[name], all_groups))
    for name in UPPER:
        row = group_row(year, name, dollars.loc[name], all_groups)
        # Keep the numerator and switch from all U.S. taxes to just
        # the top fifth's bill.  This fraction sets the width in D1.
        row["within_top_fifth_tax_share_pct"] = share(dollars.loc[name, "total_taxes"], top.total_taxes)
        upper.append(row)

    # Use the same pretax income for all nine rates in a given quintile.
    for label, fields in TAXES.items():
        # Example: combine federal and state/local income taxes within
        # each quintile before calculating its individual income tax rate.
        total = q[fields].sum(axis=1)
        rate = 100 * total / q.pretax_income
        row = {"year": year, "tax_type": label, "components": " + ".join(fields),
               "allocated_dollars": total.sum(),
               "share_of_all_taxes_pct": share(total.sum(), all_groups.total_taxes)}
        for name in FIFTHS:
            row[name.lower() + "_rate_pct"] = rate[name]
        # Subtract before rounding. Rates of 6% and 4% differ by 2 percentage points.
        row["top_minus_bottom_pp"] = rate["Top"] - rate["Bottom"]
        rates.append(row)

    # Repeat the calculation with the original CPS-based top fifth
    # to show how much the choice of groups matters.
    for basis, names in [("eight disjoint groups", EIGHT), ("five original quintiles", FIFTHS)]:
        # Changing the top fifth alters the national total too.  Using
        # the old denominator would mix the two definitions.
        universe = dollars.loc[names].sum()
        upper_group = top if names == EIGHT else dollars.loc["Top"]
        checks.append({"year": year, "basis": basis, "households": universe.n_households,
                       "tax_dollars": universe.total_taxes, "top_households": upper_group.n_households,
                       "top_tax_dollars": upper_group.total_taxes,
                       "top_earned_per_household": upper_group.earned_income / upper_group.n_households,
                       "top_tax_share_pct": share(upper_group.total_taxes, universe.total_taxes),
                       "top_earned_share_pct": share(upper_group.earned_income, universe.earned_income),
                       "top_tax_rate_pct": share(upper_group.total_taxes, upper_group.pretax_income)})

qtab = pd.DataFrame(fifths)
detail = pd.DataFrame(upper)
mix = pd.DataFrame(rates)
# Check three separate splits each year: the country by quintile,
# the top fifth by subgroup and the tax bill by category.  Each
# should account for 100% of its own total.  Check dollars as well,
# since shares alone can't tell us if the total is right.
for field in qtab.columns:
    if field.endswith("_share_pct"):
        np.testing.assert_allclose(qtab.groupby("year")[field].sum(), 100, rtol=0, atol=1e-8)
np.testing.assert_allclose(detail.groupby("year").within_top_fifth_tax_share_pct.sum(), 100)
np.testing.assert_allclose(mix.groupby("year").share_of_all_taxes_pct.sum(), 100)
np.testing.assert_allclose(mix.groupby("year").allocated_dollars.sum(),
                           qtab.groupby("year").total_taxes_dollars.sum())
# With national totals underneath, the four detail rows should now
# sum to the top fifth's share, not to 100%.  D3 follows it over time.
top_path = qtab[qtab.group == "Top"].set_index("year")
for field in qtab.columns:
    if field.endswith("_share_pct"):
        np.testing.assert_allclose(detail.groupby("year")[field].sum(),
                                   top_path[field], rtol=0, atol=1e-8)
# Since all nine rates divide by the same income, adding them should
# give the quintile's overall tax rate.
for name in FIFTHS:
    np.testing.assert_allclose(mix.groupby("year")[name.lower() + "_rate_pct"].sum(),
                               qtab.loc[qtab.group == name, "all_tax_rate_pct"])
for df, file in [(qtab, "tax_shares_by_quintile"), (detail, "tax_shares_inside_top_quintile"),
                 (mix, "tax_mix_and_effective_rates"), (pd.DataFrame(checks), "tax_share_basis_check")]:
    df.to_csv(OUT / (file + ".csv"), index=False, float_format="%.8f")

# D1 and D2 show one year. Fix the order so labels and colors match the data.
Q = qtab.loc[qtab.year == YEAR].set_index("group").loc[FIFTHS]
U = detail.loc[detail.year == YEAR].set_index("group").loc[UPPER]
M = mix.loc[mix.year == YEAR].set_index("tax_type").loc[list(TAXES)]


# We use points for the layout and export each figure at 240 dpi.
INK, MUTED, LINE = "#142C40", "#42596A", "#CEDBE0"
NAVY, TEAL, BLUE, RUST = "#173C66", "#006E71", "#316699", "#A63D21"
font = "Lato" if any(f.name == "Lato" for f in font_manager.fontManager.ttflist) else "DejaVu Sans"
plt.rcParams.update({"font.family": font, "font.size": 13, "text.parse_math": False})


def page(width, height):
    """Start a blank figure with the origin at the upper left."""
    fig = plt.figure(figsize=(width / 72, height / 72), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, width), ylim=(height, 0))
    ax.axis("off")
    return fig, ax


def text(ax, x, y, label, size=13, color=INK, bold=False, align="left", limit=None):
    """Draw the label and shrink the font only if the text is too wide."""
    mark = ax.text(x, y, label, ha=align, va="center", fontsize=size, color=color,
                   fontweight="bold" if bold else "normal", linespacing=1.08)
    # A substitute for Lato may need more room beside the next number.
    if limit is not None:
        width = mark.get_window_extent().width * 72 / ax.figure.dpi
        if width > limit:
            mark.set_fontsize(size * limit / width)


def save(fig, name):
    """Save one complete PNG with its title, labels and source notes."""
    fig.savefig(OUT / (name + ".png"), dpi=240, facecolor="white")
    plt.close(fig)


def fmt(value, suffix="", signed=False):
    s = f"{value:+.1f}" if signed else f"{value:.1f}"
    return s.replace("-", "−") + suffix


# Figure D1. Each of the first three bars represents a national total.
def show_shares():
    """Compare national shares, then expand the top fifth's tax segment."""
    fig, ax = page(1020, 532)
    colors = ["#A9432C", "#F1B554", "#8EC9BC", "#217982", NAVY]
    inks = ["white", INK, INK, "white", "white"]
    text(ax, 18, 27, f"The top fifth bore {Q.loc['Top','total_taxes_share_pct']:.1f}% of federal, state and local taxes", 26, INK, True, limit=982)
    text(ax, 18, 59, f"Estimated U.S. shares in {YEAR}, after refundable credits and before subtracting government transfers.", 17, MUTED, limit=982)
    x0, x1 = 216, 1001
    for i, name in enumerate(["Bottom 20%", "Second 20%", "Middle 20%", "Fourth 20%", "Top 20%"]):
        x = x0 + i * 161
        ax.add_patch(Rectangle((x, 89), 16, 16, color=colors[i], lw=0))
        text(ax, x + 22, 97, name, 18, INK, True, limit=129)
    ax.plot([18, 1002], [118, 118], color=LINE, lw=1)
    bands = [("Earned income", "earned_income_share_pct"),
             ("Income incl. transfers", "pretax_income_share_pct"),
             ("All taxes", "total_taxes_share_pct")]
    text(ax, 18, 97, "SHARE OF", 15.5, MUTED, True)
    for j, (name, field) in enumerate(bands):
        y = 135 + 71 * j
        nums = Q[field].to_numpy()
        if np.any(nums < 0):
            raise ValueError("A share is negative. Use a signed chart for this year.")
        text(ax, 18, y + 26, name, 18, INK, True, limit=186 if j==1 else 138)
        # Use unrounded shares for the segment widths. Round only the labels.
        bounds = x0 + np.r_[0, np.cumsum(nums)] * (x1 - x0) / 100
        for i, value in enumerate(nums):
            a, b = bounds[i:i+2]
            ax.add_patch(Rectangle((a, y), b - a, 52, fc=colors[i], ec="white", lw=1))
            if b - a < 33:
                text(ax, x0 - 9, y + 26, fmt(value, "%"), 17, RUST, True, "right", 47)
            else:
                text(ax, (a+b)/2, y + 26, fmt(value, "%"), 18.8, inks[i], True, "center", b-a-5)
    # Connect the two ends of the top fifth's segment to the enlarged bar.
    ax.add_patch(Polygon([(bounds[4], 329), (x1, 329), (x1, 371), (x0, 371)],
                         closed=True, fc="#E2ECF4", ec="none"))
    ax.plot([bounds[4],x0], [329,371], color="#90AFC6", lw=1.2)
    ax.plot([x1,x1], [329,371], color="#90AFC6", lw=1.2)
    text(ax, 18, 391, "Inside the top 20%", 18, NAVY, True, limit=186)
    text(ax, 18, 416, "Share of all taxes", 16.5, MUTED)
    subcolors = ["#CBDFEF", "#90BED9", "#3C739E", "#112F52"]
    sublabels = ["81st–90th", "91st–95th", "96th–99th", "Top 1%"]
    edge = x0
    # The enlarged bar fills the page, but the percentages still use
    # the national bill so readers can compare them with the bar above.
    for i, (_, r) in enumerate(U.iterrows()):
        width = (x1-x0) * r.within_top_fifth_tax_share_pct / 100
        ax.add_patch(Rectangle((edge,371),width,65,fc=subcolors[i],ec="white",lw=1))
        ink = INK if i < 2 else "white"
        text(ax, edge + width/2, 389, sublabels[i], 17.5, ink, True, "center")
        text(ax, edge + width/2, 416, fmt(r.total_taxes_share_pct, "%"), 20, ink, True, "center")
        edge += width
    top_one = U.iloc[-1]
    text(ax, 18, 461, f"The top 1% bore {top_one.total_taxes_share_pct:.1f}% of all taxes, or {top_one.within_top_fifth_tax_share_pct:.1f}% of the top fifth’s taxes.", 17.6, NAVY, True, limit=980)
    ax.plot([18, 1002], [481,481], color=LINE, lw=1)
    text(ax, 18, 496, "Each fifth contains about 20% of people ranked by size-adjusted household market income. Transfers include private receipts.", 14.1, MUTED, limit=982)
    text(ax, 18, 516, "Source: Patrick Poleshuk, U.S. household panel. I weight the eight groups by household count. Shares may not add up due to rounding.", 14.1, MUTED, limit=982)
    save(fig, f"fig_all_tax_shares_{YEAR}")


# Figure D2. The slices divide the national tax bill. The table uses group income.
def show_rates():
    """Pair the national revenue breakdown with rates on each fifth's income."""
    fig, ax = page(1090, 583)
    colors = ["#173C66", "#168076", "#E4A534", "#709BCC", "#A74934",
              "#85C6BE", "#725886", "#A8875C", "#505F67"]
    text(ax, 18, 27, "Which taxes take a larger share of income at the top?", 26, INK, True, limit=1054)
    text(ax, 18, 58, f"U.S. federal, state and local taxes, {YEAR}. The pie shows each tax’s share of the total. The rates show its share of income.", 17, MUTED, limit=1054)
    ax.plot([18,1072], [79,79], lw=1, color=LINE)
    cx, cy, radius = 125, 277, 114
    ring = fig.add_axes([(cx-radius)/1090,1-(cy+radius)/583,2*radius/1090,2*radius/583])
    wedges, _ = ring.pie(M.share_of_all_taxes_pct, colors=colors, startangle=90, counterclock=False,
                         radius=1, wedgeprops={"width":0.46, "edgecolor":"white", "linewidth":1.1})
    for i, wedge in enumerate(wedges[:3]):
        angle = np.deg2rad((wedge.theta1+wedge.theta2)/2)
        ring.text(.765*np.cos(angle), .765*np.sin(angle), fmt(M.share_of_all_taxes_pct.iloc[i], "%"),
                  color="white" if i<2 else INK, ha="center", va="center", fontsize=14.2, fontweight="bold")
    ring.set(xlim=(-1.03,1.03), ylim=(-1.03,1.03), aspect="equal")
    ring.text(0, .085, f"${M.allocated_dollars.sum()/1e12:.2f}T", fontsize=21,
              color=INK, ha="center", va="center", fontweight="bold")
    ring.text(0, -.125, "in taxes", fontsize=14, color=MUTED, ha="center", va="center")
    text(ax, 125, 115, "Share of all taxes", 18.8, INK, True, "center")
    text(ax, 250, 115, "Type of tax", 17.3, MUTED, True)
    text(ax, 539, 115, "Share", 16.8, MUTED, True, "right")
    text(ax, 758, 96, "Tax as a percentage of pretax income", 17.3, INK, True, "center", 409)
    cols = [593, 675, 757, 839, 921]
    for name, x in zip(FIFTHS,cols):
        text(ax,x,120,name,16.5,MUTED,True,"center",76)
    text(ax, 1020, 108, "Top minus\nbottom (pp)", 16.3, MUTED, True, "center", 105)
    ax.plot([249,1072], [135,135], lw=1, color=LINE)
    for i, (name,r) in enumerate(M.iterrows()):
        y = 154 + i*35
        ax.add_patch(Rectangle((250,y-7.5),15,15,fc=colors[i],lw=0))
        text(ax, 273, y, name, 17.5, INK, i==0, limit=204)
        text(ax, 539, y, fmt(r.share_of_all_taxes_pct,"%"), 17.8, INK, True, "right", 56)
        for x, group in zip(cols,FIFTHS):
            rate = r[group.lower()+"_rate_pct"]
            # Blue shows a positive rate. Orange means credits exceeded tax.
            base = np.array(to_rgb("#FFFFFF"))
            shade = np.array(to_rgb("#9FC8D8" if rate>=0 else "#EBB194"))
            # Limit the shading, not the number.  A large refund can push
            # a rate outside the color scale.
            strength = min(1, .10 + abs(rate)/22) if rate else 0
            ax.add_patch(Rectangle((x-40,y-16),80,32,fc=base*(1-strength)+shade*strength,lw=0))
            text(ax, x, y, fmt(rate,"%"), 18.1, INK, False, "center", 75)
        gap = r.top_minus_bottom_pp
        text(ax, 1020, y, fmt(gap,signed=True), 18.5, TEAL if gap>0 else RUST, True, "center")
    ax.plot([249,1072],[452,452],lw=1.4,color="#93A9B4")
    text(ax,250,473,"All taxes",18.7,INK,True)
    text(ax,539,473,"100%",18.3,INK,True,"right")
    for x, rate in zip(cols,Q.all_tax_rate_pct):
        text(ax,x,473,fmt(rate,"%"),18.1,INK,True,"center")
    gap=Q.all_tax_rate_pct.iloc[-1]-Q.all_tax_rate_pct.iloc[0]
    text(ax,1020,473,fmt(gap,signed=True),18.7,TEAL,True,"center")
    ax.plot([18,1072], [497,497], lw=1, color=LINE)
    text(ax,18,518,"Pretax income includes earned income plus government and private transfers. Refundable credits can make individual income tax negative.",14.6,MUTED,limit=1051)
    text(ax,18,540,"I subtract the bottom rate from the top rate before rounding. The gap in percentage points (pp) can mask a peak in a middle group.",14.6,MUTED,limit=1051)
    text(ax,18,562,"Source: Patrick Poleshuk, eight household groups. I include taxes assigned to households and treat farms and rentals as business property.",14.6,MUTED,limit=1051)
    save(fig, f"fig_tax_mix_and_rates_{YEAR}")


# D3.  If the top fifth pays $110 and the rest receive $10 net in
# credits, collections total $100.  The correct share is 110%.
def show_history():
    """Follow the top fifth's share of each of the four tax totals over time."""
    fig, ax = page(1040, 584)
    text(ax, 18, 26, "How much of the tax bill does the top fifth pay?", 26, INK, True, limit=1004)
    text(ax, 18, 58, "Estimated share of each U.S. tax total borne by the highest income quintile, 1979–2022", 17.5, MUTED,limit=1004)
    text(ax, 796, 101, "2022 shares", 15.5, MUTED, True)
    plot = fig.add_axes([.078,.22,.672,.615])
    plot.set(xlim=(1979,2022.3),ylim=(40,127))
    plot.set_xticks([1979,1985,1990,1995,2000,2005,2010,2015,2022])
    levels = [40,50,60,70,80,90,100,110,120]
    plot.set_yticks(levels, labels=[str(t)+"%" for t in levels])
    plot.tick_params(length=0, pad=9, labelsize=12.4, colors=MUTED)
    for s in plot.spines.values():
        s.set_visible(False)
    plot.grid(axis="y", color="#E1E8EB", lw=.85)
    plot.axhline(100,color="#82969E",lw=1.15,ls=":")
    plot.axvspan(2019.5,2021.5, color="#F7EFE4",zorder=-1)
    plot.text(1980,114.9,"In 2020 and 2021 the top fifth’s share exceeded 100% because\nthe other four fifths together received more in refundable credits\nthan they owed in federal individual income tax.",
              ha="left",va="center",fontsize=13.4,color=INK,linespacing=1.25,
              bbox={"facecolor":"white","edgecolor":"none","pad":3.0})
    # Move crowded labels apart at the right edge without moving the data points.
    for key, name, color, weight, offset in [
        ("fed_pit_share_pct","Federal individual\nincome tax",RUST,2.25,0),
        ("fed_total_share_pct","All federal taxes",BLUE,2.2,4.2),
        ("total_taxes_share_pct","All taxes",NAVY,3.8,0),
        ("sl_total_share_pct","State and local",TEAL,2.4,-1.3)]:
        s=top_path[key]
        # Only these two lines include state income tax. Their dashed
        # sections use TAXSIM changes relative to the 1991 CPS shares.
        if key in ("total_taxes_share_pct","sl_total_share_pct"):
            # Join the estimate to the CPS series at their common year,
            # 1991.  Keep both 2003 and 2004 but don't draw a line across
            # the change in how we treat state income tax credits.
            plot.plot(s.loc[:1991], color=color, lw=weight, linestyle=(0,(3,2)))
            plot.plot(s.loc[1991:2003], color=color, lw=weight)
            plot.plot(s.loc[2004:], color=color, lw=weight)
        else:
            plot.plot(s,color=color,lw=weight)
        v=s.loc[2022]
        plot.scatter([2022],[v],color=color,edgecolor="white",s=50,zorder=5,clip_on=False)
        plot.plot([2022.2,2023.12],[v,v+offset],lw=1,color=color,clip_on=False)
        plot.text(2023.35,v+offset,f"{v:.1f}%",ha="left",va="center",color=color,fontsize=16.5,fontweight="bold",clip_on=False)
        plot.text(2027.9,v+offset,name,ha="left",va="center",color=color,fontsize=13.5,fontweight="bold",clip_on=False)
    end=top_path.loc[2022]
    text(ax,18,508,f"In 2022, the top fifth’s share was {end.fed_pit_share_pct:.1f}% for federal individual income tax and {end.total_taxes_share_pct:.1f}% for all taxes combined.",17.5,NAVY,True,limit=1004)
    ax.plot([18,1022],[527,527],color=LINE,lw=1)
    text(ax,18,545,"Dashes: pre-1991 state income tax shares use TAXSIM changes anchored to 1991. The gap marks the switch to after-credit weights in 2004.",14,MUTED,limit=1004)
    text(ax,18,565,"Source: Patrick Poleshuk, eight household groups. All taxes include federal, state and local taxes. The federal subtotal includes state unemployment deposits.",14,MUTED,limit=1004)
    save(fig, "fig_top_quintile_tax_shares_1979_2022")


show_shares()
show_rates()
show_history()
print(Q[["earned_income_share_pct","pretax_income_share_pct","total_taxes_share_pct",
         "net_taxes_share_pct","all_tax_rate_pct"]].round(2).to_string())
print(U[["total_taxes_share_pct","within_top_fifth_tax_share_pct"]].round(2).to_string())
print("Saved three PNG figures and four data tables in", OUT)
