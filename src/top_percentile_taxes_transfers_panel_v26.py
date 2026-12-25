"""
top_percentile_taxes_transfers_panel_v26.py
===========================================

How do incomes and taxes differ within the top fifth?  We report
averages in current dollars for 1979-2022.  CBO lets us follow households
as far as the top 1%.  To look further up the distribution, we switch
to IRS data and follow successively smaller groups, ending with the
400 returns with the highest adjusted gross income.

Run tax_distribution_panel_v16.py and income_after_taxes_transfers_panel_v11.py
first.  Their docstrings explain which taxes and transfers enter the panel.


Income groups
-------------

    Bottom ... Top          the five quintiles, per household (1979-2022).
                            Income, transfers and tax components come
                            from the earlier panels.

    81-90 pctile,           CBO's four groups inside the top quintile,
    91-95 pctile,           per household (1979-2022)
    96-99 pctile,
    Top 1 percent

    Top 0.1 percent,        IRS groups, per tax return (2001-2022)
    Top 0.01 percent,
    Top 0.001 percent

    Top 400 returns         the 400 tax returns with the largest adjusted
                            gross income, per return.  The IRS published
                            figures for 1992-2014.  We estimate 2015-2022.

The four CBO groups divide the top fifth without overlap.  The IRS rows
nest inside one another.  Example: the top 0.1% already includes the top
0.01%, the top 0.001% and the top 400.  Adding the rows would count some
returns more than once.


Output columns
--------------
Dollar amounts are averages per household or per tax return.

    n_households                  households (CBO groups) or tax returns
                                  (IRS groups) in the group

    earned_income                 earned income, including the corporate
                                  and business property taxes the group bears

    govt_transfers                government transfers

    priv_transfers                private transfers

    income_after_transfers_taxes  earned_income + govt_transfers
                                  + priv_transfers - total_taxes

    iat_pct_earned                income after taxes and transfers as a
                                  percent of earned income

    net_tax_pct_earned            (total_taxes - govt_transfers) as a
                                  percent of earned income: net taxes paid
                                  to government.  Private transfers aren't
                                  subtracted, since they don't come from
                                  government.  Negative when a group gets
                                  more from government than it pays.

    fed_ and sl_ columns          the same taxes, with the same names, as
                                  tax_distribution_panel_v16.py

    total_taxes                   fed_total + sl_total

    source                        "CBO households", "IRS returns" or
                                  "IRS returns, estimated".  The last
                                  label marks the top 400 after 2014.
                                  All three types of rows use estimates.


The four CBO groups inside the top quintile
-------------------------------------------
We take each group's market income and four federal taxes (income,
payroll, excise and corporate) directly from CBO, converting them to
current dollars.  For other taxes and transfers we start with the Top
quintile row.  We use CBO, Treasury or ITEP to divide these amounts
among the groups, except that we give each household the same private
transfers.

    Example: suppose our Top quintile gets $3,000 in government transfers
    per household and CBO reports half as much per household for the top
    1% as for the top quintile.  We assign the top 1% $3,000 x 0.5 = $1,500.

We compare the household-weighted averages of transfers and tax totals
with the Top row, allowing a 3% difference for rounding (see Checks).

We report the earned income gap separately.  The four groups start from
CBO market income, but the Top row starts from the CPS earned income
panel.  CBO uses IRS tax records, which capture more income at the top
than the CPS.  The four groups' household-weighted mean exceeds the Top
row in every year.  The largest gap was +14.8% in 1992.  The two smallest
were +1.9% in 1996 and +1.8% in 1997.  In 2022 the mean was $424,201 per
household, 9.9% above the Top row's $386,121.

    earned income          CBO market income (which already includes the
                           federal corporate tax households bear) + the
                           group's state corporate tax + the group's
                           business property tax

    federal income,        CBO Table 7, as in the tax panel
      payroll, excise and
      corporate taxes

    state corporate tax    Top quintile value x the group's CBO corporate
                           tax relative to the top quintile's

    business property tax  Top quintile value x the group's CBO capital
                           income relative to the top quintile's (CBO
                           Table 5: business income, capital gains,
                           interest, rent and dividends), as in the tax
                           panel

    government transfers   Top quintile value x the group's CBO transfers
                           relative to the top quintile's (CBO Table 3)

    customs                Top quintile value x the group's CBO excise tax
                           relative to the top quintile's (both are taxes
                           on things people buy)

    state UI, railroad,    Top quintile value x the group's CBO payroll tax
      other retirement     relative to the top quintile's (all are taxes
                           on pay)

    estate and gift        Top quintile's total estate and gift tax
                           x the group's share of that total from
                           Treasury / the group's households

    remaining state and    split using ITEP's rates and CBO market
      local taxes          income (see below)

    private transfers      Top quintile value for every group (a few
                           hundred dollars per household).  We have no
                           separate estimates within the top quintile.


The IRS groups per tax return
-----------------------------
CBO stops at the top 1%.  For smaller groups we use IRS counts of
returns, adjusted gross income (AGI), federal income tax and wages where
available.  We estimate payroll taxes from wages.  For other taxes and
transfers we start from the per-household value in our Top 1 percent row.

Top 1% AGI yardstick: when we compare a group to the top 1%, both sides
use AGI.  The top 1%'s AGI comes from the same IRS tables (Table 4.1 for
2001 on, the 1986-2009 positive-AGI Table 1 for 1992-2000), per CBO top 1%
household: IRS top 1% total AGI / CBO top 1% households.

    Example: $3.31 trillion / 1.2 million households = $2.76M of AGI
    per top 1% household.  If the top 1% pays $9,500 in excise tax, its
    rate is $9,500 / $2.76M = 0.34% of AGI.

    earned income          We add federal and state corporate taxes,
                           business property tax and the employer's share
                           of payroll tax to AGI.  AGI leaves out the
                           employer's share, but CBO market income includes
                           it and we count it in payroll tax.
                           Example: on $2,000,000 of wages in 2022 we add
                           $147,000 x 6.2% + $2,000,000 x 1.45% = $38,114.

                           We subtract the Social Security and unemployment
                           benefits already in AGI to avoid counting them
                           again in government transfers.  We use CBO's
                           amounts per top 1% household (Table 5) for each
                           return.  At these incomes we assume AGI includes
                           85% of Social Security (50% in 1992-1993) and
                           all unemployment benefits.
                           Example: $10,000 of Social Security
                           and $500 of unemployment -> $8,500 + $500 =
                           $9,000 subtracted.

    income tax             IRS total income tax per return, estimated
                           for the top 400 after 2014

    corporate tax          Start from each corporate tax per household in
                           our Top 1 percent row.  CBO splits the federal
                           tax into a part borne by capital and a part
                           borne by labor (Table 5).  CBO's 75% /
                           25% split holds nationally, but the top 1%'s
                           own split is about 95% / 5%, so we use the top
                           1%'s split.  The capital part scales with
                           non-wage AGI = AGI x (1 - wage share).  The
                           labor part scales with wages = AGI x wage share.
                           Both are compared to the top 1%'s AGI yardstick.
                           Example: the top 1% pays $150,000, 95% on
                           capital.  A group has 8 times the top 1%'s
                           non-wage AGI and 3 times its wages, so it pays
                           (0.95 x 8 + 0.05 x 3) x $150,000 = $1,162,500.
                           Federal and state corporate tax both use this
                           rule.

    business property tax  Start from the Top 1 percent row and scale by
                           non-wage AGI only, since we assign this tax
                           entirely to capital.  Example: a group with
                           8 times the top 1%'s non-wage AGI bears
                           8 times its business property tax.

    payroll tax            Worked out from the group's wages (AGI x wage
                           share): Social Security up to the wage base,
                           Medicare on all wages (capped before 1994),
                           plus 0.9% on wages above $250,000 from 2013.
                           We use the joint-return threshold throughout.
                           We calculate the tax on average wages among
                           returns reporting wages, then spread it over
                           all returns.  Example: in 2022, 1,173 of the
                           1,538 returns in the top 0.001% reported wages.
                           From 2014 on we use the IRS wage shares by
                           percentile.  For earlier years we start with
                           the top 400's reported wages.  For each band
                           outside the top 400 we use two shares from
                           2014: wages as a share of AGI and returns with
                           wages as a share of all returns in the band.
                           Example: in 2014 the top 0.001% excluding the
                           top 400 reported $80.0B of AGI and $10.6B of
                           wages (13.2% using unrounded amounts).
                           Limitation: the Social Security cap applies
                           per worker.  A joint return may have two
                           earners, but the IRS tables do not give that
                           count.  We use one cap per return with wages.
                           In 2022 a second cap would add at most $9,114
                           each for the worker and the employer ($147,000
                           x 6.2%).  Together that is $18,228, about
                           0.31% of the top 0.1%'s average taxes per return.

    excise, customs        The top 1%'s tax as a share of AGI x PSZ's
                           ratio for the group x the group's AGI (see
                           "Excise and estate taxes above the top 1%").

    state UI, railroad,    We assign each return the amount per household
      other retirement     in our Top 1 percent row.  These payments depend
                           on covered wages, not total AGI:
                           - state unemployment insurance tax is charged
                             only on the first $7,000 to $62,500 of each
                             worker's pay, depending on the state (2022).
                           - railroad retirement tax stops at $147,000
                             (Tier I) and $109,200 (Tier II) of pay (2022).
                           - other retirement is federal workers' pension
                             contributions, a share of their federal pay.
                           Example: at the same state UI rate, wages of
                           $1,000,000 and $100,000,000 generate the same
                           tax because both exceed the cap.

    estate and gift        We use PSZ's share of the parent group's estate
                           tax for the three IRS percentile groups.  For
                           the top 400 we use a rate ratio (see below).

    state sales tax        The top 1%'s rate (our Top 1 percent row, split
                           by ITEP) x PSZ's sales tax ratio for the group
                           x the group's AGI.  This is the same PSZ ratio
                           as excise, since PSZ's sales and excise taxes
                           include state and local ones.
                           Example: $70,000 / $2,000,000 of AGI = 3.5%,
                           x 0.92 (PSZ, top 400) = 3.22%, x $200,000,000
                           AGI = $6,440,000.

    state property tax     The top 1%'s rate x PSZ's residential property
      on homes             tax ratio for the group x the group's AGI.
                           Richer groups spend a smaller share of income
                           on homes, so the rate falls.
                           Example: PSZ's 2019 rate is 1.01% for the
                           top 1% and 0.19% for the top 400, a ratio of
                           0.19.  If the top 1% pays 1.0% of AGI, the
                           top 400 pay 1.0% x 0.19 = 0.19%.

    other state and        ITEP splits the top 20% only down to the top
      local taxes          1%.  Above that we keep the top 1%'s rate: the
                           top 1%'s tax / its AGI x the group's AGI.
                           Example: $70,000 / $2,000,000 = 3.5%, and
                           3.5% x $200,000,000 = $7,000,000.  This is done
                           separately for state income tax and other
                           state and local taxes (motor vehicle and the
                           rest).  PSZ have no separate state income tax.

    private and govt       We assign each return the amounts per household
      transfers            in our Top 1 percent row.

Limitation: returns are not households, and AGI is narrower than CBO
market income.  Even after the adjustments above, the IRS rows are
rougher estimates than the CBO rows.


State and local taxes inside the top 20%
----------------------------------------
ITEP's Who Pays? (7th edition, January 2024) gives state and local taxes
as a share of income for three groups inside the top 20%: the next 15%
(percentiles 81-95), the next 4% (96-99) and the top 1% (national
averages).  Each of our four CBO groups falls inside one ITEP group:

    81-90 pctile    -> ITEP next 15% (81-95)
    91-95 pctile    -> ITEP next 15% (81-95)
    96-99 pctile    -> ITEP next 4%
    Top 1 percent   -> ITEP top 1%

ITEP gives one rate for the whole next 15%, so the 81-90 and 91-95
groups get the same rate.  ITEP also ranks families within each state,
while CBO ranks households nationally, so the borders are close but not
identical.

We use ITEP's rates under 2024 law for every year, only to divide sales,
personal income, home property and other taxes among the four groups.
The amount per top-quintile household comes from our tax panel, which
uses Census state and local tax totals.  For property tax on homes we
use ITEP's broader "Home, Rent, Car--Individuals" rate as a proxy because
ITEP does not give a separate rate for homeowners.  We assume rent and
car taxes account for a small share of this measure in the top quintile.

    1. For each tax we multiply the ITEP rate by the group's CBO market
       income per household.  This gives us a weight, not an ITEP
       estimate of the dollars paid by that CBO group.
    2. We divide each weight by the household-weighted average for the
       four groups and multiply by the Top row's tax per household.

Before rounding, the household-weighted average for each of these taxes
equals the Top row's value.

    Example:
        group     households   income       rate   weight
        81-90     10 of 20     $200,000     3%     $6,000
        91-95      5 of 20     $300,000     3%     $9,000
        96-99      4 of 20     $500,000     2%     $10,000
        Top 1%     1 of 20     $2,000,000   1%     $20,000

    Average weight = (10 x $6,000 + 5 x $9,000 + 4 x $10,000
                      + 1 x $20,000) / 20 = $8,250.

    The top 1% pays $20,000 / $8,250, about 2.42 times the average.
    If our Top quintile pays $10,000, the top 1% pays
    ($20,000 / $8,250) x $10,000 = $24,242.

    The other groups: $7,273, $10,909 and $12,121.  Averaged over
    households, the four come back to $10,000.


Top 400 returns, 2015-2022
--------------------------
The IRS stopped publishing the top 400 after 2014.  We estimate them as
the top 0.001% total x the typical (median) ratio of the top 400 to the
top 0.001% over 2001-2014, with separate ratios for AGI and income tax.
We hold both wages as a share of AGI and the share of returns reporting
wages at their 2014 levels.


Checks
------
We round each dollar amount before adding up the tax and income totals.
After writing the CSV, the script stops if:
  1. A quintile's total taxes differ from the income panel by more
     than $2 per household.
  2. The four CBO groups' household-weighted mean differs from the Top
     row by more than 3% for government transfers, private transfers,
     federal taxes, state and local taxes or all taxes.  We check these
     totals, not each tax component.  CBO rounds both dollar amounts
     and household counts.  We print the range of earned income gaps
     without applying this test.
  3. Average earned income falls between successive rows available that
     year, from the top 1% per household to the top 400 per return.
  4. An IRS group exceeds its parent in aggregate dollars for any
     individual tax or for all taxes combined.  We multiply each
     amount by the number of households or returns in its row.  The
     parents are the next broader groups in the panel, not matched
     sets of households and tax returns.


Excise and estate taxes above the top 1%
----------------------------------------
To divide these taxes within the top 1%, we use estimates by Piketty,
Saez and Zucman (PSZ).  Their appendix table
"taxrates" gives, for every year 1913-2019, each tax as a share of
pre-tax income for the top 1%, 0.1%, 0.01%, 0.001% and top 400.  We keep
our own top 1% amounts and use PSZ to allocate them within the top 1%.
For 2020-2022 we use PSZ's 2019 rates.

    excise, customs        PSZ rule (see "The IRS groups"), using
                           PSZ's sales and excise tax rates.
    estate and gift        PSZ's shares of total estate tax for the
                           percentile groups, a rate ratio for the top 400.
    state sales tax        PSZ rule, using PSZ's sales and excise tax
                           rates (they include state and local ones).
    state property tax     PSZ rule, using PSZ's residential property tax
      on homes             rates.

    Example: our top 1% pays $5,000 in excise
    tax on $2,000,000 of AGI = 0.25%.  PSZ say the top 400 pay 92% of
    the top 1%'s rate.  A top-400 return with $200,000,000 of AGI pays
    0.25% x 0.92 x $200,000,000 = $460,000.

Estate tax is the exception.  PSZ's estate tax rate rises fast above the
top 1% (1.86 times the top 1%'s rate for the top 0.1% in 2019).  Applied to
IRS AGI, which is more concentrated than PSZ income, the rule gave the top
0.1% 101.1% of the top 1%'s estate tax in 2021.  So each IRS percentile
group gets PSZ's share of the estate tax of the next broader group:
(the group's PSZ estate tax rate / the parent's) x the group's share of
the parent's pre-tax income.

PSZ's tax rates are a share of pre-tax income including "pure" capital
gains (realized gains above 3% of national income, as noted in cell A120
of sheet "TG1").  PSZ's average incomes (sheet "TB3") leave these gains out,
so we don't use them.  Instead we get each group's share of its parent's
income from the same "taxrates" sheet, on the same income definition.
The parent's total tax rate is the income-weighted average of its two
parts (the group, and the rest of the parent), so the rates give the
income split:

    group income / rest income = (parent rate - rest rate)
                                 / (group rate - parent rate)

    Example: in 2019 the top 0.5% paid 33.03%, P99.5-99.9 paid 30.95%
    and the top 0.1% paid 34.55%.  With those rounded rates, group /
    rest is (33.03 - 30.95) / (34.55 - 33.03).
    Using the unrounded rates gives about 1.38, so the top 0.1% has
    1.38 / 2.38 = 58% of the top 0.5%'s income.
    The top 0.5% has 79% of the top 1%'s (same steps with P99-99.5), so
    using the unrounded shares gives the top 0.1% 45.6% of the top 1%'s
    income.

    We multiply the ratio of estate tax rates (1.092% for the top 0.1%
    and 0.588% for the top 1%) by the 45.6% income share.  With unrounded
    inputs the estate tax share is 84.8%.  If our top 1% pays $10.4B, the
    top 0.1% pays $10.4B x 84.8% = $8.8B.  We divide by the number of
    top 0.1% returns to get the tax per return.

The top 0.01% gets PSZ's share of the top 0.1%'s total, and the top 0.001%
PSZ's share of the top 0.01%'s.  PSZ publish no top-400 income, so the top
400 keep the rate rule, inside the top 0.001% (the top 1% before 2001):
the parent's estate tax / its AGI x PSZ's top-400 rate / PSZ's parent rate
x the top 400's AGI.

Limitation: PSZ's groups are not exactly our IRS groups.
PSZ rank adults by pre-tax income, splitting a married couple's income in
half (a couple with $10M counts as two adults with $5M each).  Our IRS groups
rank tax returns by AGI (the same couple is one return with $10M).  We
assume the ratio PSZ find for their top 0.1% also holds for the IRS top
0.1%, and so on for the other groups.  "Group AGI" above means the IRS
AGI per tax return for that group.

Missing data: we check both earlier panels for the required columns and
all five quintiles in each year.  We also check selected IRS and ITEP
headings, the years covered by the IRS wage tables and the PSZ rates
used in the calculations.  These checks do not test every input cell.
For Treasury estate and gift tax shares we use Paper 85 for 1979-2008,
the 2016 table for 2009-2015 and each year's table from 2016 on.


Sources
-------
CBO, The Distribution of Household Income, 2022 (January 2026), data for
    researchers, Tables 1, 3, 5 and 7 (Table 5 has each group's corporate
    tax borne by capital and by labor).  Appendix A for the 75% / 25%
    corporate tax split:
    https://www.cbo.gov/publication/61911
BEA, PCE price index (FRED series PCEPI), to turn CBO's 2022 dollars into
    each year's dollars: data/raw/bea/PCEPI_annual.csv
IRS Statistics of Income, Table 4.1 (returns, AGI and income tax by
    percentile, 2001-2022) and Tables 3 / 4.3 (wages and returns with
    wages by percentile):
    https://www.irs.gov/statistics/soi-tax-stats-individual-statistical-tables-by-tax-rate-and-income-percentile
IRS Statistics of Income, Table 1, returns with positive AGI, 1986-2009
    (top 1% AGI, used for 1992-2000):
    https://www.irs.gov/pub/irs-soi/09in01etr.xls
IRS, Form 1040 (2022), line 6b (taxable Social Security) and Schedule 1,
    line 7 (unemployment compensation), both part of AGI:
    https://www.irs.gov/pub/irs-prior/f1040--2022.pdf
    https://www.irs.gov/pub/irs-prior/f1040s1--2022.pdf
Congressional Research Service, Taxing Unemployment Insurance (UI)
    Benefits: Federal- and State-Level Tax Treatment During the COVID-19
    Pandemic, R47105, "Temporary Federal Income Tax Exclusions for UI Benefits":
    https://www.congress.gov/crs_external_products/R/HTML/R47105.web.html
IRS, The 400 Individual Income Tax Returns Reporting the Largest Adjusted
    Gross Incomes Each Year, 1992-2014, Table 1 (columns 9-10 for wages and
    average wages per return with wages):
    https://www.irs.gov/pub/irs-soi/14intop400.pdf
Treasury Office of Tax Analysis, estate and gift tax by income group:
    Paper 85 (2000), Table 12:
    https://home.treasury.gov/system/files/131/WP-85.pdf
    Distribution of Tax Burden, Current Law, 2016-2022, Table 001, e.g.:
    https://home.treasury.gov/system/files/131/Distribution-of-Tax-Burden-Current-Law-2022.xlsx
Piketty, Saez and Zucman, Distributional National Accounts, Appendix
    Tables II (February 2022 update), sheet "taxrates" (and sheet "TG1",
    cell A120, for the income definition behind the rates):
    https://gabriel-zucman.eu/files/PSZ2022AppendixTablesII(Distrib).xlsx
    Methods (sales and excise taxes include state and local ones):
    http://gabriel-zucman.eu/files/PSZ2018DataAppendix.pdf
ITEP, Who Pays? 7th edition (2024), data file
    ITEP_WhoPays7_Data_Jan2024rev.xlsx, row "Average Across All States":
    https://itep.org/wp-content/uploads/ITEP-Who-Pays-7th-edition.pdf
DOL, Comparison of State Unemployment Laws 2022, Table 2-1 (state UI
    taxable wage bases):
    https://oui.doleta.gov/unemploy/pdf/uilawcompar/2022/complete.pdf
Railroad Retirement Board, 2022 tax rates and earnings bases:
    https://rrb.gov/Employers/Publications/ProgramAndCircularLetters/PL22-01
SSA, Contribution and Benefit Base (Social Security wage base):
    https://www.ssa.gov/oact/cola/cbb.html

Output
------
output/top_percentile_taxes_transfers_panel.csv
"""

import os
import glob
import numpy as np
import pandas as pd


# ----------------------------------------------------------------------------
# File paths
# ----------------------------------------------------------------------------
# We look for raw inputs under <repo>/data/raw/ and read the two earlier
# panels from <repo>/output/, where we also write this panel.  Set DATA_ROOT
# or OUTPUT_DIR to override these paths.

HERE = os.path.dirname(os.path.abspath(__file__))   # the folder this script is saved in


def find_repo_root(start):
    # Walk up from the script's folder (at most 8 levels) to the first folder
    # that contains data/raw/.  If none is found, use the script's folder.
    cur = os.path.abspath(start)
    for _ in range(8):
        if os.path.isdir(os.path.join(cur, "data", "raw")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return os.path.abspath(start)


REPO_ROOT  = find_repo_root(HERE)
DATA_ROOT  = os.environ.get("DATA_ROOT")  or os.path.join(REPO_ROOT, "data", "raw")
OUTPUT_DIR = os.environ.get("OUTPUT_DIR") or os.path.join(REPO_ROOT, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


def find_file(pattern):
    """Return the last matching path in sorted order.  Stop if none match."""
    matches = sorted(glob.glob(os.path.join(DATA_ROOT, "**", pattern), recursive=True))
    if not matches:
        raise FileNotFoundError(f"No file matching '{pattern}' under {DATA_ROOT}")
    return matches[-1]


YEARS     = range(1979, 2023)   # income years 1979-2022
QUINTILES = ["Bottom", "Second", "Middle", "Fourth", "Top"]

# CBO's names for its four groups inside the top quintile -> our labels
SUBGROUPS = {"percentiles_81_90": "81-90 pctile",
             "percentiles_91_95": "91-95 pctile",
             "percentiles_96_99": "96-99 pctile",
             "top_1_percent":     "Top 1 percent"}

# Our short names for the IRS groups -> labels in the output
IRS_GROUPS = {"top0.1":   "Top 0.1 percent",
              "top0.01":  "Top 0.01 percent",
              "top0.001": "Top 0.001 percent"}

# Every tax column, named as in the tax panel.  The totals (fed_other,
# fed_total, sl_total, total_taxes) are added up from these in finish_row().
TAX_COLUMNS = ["fed_pit", "fed_payroll", "fed_excise", "fed_customs", "fed_social_other",
               "fed_estate", "fed_corporate", "sl_sales", "sl_income", "sl_property", "sl_mv_other",
               "sl_corporate", "sl_business_property"]


# ----------------------------------------------------------------------------
# Upstream panels (quintile rows)
# ----------------------------------------------------------------------------
# We take each quintile's income, transfers and tax components from the two
# earlier panels and its household count from CBO.  We recompute the totals.

def read_upstream(name, columns):
    """Read the required columns and check for all five quintiles each year."""
    path = os.path.join(OUTPUT_DIR, name)
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path} not found. Run the upstream script first.")
    df = pd.read_csv(path)
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise SystemExit(f"ERROR: {name} is missing columns {missing}. Rerun the latest upstream script.")
    # Keep the five quintile rows (drop "Average") and look rows up by (year, quintile).
    # Example: df.loc[(2022, "Top"), "fed_pit"] = the top quintile's federal income tax in 2022.
    df = df[df["quintile"].isin(QUINTILES)].set_index(["income_year", "quintile"])
    for year in YEARS:
        for q in QUINTILES:
            if (year, q) not in df.index:
                raise SystemExit(f"ERROR: {name} has no row for {year} {q}.")
    return df


tax_panel    = read_upstream("tax_distribution_panel.csv", TAX_COLUMNS)
income_panel = read_upstream("income_after_taxes_transfers_panel.csv",
                             ["earned", "govt_transfers", "priv_transfers", "taxes"])


# ----------------------------------------------------------------------------
# CBO Tables 1, 3, 5 and 7
# ----------------------------------------------------------------------------
# CBO ranks households by market income and publishes averages for the
# quintiles and for its four groups inside the top quintile.
# Table 1: households (millions, rounded to 0.1 million).
# Table 3: average income and transfers per household, 2022 dollars.
# Table 5: income components and corporate tax incidence, 2022 dollars.
# Table 7: average federal taxes per household, 2022 dollars.

def read_cbo(table_number):
    """Read one CBO table (all households only), looked up by (year, income group)."""
    path = find_file(f"households_ranked_by_market_inc_table_{table_number:02d}_*_1979_*.csv")
    df = pd.read_csv(path)
    df = df[df["household_type"] == "all_households"]   # all households, not just e.g. elderly
    return df.set_index(["year", "income_group"])


cbo_t01 = read_cbo(1)
cbo_t03 = read_cbo(3)
cbo_t05 = read_cbo(5)      # We use capital income to divide business property tax.
                           # We also use the top 1%'s corporate tax split, Social
                           # Security benefits and unemployment compensation.
cbo_t07 = read_cbo(7)

# CBO is in 2022 dollars, and everything else here is in current dollars.
# 2022 dollars -> current dollars:  value x PCE[year] / PCE[2022]
# Example: if prices in 2000 were 60% of 2022 prices, $10,000 (2022 dollars)
# = $10,000 x 0.60 = $6,000 in 2000 dollars.
pce = pd.read_csv(find_file("PCEPI_annual*.csv"))
pce["year"] = pd.to_datetime(pce.iloc[:, 0]).dt.year            # first column is the date, keep the year
pce_2022 = float(pce.loc[pce["year"] == 2022].iloc[0, 1])
to_current_dollars = dict(zip(pce["year"], pce.iloc[:, 1] / pce_2022))   # year -> PCE[year] / PCE[2022]


# ----------------------------------------------------------------------------
# Treasury: who pays the estate and gift tax (percent by income group)
# ----------------------------------------------------------------------------
# Treasury's Office of Tax Analysis estimates what percent of the estate and
# gift tax each income group bears.
# 1979-2008 use Office of Tax Analysis Paper 85 (2000), 2009-2015 use the
# 2016 table, and 2016-2022 use the table for that year.

estate_table = pd.read_csv(find_file("*treasury_estate_gift_shares.csv"))


def estate_shares_within_top(year):
    """Each CBO group's share of the top quintile's estate tax."""
    # Use the Treasury table assigned to this year.
    source = "paper85_2000" if year <= 2008 else ("ota_2016" if year <= 2015 else f"ota_{year}")
    t = estate_table[estate_table["source_id"] == source]
    if t.empty:
        raise SystemExit(f"ERROR: no Treasury estate tax shares for {year}.")
    pct = dict(zip(t["group"], t["share_pct"]))   # group -> percent of the estate tax, e.g. "p99_100" -> 80
    # Some tables split the top 1% into 99-99.9 and 99.9-100, so add them back together.
    top1  = pct["p99_100"] if "p99_100" in pct else pct["p99_99.9"] + pct["p99.9_100"]
    top20 = pct["p80_90"] + pct["p90_95"] + pct["p95_99"] + top1   # the whole top 20%
    # Each group's share of the top 20%'s estate tax.
    # Example: top 1% = 76%, top 20% = 95%  ->  76 / 95 = 0.80 of the top quintile's estate tax.
    return {"percentiles_81_90": pct["p80_90"] / top20,
            "percentiles_91_95": pct["p90_95"] / top20,
            "percentiles_96_99": pct["p95_99"] / top20,
            "top_1_percent":     top1 / top20}


# ----------------------------------------------------------------------------
# Piketty, Saez and Zucman: tax rates above the top 1%
# ----------------------------------------------------------------------------
# Sheet "taxrates" of PSZ's Appendix Tables II: one row per year (1913-2019),
# one column per tax and group, as a share of pre-tax income.
# Example: column "estatetaxtop400" in 2019 = 0.0147, i.e. the top 400
# pay 1.47% of their income in estate tax.

psz = pd.read_excel(find_file("PSZ2022AppendixTablesII*.xlsx"), sheet_name="taxrates").set_index("year")
PSZ_LAST_YEAR = 2019

# Our IRS group labels -> PSZ's column endings
PSZ_GROUPS = {"Top 0.1 percent":   "top0p1",
              "Top 0.01 percent":  "top0p01",
              "Top 0.001 percent": "top0p001",
              "Top 400 returns":   "top400"}


def psz_ratio(tax, label, year):
    """PSZ's rate for the group / PSZ's rate for the top 1%.
    tax = "salestax", "proprestax" (residential property) or "estatetax".
    Example: salestaxtop400 = 0.0222 and salestaxtop1 = 0.0241 -> 0.92."""
    y = min(year, PSZ_LAST_YEAR)                     # 2020-2022 use 2019
    group_rate = float(psz.loc[y, tax + PSZ_GROUPS[label]])
    top1_rate  = float(psz.loc[y, tax + "top1"])
    if not (group_rate >= 0 and top1_rate > 0):
        raise SystemExit(f"ERROR: PSZ taxrates has no {tax} rate for {label} or the top 1% in {y}.")
    return group_rate / top1_rate


# Each group's share of its parent group's pre-tax income, from PSZ's total tax
# rates (columns "tax" + group in the same "taxrates" sheet).  These rates and the
# estate tax rates share one income definition: pre-tax income including pure
# capital gains (sheet "TG1", cell A120).  PSZ's average incomes (sheet "TB3")
# leave those gains out, so mixing them with the rates would mix two definitions.
# The parent's rate is the income-weighted average of its two parts, the group
# and the rest of the parent:
#     parent rate x (group + rest income) = group rate x group income + rest rate x rest income
# so  group income / rest income = (parent rate - rest rate) / (group rate - parent rate).
# Each pair: group -> (parent, the rest of the parent).
PSZ_INCOME_SPLITS = {"top0p5":   ("top1",    "P99_P99p5"),
                     "top0p1":   ("top0p5",  "P99p5_P99p9"),
                     "top0p01":  ("top0p1",  "P99p9_P99p99"),
                     "top0p001": ("top0p01", "P99p99_P99p999")}


def psz_income_share(group, year):
    """Find the fraction of the larger group's PSZ income that goes to this group.

    Income includes pure capital gains.  We infer the split from total
    tax rates because those rates use the same income definition.

    group = "top0p5", "top0p1", "top0p01" or "top0p001".
    Example: in 2019 the top 0.1% had about 1.38 times the income of the
    rest of the top 0.5%, or 1.38 / (1 + 1.38) = 58% of the total.
    We use unrounded rates, shown above as 33.03%, 30.95% and 34.55%.
    """
    parent, rest = PSZ_INCOME_SPLITS[group]
    group_rate  = float(psz.loc[year, "tax" + group])
    parent_rate = float(psz.loc[year, "tax" + parent])
    rest_rate   = float(psz.loc[year, "tax" + rest])
    # The parent's rate must lie strictly between the two rates.  In some
    # years the very top pays a lower total rate than the band below it.
    if not ((group_rate - parent_rate) * (parent_rate - rest_rate) > 0):
        raise SystemExit(f"ERROR: PSZ total tax rates for {group}, {parent} and {rest} in {year} "
                         "don't give an income split.")
    ratio = (parent_rate - rest_rate) / (group_rate - parent_rate)
    return ratio / (1 + ratio)


def psz_estate_share(group, parent, year):
    """Estimate how much of the larger group's estate tax the smaller group pays.

    Use PSZ column endings for both groups, such as "top0p1" and "top1".
    Multiply the smaller group's share of income by its estate tax rate
    divided by the larger group's rate.  Both rates use PSZ income
    including pure capital gains.
    The top 0.1% sits inside the top 1% in two steps (via the top 0.5%).
    Example: in 2019 the two income shares, about 58% and 79%, gave 45.6%
    before rounding the inputs.  Applying the estate tax rate ratio
    (about 1.092% / 0.588%) gives 84.8% using the unrounded figures.
    """
    y = min(year, PSZ_LAST_YEAR)                     # 2020-2022 use 2019
    if group == "top0p1":
        income_share = psz_income_share("top0p5", y) * psz_income_share("top0p1", y)
    else:
        income_share = psz_income_share(group, y)
    group_rate  = float(psz.loc[y, "estatetax" + group])
    parent_rate = float(psz.loc[y, "estatetax" + parent])
    if not (group_rate >= 0 and parent_rate > 0):
        raise SystemExit(f"ERROR: PSZ has no estate tax for {group} or {parent} in {y}.")
    return group_rate / parent_rate * income_share


# ============================================================================
# IRS data: the groups above the top 1%
# ============================================================================
# CBO's richest group is the top 1%.  For richer groups we use IRS tax returns.

#   Group            Years       Where the group's AGI and income tax come from
#   top 0.1%         2001-2022   IRS Table 4.1                  (section A)
#   top 0.01%        2001-2022   IRS Table 4.1                  (section A)
#   top 0.001%       2001-2022   IRS Table 4.1                  (section A)
#   top 400 returns  1992-2014   IRS top-400 report             (section D)
#   top 400 returns  2015-2022   estimated from the top 0.001%  (section D)

# For each group we work out its taxes like this:

#   - Federal income tax: IRS amounts, estimated for the top 400 after 2014.
#   - Payroll tax: worked out from the group's wages with the payroll tax rules.
#   - For taxes we scale by AGI, the starting rate is our Top 1 percent
#     row's tax per household / IRS top 1% AGI per CBO top 1% household.

# So besides each group's own numbers we need two more things:
#   - Top 1% AGI, every year we have a group: Table 4.1 for 2001-2022
#     (section A) and an older IRS table for 1992-2000 (section B).  Before
#     2001 the top 400 are the only group, so section B is only for them.

#   - Wage share (the share of AGI that is wages): IRS Tables 3 / 4.3 for
#     the top 1%, 0.1%, 0.01% and 0.001% (section C), and the top-400
#     report for the top 400 (section D).  The top 1%'s wage share
#     is used to split its AGI into wages and non-wage income for the corporate
#     and business property tax rates.


# ----------------------------------------------------------------------------
# A. IRS Table 4.1: Top 0.1%, 0.01% and 0.001%, tax years 2001-2022
# ----------------------------------------------------------------------------
# For each year and group we read three numbers:
#   - number of tax returns
#   - total AGI ($ millions)
#   - total federal income tax ($ millions)

# We use these to get AGI per return and income tax per return for each group.
# We also read the top 1% AGI, which links CBO's top 1% taxes to the IRS groups.
# Row and column numbers below are zero-based, as in pandas iloc.
# Spreadsheet layout: each of the three numbers is its own block of rows, one row
# per year.  Columns: 2 = top 0.001%, 3 = top 0.01%, 4 = top 0.1%, 5 = top 1%.

irs41 = pd.read_excel(find_file("*in41ts*.xls*"), header=None)   # read as a plain grid of cells

# Which row each block's header is on, and the words that header should contain.
IRS41_BLOCKS  = {"returns": (6,  "number of returns"),
                 "agi_m":   (75, "adjusted gross income (millions"),
                 "tax_m":   (98, "total income tax (millions")}
IRS41_COLUMNS = {"all": 1, "top0.001": 2, "top0.01": 3, "top0.1": 4, "top1": 5}
IRS41_YEARS   = range(2001, 2023)

# Check the top 1% column really is the top 1%.
if "top\n1 percent" not in str(irs41.iloc[3, 5]).lower():
    raise SystemExit("ERROR: IRS Table 4.1 column 5 is not the top 1%. Check the file layout.")

irs = {}          # irs[year][group] = {"returns", "agi_m", "tax_m"}
# Read each block.  We check the header and each year so a change in the IRS
# layout stops the script instead of reading the wrong numbers.
# Example: irs[2022]["top0.1"]["returns"] = number of returns in the top 0.1% in 2022.
for item, (header_row, label) in IRS41_BLOCKS.items():
    if label not in str(irs41.iloc[header_row, 0]).lower():
        raise SystemExit(f"ERROR: IRS Table 4.1 row {header_row} is not '{label}'. Check the file layout.")
    for i, year in enumerate(IRS41_YEARS):
        row = header_row + 1 + i        # years start on the row after the header
        if int(float(irs41.iloc[row, 0])) != year:
            raise SystemExit(f"ERROR: IRS Table 4.1 row {row} is not {year}. Check the file layout.")
        for group, col in IRS41_COLUMNS.items():
            irs.setdefault(year, {}).setdefault(group, {})[item] = float(irs41.iloc[row, col])


# ----------------------------------------------------------------------------
# B. Top 1% AGI for 1992-2000 (from an older IRS table, 09in01etr.xls)
# ----------------------------------------------------------------------------
# The top 400 data starts in 1992, but Table 4.1 above starts in 2001.

# We need the top 1%'s AGI to turn CBO's top 1% taxes into a rate on AGI,
# so for 1992-2000 we take it from this older IRS table (09in01etr.xls).
# From 2001 on we use Table 4.1.
# Spreadsheet layout: the AGI block ($ millions) has its header on row 81 and
# one row per year from 1986, starting on row 82.  Column 2 = top 1%.
# Example: 1992 -> $523,586 million.

irs_old = pd.read_excel(find_file("09in01etr.xls"), header=None)
if "adjusted gross income (millions" not in str(irs_old.iloc[81, 0]).lower() \
        or "top\n1 percent" not in str(irs_old.iloc[3, 2]).lower():
    raise SystemExit("ERROR: IRS 09in01etr.xls layout changed. Check rows 3 and 81.")

top1_agi_old = {}  # top1_agi_old[year] = top 1% AGI in $ millions
for year in range(1992, 2001):
    row = 82 + (year - 1986)   # the sheet starts at 1986 on row 82, so 1992 is row 88
    if int(float(irs_old.iloc[row, 0])) != year:
        raise SystemExit(f"ERROR: IRS 09in01etr.xls row {row} is not {year}.")
    top1_agi_old[year] = float(irs_old.iloc[row, 2])


# ----------------------------------------------------------------------------
# C. Wages as a share of AGI, top 1%, 0.1%, 0.01% and 0.001%, 2014-2022
# ----------------------------------------------------------------------------
# Example: the top 0.1% has $10M AGI, of which $2M is wages -> 20% wage share.
# We need this because some taxes follow wages and some follow non-wage income:
#   - payroll tax: wages only
#   - corporate tax: non-wage income and wages in proportion to the top 1%'s
#     capital and labor shares of corporate tax, not the national 75% / 25%
#   - business property tax: non-wage income only

# The IRS starts these tables in 2014.  Earlier years: see section E below.
# Spreadsheet layout: one file per year (NNin03etr.xls for 2014-2018,
# NNin43ts.xls from 2019).  Rows 9-12 = top 0.001%, 0.01%, 0.1%, 1%.
# Column 1 = number of returns, column 3 = AGI, column 4 = number of returns
# with wages, column 5 = salaries and wages.
IRS_WAGE_ROWS = {"top0.001": (9, ".001 percent"), "top0.01": (10, ".01 percent"), "top0.1": (11, ".1 percent"),
                 "top1": (12, "1 percent")}

wage_share = {}     # wage_share[year][group]
earner_share = {}   # earner_share[year][group]: share of returns that report any wages
wage_totals = {}    # (returns, AGI, returns with wages, wages) by year and group.
                    # AGI and wages are in thousands of dollars.
# Loop over every one of those files we can find.
for path in (glob.glob(os.path.join(DATA_ROOT, "**", "*in03etr*.xls"), recursive=True)
             + glob.glob(os.path.join(DATA_ROOT, "**", "*in43ts*.xls"), recursive=True)):
    year  = 2000 + int(os.path.basename(path)[:2])   # "22in43ts.xls" -> 2022
    sheet = pd.read_excel(path, header=None)
    for group, (row, label) in IRS_WAGE_ROWS.items():
        if label not in str(sheet.iloc[row, 0]):
            raise SystemExit(f"ERROR: {os.path.basename(path)} row {row} is not '{label}'.")
        # Wage share = wages / AGI.  Example: $40B wages / $200B AGI = 0.20.
        wage_share.setdefault(year, {})[group] = float(sheet.iloc[row, 5]) / float(sheet.iloc[row, 3])
        # Example: in 2022 the share of top 0.001% returns reporting wages
        # was 1,173 / 1,538, or 0.76.
        earner_share.setdefault(year, {})[group] = float(sheet.iloc[row, 4]) / float(sheet.iloc[row, 1])
        # The raw totals, kept for the pre-2014 wage estimate (section E).
        wage_totals.setdefault(year, {})[group] = tuple(float(sheet.iloc[row, c]) for c in (1, 3, 4, 5))

missing = [y for y in range(2014, 2023) if y not in wage_share]
if missing:
    raise SystemExit(f"ERROR: IRS percentile income tables missing for {missing} (data/raw/irs_soi/).")


# ----------------------------------------------------------------------------
# D. The top 400: the 400 returns with the largest AGI, 1992-2014
# ----------------------------------------------------------------------------
# IRS Statistics of Income, "The 400 Individual Income Tax Returns Reporting
# the Largest Adjusted Gross Incomes Each Year, 1992-2014", Table 1
# (data/raw/forbes-400-irs/14intop400.pdf), columns 4, 140 and 9.
# Totals for all 400 returns, $ thousands:
#          (adjusted gross income, total income tax, salaries and wages)
top400_irs = {
    1992: ( 18_716_032,  4_936_897,  4_907_119),
    1993: ( 18_527_854,  5_437_295,  3_073_467),
    1994: ( 18_466_682,  5_275_239,  1_873_910),
    1995: ( 20_345_145,  6_088_571,  2_870_395),
    1996: ( 29_883_593,  8_309_376,  3_329_743),
    1997: ( 37_216_831,  8_991_855,  4_374_872),
    1998: ( 44_195_098,  9_731_299,  5_542_892),
    1999: ( 53_543_167, 11_900_254,  7_851_599),
    2000: ( 69_566_247, 15_507_223, 11_619_416),
    2001: ( 52_439_444, 11_981_382,  8_010_118),
    2002: ( 41_623_784,  9_522_648,  4_902_371),
    2003: ( 52_496_648, 10_250_277,  5_986_367),
    2004: ( 69_110_866, 12_550_332,  8_653_750),
    2005: ( 85_565_478, 15_599_966,  7_380_281),
    2006: (105_322_274, 18_086_563,  7_806_073),
    2007: (137_903_411, 22_924_540,  9_000_235),
    2008: (108_204_064, 19_593_085,  8_852_430),
    2009: ( 80_966_919, 16_116_865,  6_942_218),
    2010: (106_054_960, 19_133_979,  5_186_067),
    2011: ( 87_938_355, 15_047_444,  4_940_546),
    2012: (134_277_630, 22_449_298, 10_095_362),
    2013: (105_973_516, 24_257_763,  8_951_007),
    2014: (127_127_267, 29_405_179,  5_682_344),
}

# Same report, Table 1, column 10: average wages per return that reports
# wages, $ thousands.  Returns with wages = total wages / this average.
# Example: in 1992, 4,907,119 / 13,407 gives about 366 of the 400 returns.
# Both amounts are in thousands of dollars.
TOP400_AVG_WAGES = {
    1992: 13_407, 1993:  8_909, 1994:  5_324, 1995:  8_248, 1996:  9_651, 1997: 12_755,
    1998: 15_658, 1999: 22_958, 2000: 34_582, 2001: 24_273, 2002: 14_547, 2003: 17_923,
    2004: 26_223, 2005: 22_230, 2006: 23_371, 2007: 29_413, 2008: 28_373, 2009: 22_322,
    2010: 16_464, 2011: 15_585, 2012: 32_049, 2013: 31_297, 2014: 18_941,
}


def top400_earner_share(year):
    """Estimate the fraction of the top 400 reporting wages.  After 2014 use 2014's fraction."""
    y = min(year, 2014)
    return top400_irs[y][2] / TOP400_AVG_WAGES[y] / 400


# 2015-2022: IRS stopped publishing.  Estimate = the top 0.001% total x the
# typical (median) ratio of the top 400 to the top 0.001% over 2001-2014.
# We hold both the wage share and the share of returns with wages at 2014.
# Example: if the top 400 usually have 30% of the top 0.001%'s AGI, and
# the top 0.001% have $300B in 2020, the top 400 have $90B, or $225M per return.
overlap = [y for y in top400_irs if y >= 2001]     # years both tables cover (2001-2014)
TOP400_AGI_RATIO = float(np.median([top400_irs[y][0] / 1000 / irs[y]["top0.001"]["agi_m"] for y in overlap]))
TOP400_TAX_RATIO = float(np.median([top400_irs[y][1] / 1000 / irs[y]["top0.001"]["tax_m"] for y in overlap]))


def top400(year):
    """AGI and income tax per top-400 return, and wages as a share of total AGI."""
    # 1992-2014: the IRS numbers.  They are totals in $ thousands, so x 1000 and / 400.
    if year in top400_irs:
        agi_k, tax_k, wages_k = top400_irs[year]
        return agi_k * 1000 / 400, tax_k * 1000 / 400, wages_k / agi_k
    # 2015-2022: estimated from the top 0.001% ($ millions, so x 1e6), wage share held at 2014.
    agi = irs[year]["top0.001"]["agi_m"] * TOP400_AGI_RATIO * 1e6 / 400
    tax = irs[year]["top0.001"]["tax_m"] * TOP400_TAX_RATIO * 1e6 / 400
    return agi, tax, top400_irs[2014][2] / top400_irs[2014][0]


# ----------------------------------------------------------------------------
# E. Wages before 2014, built up from the top 400
# ----------------------------------------------------------------------------
# Before 2014 our IRS tables give wages for the top 400 (section D) but
# not for the percentile groups.  In 2001 wages made up 15% of the top
# 400's AGI.  Applying the top 0.001%'s 2014 wage share of 7.8% to that
# entire group in 2001 could put its wages and payroll tax below those
# of the 400 returns it includes.
#
# We start with reported wages for the top 400.  For each band outside
# those returns, we use that band's 2014 wage share and share of returns
# reporting wages (IRS Table 3, 14in03etr.xls, and the top-400 report).
#   group           = the group inside it   + the rest
#   top 0.001%      = top 400               + top 0.001% minus top 400
#   top 0.01%       = top 0.001%            + top 0.01% minus top 0.001%
#   top 0.1%        = top 0.01%             + top 0.1% minus top 0.01%
#   top 1%          = top 0.1%              + top 1% minus top 0.1%
# 1992-2000 have no IRS 0.1%-0.001% groups, so the top 1% = top 400 + the rest.
# Example: in 2014 the top 0.001% reported $207.1B of AGI and $16.2B of
# wages.  The top 400 reported $127.1B and $5.7B.  Subtracting before
# rounding gives $80.0B of AGI and $10.6B of wages for the rest (13.2%).
# Suppose the rest had $40B of AGI in 2001.  We would add $40B x 13.2%,
# about $5.3B, to the top 400's reported $8.0B for a total of $13.3B.

def band_2014(group, inside):
    """Find the 2014 wage and earner shares for the band between two cutoffs.

    Subtract the inner group's totals first, then calculate wages as a
    share of AGI and the fraction of remaining returns reporting wages.
    The outer group is "top1", "top0.1", "top0.01" or "top0.001".
    The inner group is the next smaller group available or "top400".
    """
    returns, agi, earners, wages = wage_totals[2014][group]
    if inside == "top400":
        agi_k, tax_k, wages_k = top400_irs[2014]
        inside_values = (400, agi_k, wages_k / TOP400_AVG_WAGES[2014], wages_k)
    else:
        inside_values = wage_totals[2014][inside]
    returns, agi = returns - inside_values[0], agi - inside_values[1]
    earners, wages = earners - inside_values[2], wages - inside_values[3]
    return wages / agi, earners / returns


def early_wages(year):
    """Estimate wage and earner shares for each available group in 1992-2013.

    Return {group: (wage share, earner share)}.  Before 2001 the top 1%
    has no return count here, so its earner share is None.
    We use millions of dollars here, as in IRS Table 4.1.  We divide the
    top 400's totals in thousands (section D) by 1,000.
    """
    agi_k, tax_k, wages_k = top400_irs[year]
    # Start with the top 400's actual totals.
    inside, inside_returns, inside_agi = "top400", 400, agi_k / 1000
    inside_wages, inside_earners = wages_k / 1000, wages_k / TOP400_AVG_WAGES[year]
    if year in irs:
        groups = ["top0.001", "top0.01", "top0.1", "top1"]
    else:
        groups = ["top1"]                                # 1992-2000: top 1% only
    result = {}
    for group in groups:
        if group in irs.get(year, {}):
            returns, agi = irs[year][group]["returns"], irs[year][group]["agi_m"]
        else:
            # Before 2001 we read only top 1% AGI from section B.  We do not
            # need a return count or earner share for the top 1% because its
            # payroll tax comes from CBO.
            returns, agi = None, top1_agi_old[year]
        share_rest, earners_rest = band_2014(group, inside)
        # This group = the group inside it + the rest at the 2014 band shares.
        wages = inside_wages + (agi - inside_agi) * share_rest
        if returns is None:
            result[group] = (wages / agi, None)
            continue
        earners = inside_earners + (returns - inside_returns) * earners_rest
        result[group] = (wages / agi, earners / returns)
        inside, inside_returns, inside_agi = group, returns, agi
        inside_wages, inside_earners = wages, earners
    return result


def group_wages(year, group):
    """Wage share and share of returns with wages for an IRS percentile group.
    We use IRS figures from 2014 on and build up earlier years from the
    top 400.  For the top 1% before 2001 the second share is None.
    """
    if year >= 2014:
        return wage_share[year][group], earner_share[year][group]
    return early_wages(year)[group]


# ----------------------------------------------------------------------------
# Payroll tax on a given amount of wages (employee + employer shares)
# ----------------------------------------------------------------------------
# Social Security: 12.4% up to the wage base (10.4% in 2011-2012, the payroll
# tax holiday).  Medicare: 2.9% on all wages from 1994, capped before then.
# Additional Medicare tax from 2013: 0.9% above $250,000 (the joint-return
# threshold, since most of these returns are joint).  Social Security wage
# bases: SSA, Contribution and Benefit Base, https://www.ssa.gov/oact/cola/cbb.html

SS_WAGE_BASE = {
    1992: 55500,  1993: 57600,  1994: 60600,  1995: 61200,  1996: 62700,  1997: 65400,
    1998: 68400,  1999: 72600,  2000: 76200,  2001: 80400,  2002: 84900,  2003: 87000,
    2004: 87900,  2005: 90000,  2006: 94200,  2007: 97500,  2008: 102000, 2009: 106800,
    2010: 106800, 2011: 106800, 2012: 110100, 2013: 113700, 2014: 117000, 2015: 118500,
    2016: 118500, 2017: 127200, 2018: 128400, 2019: 132900, 2020: 137700, 2021: 142800,
    2022: 147000,
}
MEDICARE_WAGE_CAP = {1992: 130200, 1993: 135000}      # no cap from 1994


def payroll_tax(wages, year):
    # Example: $1,000,000 in wages in 2022.
    #   Social Security: $147,000 wage base x 12.4%       = $18,228
    #   Medicare:        $1,000,000 x 2.9%                = $29,000
    #   Extra Medicare:  ($1,000,000 - $250,000) x 0.9%   =  $6,750
    #   Total                                             = $53,978
    ss_rate  = 0.104 if year in (2011, 2012) else 0.124
    medicare = min(wages, MEDICARE_WAGE_CAP.get(year, wages)) * 0.029   # no cap = all wages
    if year >= 2013:
        medicare += max(0.0, wages - 250_000) * 0.009
    return min(wages, SS_WAGE_BASE[year]) * ss_rate + medicare


def employer_payroll_tax(wages, year):
    """The employer's share: 6.2% Social Security up to the wage base (the
    2011-2012 holiday cut only the worker's half) + 1.45% Medicare.  The extra
    0.9% Medicare is the worker's alone.
    Example: on $1,000,000 of wages in 2022, the employer pays
    $147,000 x 6.2% + $1,000,000 x 1.45% = $23,614."""
    medicare_wages = min(wages, MEDICARE_WAGE_CAP.get(year, wages))
    return min(wages, SS_WAGE_BASE[year]) * 0.062 + medicare_wages * 0.0145


# ----------------------------------------------------------------------------
# ITEP: state and local taxes as a share of income inside the top 20%
# ----------------------------------------------------------------------------
# ITEP, Who Pays? 7th edition (January 2024), data file, row "Average Across
# All States".  Columns: next 15% (percentiles 81-95), next 4% (96-99), top 1%.

# Our tax column -> the ITEP sheet that has its rates.
ITEP_SHEETS = {"sl_sales":    "SE_TOTAL",     # all sales and excise taxes
               "sl_income":   "INC_PIT",      # personal income tax
               "sl_property": "PROP_IND",     # "Home, Rent, Car--Individuals"
                                              # is our proxy for the split of
                                              # homeowners' property tax only.
                                              # ITEP gives no separate rate.
               "sl_mv_other": "OTH_TOTAL"}    # other taxes
# Our CBO group -> which of ITEP's three rates it uses (0 = next 15%, 1 = next 4%, 2 = top 1%).
ITEP_GROUP = {"percentiles_81_90": 0,
              "percentiles_91_95": 0,
              "percentiles_96_99": 1,
              "top_1_percent":     2}

itep_file  = find_file("ITEP_WhoPays7_Data*.xlsx")
itep_rates = {}   # itep_rates[tax] = three rates: next 15%, next 4%, top 1%
for item, sheet in ITEP_SHEETS.items():
    t = pd.read_excel(itep_file, sheet_name=sheet, header=None)
    if list(t.iloc[4, 5:8]) != ["Next 15%", "Next 4%", "Top 1%"]:
        raise SystemExit(f"ERROR: ITEP sheet {sheet} columns are not next 15% / next 4% / top 1%.")
    row = t[t[0] == "Average Across All States"]
    if len(row) != 1:
        raise SystemExit(f"ERROR: ITEP sheet {sheet} has no 'Average Across All States' row.")
    # Example: sales tax = [2.9, 2.0, 1.0] percent of income.
    itep_rates[item] = row.iloc[0, 5:8].astype(float).to_numpy()


def finish_row(row):
    """Round the parts, then add up totals from the rounded parts.
    That way the totals always equal the sum of the columns shown."""
    for col in TAX_COLUMNS + ["earned_income", "govt_transfers", "priv_transfers"]:
        row[col] = int(round(row[col]))
    row["fed_other"]   = row["fed_excise"] + row["fed_customs"] + row["fed_social_other"] + row["fed_estate"]
    row["fed_total"]   = row["fed_pit"] + row["fed_payroll"] + row["fed_corporate"] + row["fed_other"]
    row["sl_total"]    = (row["sl_sales"] + row["sl_income"] + row["sl_property"] + row["sl_mv_other"]
                          + row["sl_corporate"] + row["sl_business_property"])
    row["total_taxes"] = row["fed_total"] + row["sl_total"]
    transfers = row["govt_transfers"] + row["priv_transfers"]
    row["income_after_transfers_taxes"] = row["earned_income"] + transfers - row["total_taxes"]
    # income after taxes and transfers as a percent of earned income
    row["iat_pct_earned"]     = round(row["income_after_transfers_taxes"] / row["earned_income"] * 100, 1)
    # taxes minus government transfers as a percent of earned income (negative = net recipient).
    # Private transfers aren't subtracted, since they don't come from government.
    row["net_tax_pct_earned"] = round((row["total_taxes"] - row["govt_transfers"]) / row["earned_income"] * 100, 1)
    return row


# ----------------------------------------------------------------------------
# Build the panel
# ----------------------------------------------------------------------------

rows = []          # one entry per group per year

for year in YEARS:
    nominal = to_current_dollars[year]   # multiply CBO's 2022 dollars by this to get this year's dollars

    # Small helpers to look up a CBO number for this year and group.

    def households(group):
        return float(cbo_t01.loc[(year, group), "num_households"]) * 1e6   # millions -> households

    def cbo_income(group, column):      # Table 3, current dollars
        return float(cbo_t03.loc[(year, group), column]) * nominal

    def cbo_tax(group, column):         # Table 7, current dollars
        return float(cbo_t07.loc[(year, group), column]) * nominal

    def cbo_capital(group):             # Table 5: capital income per household (the tax panel's list)
        # Left in 2022 dollars: it is only used as a ratio, so the price level cancels out.
        return sum(float(cbo_t05.loc[(year, group), col]) for col in
                   ["business_inc", "capital_gains", "tax_exempt_interest", "taxable_interest",
                    "positive_rental_inc", "dividends"])

    def cbo_corporate_capital_share(group):   # Table 5: share of the group's corporate tax on capital
        # CBO puts 75% of all corporate tax on capital income and 25% on wages, nationally.
        # Inside a group the split differs: the top 1% has much more capital income than wages.
        # Example: $95,000 borne by capital, $5,000 borne by labor -> 0.95.
        capital = float(cbo_t05.loc[(year, group), "corp_tax_borne_by_capital"])
        labor   = float(cbo_t05.loc[(year, group), "corp_tax_borne_by_labor"])
        return capital / (capital + labor)

    # Quintile rows: use the earlier panels for income, transfers and taxes.
    # n_households is CBO's household count (Table 1).
    for cbo_name, q in zip(["lowest_quintile", "second_quintile", "middle_quintile",
                            "fourth_quintile", "highest_quintile"], QUINTILES):
        row = {"income_year": year, "group": q, "n_households": int(households(cbo_name)),
               "earned_income":  income_panel.loc[(year, q), "earned"],
               "govt_transfers": income_panel.loc[(year, q), "govt_transfers"],
               "priv_transfers": income_panel.loc[(year, q), "priv_transfers"],
               "source": "CBO households"}
        for col in TAX_COLUMNS:
            row[col] = tax_panel.loc[(year, q), col]
        rows.append(finish_row(row))

    top      = rows[-1]                                  # the Top quintile row (the last one added)
    top_cbo  = "highest_quintile"
    # CBO's transfers to the top quintile (social insurance + means-tested).
    top_cbo_transfers = (cbo_income(top_cbo, "social_insurance_benefits")
                         + cbo_income(top_cbo, "means_tested_transfers"))
    estate_share = estate_shares_within_top(year)       # each group's share of the top 20%'s estate tax

    # State and local taxes, step 1: multiply ITEP's rate by CBO market income
    # per household.  We use the result only as a relative weight.
    # Example: a 1% rate x $2,000,000 = $20,000.
    def itep_weight(item, g):
        return itep_rates[item][ITEP_GROUP[g]] * cbo_income(g, "market_inc")

    # The average weight per top-20% household (each group counted by its households).
    # Example: (10 x $6,000 + 5 x $9,000 + 4 x $10,000 + 1 x $20,000) / 20 = $8,250.
    weight_average = {}
    for item in ITEP_SHEETS:
        total = 0.0
        for g in SUBGROUPS:
            total += itep_weight(item, g) * households(g)
        weight_average[item] = total / sum(households(g) for g in SUBGROUPS)

    # The four CBO groups inside the top quintile
    # We use CBO market income and four federal taxes directly.  We divide
    # the other taxes and transfers as described in the module docstring.
    for g, label in SUBGROUPS.items():
        income = cbo_income(g, "market_inc")             # CBO market income (includes the federal corporate tax)
        cbo_transfers = cbo_income(g, "social_insurance_benefits") + cbo_income(g, "means_tested_transfers")
        # State corporate tax follows CBO's federal corporate tax.
        sl_corporate = top["sl_corporate"] * cbo_tax(g, "corporate_inc_tax") / cbo_tax(top_cbo, "corporate_inc_tax")
        # Business property tax follows capital income.  Example: if the top
        # 1% has 6 times the top quintile's capital income per household, we
        # assign it 6 times the business property tax per household.
        sl_business_property = top["sl_business_property"] * cbo_capital(g) / cbo_capital(top_cbo)
        row = {"income_year": year, "group": label, "n_households": int(households(g)),
               "earned_income":    income + sl_corporate + sl_business_property,
               "fed_corporate":    cbo_tax(g, "corporate_inc_tax"),
               "sl_corporate":     sl_corporate,
               "sl_business_property": sl_business_property,
               "govt_transfers":   top["govt_transfers"] * cbo_transfers / top_cbo_transfers,
               "priv_transfers":   top["priv_transfers"],
               "fed_pit":          cbo_tax(g, "individual_inc_tax"),
               "fed_payroll":      cbo_tax(g, "payroll_taxes"),
               "fed_excise":       cbo_tax(g, "excise_taxes"),
               "fed_customs":      top["fed_customs"] * cbo_tax(g, "excise_taxes") / cbo_tax(top_cbo, "excise_taxes"),
               "fed_social_other": top["fed_social_other"] * cbo_tax(g, "payroll_taxes") / cbo_tax(top_cbo, "payroll_taxes"),
               # Estate tax: Top quintile's total dollars x the group's share / the group's households.
               # Example: $2,000 x 26M households = $52B, x 80% = $41.6B, / 1.3M = $32,000.
               "fed_estate":       top["fed_estate"] * households(top_cbo) * estate_share[g] / households(g),
               "source": "CBO households"}
        # State and local taxes, step 2: multiply the Top row's tax by the
        # group's weight relative to the household-weighted average.
        # Example: $20,000 / $8,250 is about 2.42 times the average.
        # We use the full ratio: ($20,000 / $8,250) x $10,000 = $24,242.
        for col in ["sl_sales", "sl_income", "sl_property", "sl_mv_other"]:
            row[col] = top[col] * itep_weight(col, g) / weight_average[col]
        rows.append(finish_row(row))

    top1 = rows[-1]                                      # the Top 1 percent row

    # IRS percentile groups and the 400 largest returns (per tax return)
    irs_rows = []                                        # (label, returns, AGI, income tax, wage share,
                                                         #  share of returns with wages, source)
    # Table 4.1 reports millions of dollars.  Multiply by 1e6 and divide by returns.
    # Wage shares exist from 2014 on.  Earlier years are built up from the top 400 (section E).
    if year in irs:
        for g, label in IRS_GROUPS.items():
            n = irs[year][g]["returns"]
            irs_rows.append((label, n, irs[year][g]["agi_m"] * 1e6 / n, irs[year][g]["tax_m"] * 1e6 / n,
                             *group_wages(year, g), "IRS returns"))
    if year >= 1992:                                     # the top 400 start in 1992
        agi, tax, share = top400(year)
        irs_rows.append(("Top 400 returns", 400, agi, tax, share, top400_earner_share(year),
                         "IRS returns" if year in top400_irs else "IRS returns, estimated"))

    if not irs_rows:                                     # before 1992: no IRS groups
        continue

    # Top 1%'s AGI per CBO top 1% household, so the top 1% and the IRS groups are
    # both measured in AGI.  Example: $3.31 trillion / 1.2M households = $2.76M.
    top1_agi_m = irs[year]["top1"]["agi_m"] if year in irs else top1_agi_old[year]
    top1_income = top1_agi_m * 1e6 / households("top_1_percent")

    # We compare each IRS group's non-wage AGI and wages per return with
    # the corresponding amounts per CBO top 1% household.
    # Example: $2M income with a 40% wage share -> $1.2M non-wage, $0.8M wages.
    top1_wage_share = group_wages(year, "top1")[0]       # section E before 2014
    top1_nonwage = top1_income * (1 - top1_wage_share)
    top1_wages   = top1_income * top1_wage_share

    # To avoid counting benefits twice, we subtract the estimated taxable
    # benefits from AGI.  We use CBO's top 1% averages and assume the maximum
    # taxable share of Social Security (85% from 1994, 50% in 1984-1993).
    # For unemployment benefits we apply the general rule in effect since
    # 1987: full inclusion in AGI.  We do not model the temporary exclusions
    # in 2009 and 2020 for these IRS groups (CRS R47105).
    # Example: $10,000 x 0.85 + $500 = $9,000.
    ss_taxable_share = 0.85 if year >= 1994 else 0.50
    top1_social_security = float(cbo_t05.loc[(year, "top_1_percent"), "social_security"]) * nominal
    top1_unemployment    = float(cbo_t05.loc[(year, "top_1_percent"), "unemployment_insurance"]) * nominal
    transfers_in_agi = ss_taxable_share * top1_social_security + top1_unemployment

    # The top 1%'s own corporate tax split (CBO Table 5), not the national 75/25.
    top1_capital_share = cbo_corporate_capital_share("top_1_percent")

    # Estate tax: for each IRS percentile group we use PSZ's share of its
    # parent's total.  For the top 400 we use the parent's rate instead.
    # parent_estate_total = the parent group's total estate tax, starting with the top 1%.
    # Example: top 1% pays $8,000 x 1.3M households = $10.4B.
    parent_estate_total = top1["fed_estate"] * households("top_1_percent")
    parent_psz = "top1"                                  # PSZ column ending for the parent
    parent_estate_rate = top1["fed_estate"] / top1_income   # parent's estate tax / its AGI
    parent_label = "Top 1 percent"

    for label, n, agi, tax, share, earners, source in irs_rows:
        # Excise and customs: the top 1%'s tax as a share of its AGI,
        # x PSZ's ratio for this group, x this group's AGI.
        # Example: $5,000 excise / $2,000,000 income = 0.25%, x 0.92 (PSZ) x $200,000,000 AGI
        # = $460,000.
        sales_ratio  = psz_ratio("salestax",  label, year)
        excise_share  = top1["fed_excise"]  / top1_income * sales_ratio
        customs_share = top1["fed_customs"] / top1_income * sales_ratio
        # Top 0.1%, 0.01% and 0.001%: multiply the parent's aggregate estate
        # tax by the share we infer from PSZ, then divide by returns.
        # Example: $10.4B x 84.8% = $8.8B, / 157,000 returns = $56,000 per return.
        if label != "Top 400 returns":
            group_psz = PSZ_GROUPS[label]
            estate_total = parent_estate_total * psz_estate_share(group_psz, parent_psz, year)
            fed_estate = estate_total / n
        # Top 400: PSZ publish no top-400 income, so we keep the rate rule, inside the
        # top 0.001% (or the top 1% before 2001): the parent's estate tax / its AGI,
        # x PSZ's top-400 rate / PSZ's parent rate, x the top 400's AGI.
        # Example: 2.0% x 1.06 x $250,000,000 = $5,300,000.
        else:
            estate_ratio = psz_ratio("estatetax", label, year)
            if parent_label != "Top 1 percent":
                estate_ratio = estate_ratio / psz_ratio("estatetax", parent_label, year)
            fed_estate = parent_estate_rate * estate_ratio * agi
        # Non-wage AGI and wages relative to the top 1%'s.  Example: $10M AGI with a
        # 20% wage share = $8M non-wage and $2M wages.  The top 1% has $1M non-wage and $0.67M
        # wages -> nonwage_ratio 8, wage_ratio 3.
        nonwage_ratio = agi * (1 - share) / top1_nonwage
        wage_ratio    = agi * share / top1_wages
        # Corporate tax: the top 1%'s capital part follows non-wage AGI, its labor part
        # follows wages.  The split is the top 1%'s own (CBO Table 5), not CBO's national 75/25.
        # Example: 95% on capital: 0.95 x 8 + 0.05 x 3 = 7.75.
        corporate_ratio = top1_capital_share * nonwage_ratio + (1 - top1_capital_share) * wage_ratio
        fed_corporate = top1["fed_corporate"] * corporate_ratio
        sl_corporate  = top1["sl_corporate"] * corporate_ratio
        # We assign business property tax entirely to capital, using non-wage AGI.
        sl_business_property = top1["sl_business_property"] * nonwage_ratio
        # Apply one Social Security cap per return with wages.  In this
        # example, 1,173 of 1,538 returns report wages (about 76%).
        # An average of $15 million across all returns implies about
        # $19.7 million per wage return.  We calculate payroll tax on
        # that amount, then multiply by the fraction reporting wages.
        wages_per_earner = agi * share / earners
        fed_payroll      = earners * payroll_tax(wages_per_earner, year)
        employer_payroll = earners * employer_payroll_tax(wages_per_earner, year)
        row = {"income_year": year, "group": label, "n_households": int(round(n)),
               # Remove taxable benefits from AGI and add the taxes we count in income.
               "earned_income":    (agi - transfers_in_agi + fed_corporate + sl_corporate
                                    + sl_business_property + employer_payroll),
               "fed_corporate":    fed_corporate,
               "sl_corporate":     sl_corporate,
               "sl_business_property": sl_business_property,
               "govt_transfers":   top1["govt_transfers"],
               "priv_transfers":   top1["priv_transfers"],
               "fed_pit":          tax,
               "fed_payroll":      fed_payroll,
               "fed_excise":       excise_share  * agi,
               "fed_customs":      customs_share * agi,
               # State UI, railroad and other retirement: we use the top
               # 1%'s amount per household for each return, without scaling by AGI.
               "fed_social_other": top1["fed_social_other"],
               "fed_estate":       fed_estate,
               "source": source}
        # State and local taxes: the top 1%'s rate (its tax / its AGI) x this group's AGI.
        # Example: $70,000 / $2,000,000 = 3.5%, x $200,000,000 = $7,000,000.
        for col in ["sl_sales", "sl_income", "sl_property", "sl_mv_other"]:
            row[col] = top1[col] / top1_income * agi
        # Sales tax also gets PSZ's ratio, the same as federal excise.
        # Example: $6,000,000 at the top 1%'s rate x 0.92 = $5,520,000.
        row["sl_sales"] = row["sl_sales"] * sales_ratio
        # Property tax on homes gets PSZ's residential property tax ratio.
        # Example: $2,000,000 at the top 1%'s rate x 0.19 = $380,000.
        row["sl_property"] = row["sl_property"] * psz_ratio("proprestax", label, year)
        rows.append(finish_row(row))
        # This group is the parent of the next one.
        parent_estate_total = fed_estate * n
        parent_estate_rate  = fed_estate / agi
        parent_label = label
        parent_psz = PSZ_GROUPS[label]


# ----------------------------------------------------------------------------
# Save
# ----------------------------------------------------------------------------

COLUMNS = ["income_year", "group", "n_households", "earned_income", "govt_transfers", "priv_transfers",
           "income_after_transfers_taxes", "iat_pct_earned", "net_tax_pct_earned",
           "fed_pit", "fed_payroll", "fed_other", "fed_excise", "fed_customs", "fed_social_other",
           "fed_estate", "fed_corporate", "fed_total", "sl_sales", "sl_income", "sl_property", "sl_mv_other",
           "sl_corporate", "sl_business_property", "sl_total",
           "total_taxes", "source"]
panel = pd.DataFrame(rows)[COLUMNS]
output_csv = os.path.join(OUTPUT_DIR, "top_percentile_taxes_transfers_panel.csv")
panel.to_csv(output_csv, index=False)
print(f"Wrote {output_csv}: {len(panel)} rows")


# ----------------------------------------------------------------------------
# Checks after writing the CSV (the script stops if one fails)
# ----------------------------------------------------------------------------

# 1. Allow a $2 rounding difference in total taxes per quintile household
#    relative to the income panel.
for year in YEARS:
    for q in QUINTILES:
        row = panel[(panel["income_year"] == year) & (panel["group"] == q)].iloc[0]
        if abs(row["total_taxes"] - income_panel.loc[(year, q), "taxes"]) > 2:
            raise SystemExit(f"ERROR: {year} {q} taxes differ from income_after_taxes_transfers_panel.csv. "
                             "Rerun the upstream scripts in order.")

# 2. Compare the four CBO groups' household-weighted means with the Top row
#    for the two transfer columns and three tax totals, not each individual tax.
#    CBO rounds its dollar figures and household counts (the top 1% count is
#    0.8-1.2 million, rounded to 0.1 million), so allow 3%.
#    Earned income isn't checked here: the four groups use CBO market income
#    and the Top row uses the CPS, so they don't match (see the docstring).
worst = 0.0
for year in YEARS:
    sub = panel[(panel["income_year"] == year) & (panel["group"].isin(SUBGROUPS.values()))]
    top = panel[(panel["income_year"] == year) & (panel["group"] == "Top")].iloc[0]
    for col in ["govt_transfers", "priv_transfers", "fed_total", "sl_total", "total_taxes"]:
        # Household-weighted average of the four groups vs. the Top quintile.
        average = (sub[col] * sub["n_households"]).sum() / sub["n_households"].sum()
        gap = average / top[col] - 1
        worst = max(worst, abs(gap))
        if abs(gap) > 0.03:
            raise SystemExit(f"ERROR: {year} {col}: the four top groups average {average:,.0f}, Top is {top[col]:,.0f}.")
print(f"Four top groups average to the Top quintile (largest gap {worst:.1%}).")

# We print the range of earned income gaps without applying the 3% test.
# Example: in 2022 the household-weighted mean was $424,201 per household.
# Relative to the Top row, $424,201 / $386,121 - 1 = +9.9%.  The gap peaked
# at +14.8% in 1992 and was +1.9% in 1996 and +1.8% in 1997.
earned_gaps = []
for year in YEARS:
    sub = panel[(panel["income_year"] == year) & (panel["group"].isin(SUBGROUPS.values()))]
    top = panel[(panel["income_year"] == year) & (panel["group"] == "Top")].iloc[0]
    average = (sub["earned_income"] * sub["n_households"]).sum() / sub["n_households"].sum()
    earned_gaps.append(average / top["earned_income"] - 1)
print(f"Earned income (not checked): the four top groups differ from the Top quintile row by "
      f"{min(earned_gaps):+.1%} to {max(earned_gaps):+.1%} (CBO market income vs. CPS).")

# 3. Average earned income must not fall as we move from the top 1% per
#    household to smaller groups per return.  Equal values pass.
ORDER = ["Top 1 percent", "Top 0.1 percent", "Top 0.01 percent", "Top 0.001 percent", "Top 400 returns"]
for year, grp in panel.groupby("income_year"):
    # Line up the groups top 1% -> top 400 (dropna skips groups with no data that year).
    earned = grp.set_index("group")["earned_income"].reindex(ORDER).dropna()
    if not earned.is_monotonic_increasing:
        raise SystemExit(f"ERROR: {year}: income does not rise from the top 1% to the top 400 returns.")
print("Income rises from the top 1% to the top 400 returns in every year.")

# 4. For each tax component and for all taxes combined, an IRS group's
#    aggregate must not exceed the next broader row's aggregate.
#    Total = tax per return (or household) x returns (or households).
#    Parents: top 0.1% -> top 1%, top 0.01% -> top 0.1%, top 0.001% -> top 0.01%,
#    top 400 -> top 0.001% (top 1% before 2001).
#    Example: the top 1% pays $10.4B in estate tax.  If the top 0.1% paid $10.5B,
#    the top 0.1% would pay 101% of the top 1%'s estate tax, which can't happen.
#    We apply this check even before 2014, when we build each percentile
#    group's wages up from the next smaller group (section E).
TAX_COLUMNS = ["fed_pit", "fed_payroll", "fed_excise", "fed_customs", "fed_social_other", "fed_estate",
               "fed_corporate", "sl_sales", "sl_income", "sl_property", "sl_mv_other", "sl_corporate",
               "sl_business_property", "total_taxes"]
worst = 0.0
for year, grp in panel.groupby("income_year"):
    grp = grp.set_index("group")
    present = [g for g in ORDER if g in grp.index]      # top 1% and top 400 in 1992-2000
    for parent, child in zip(present, present[1:]):
        for col in TAX_COLUMNS:
            child_total  = grp.loc[child, col]  * grp.loc[child, "n_households"]
            parent_total = grp.loc[parent, col] * grp.loc[parent, "n_households"]
            worst = max(worst, child_total / parent_total)
            if child_total > parent_total:
                raise SystemExit(f"ERROR: {year} {col}: the {child} pay {child_total / parent_total:.1%} "
                                 f"of the {parent}'s total.")
print(f"Every group pays less total tax than its parent group (largest share {worst:.1%}).")
