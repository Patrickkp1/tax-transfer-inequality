"""
transfer_distribution_panel.py
==================================

Average government transfers per household by quintile, 1979-2022.

Output columns (dollars per household, current dollars):

    oasi           old-age and survivors Social Security
    ssdi           Social Security Disability Insurance (see the note below)
    medicare       Medicare, net of the premiums enrollees pay
    medicaid_chip  Medicaid + CHIP, all of it (medicaid_fed + medicaid_state)
    medicaid_fed   the part of medicaid_chip the federal government pays
    medicaid_state the part of medicaid_chip state governments pay
    snap           food stamps
    student_loans  federal student loan subsidy
    other_fed      unemployment insurance, SSI, veterans (including VA
                   medical care), Indian Health Service, Job Corps,
                   housing aid, school meals, donated food, Lifeline,
                   internet discounts, flood insurance, FEMA home repair
                   grants, federal transit and rail subsidies, loans other
                   than student loans and other federal benefits
    state_local    state and local benefits other than Medicaid (TANF,
                   LIHEAP, WIC, foster care, general assistance, state
                   workers' compensation and temporary disability),
                   state and local transit losses, the net cost of state
                   and local government hospitals and state and local
                   funding of public colleges
    total_fed      oasi + ssdi + medicare + medicaid_fed + snap +
                   student_loans + other_fed
    total_govt     total_fed + medicaid_state + state_local

OASI and DI: CBO gives Social Security as one number per quintile.  We
split it into oasi and ssdi with SSA's national OASI share, so every
quintile gets the same mix (in 2022, 11.7% of each quintile's Social
Security is DI).  That mix is assumed, not measured.  Only the sum,
oasi + ssdi, follows CBO's quintile split.

Medicaid: federal and state governments pay for it together.  The federal
part is OMB's outlays for Grants to States for Medicaid (075-0512) and
CHIP (075-0515), fiscal years treated as calendar years, as with housing.
The rest of BEA line 32 is the state part.  As an example: if BEA says
Medicaid paid $800 billion and federal grants were $600 billion, 75% of
each quintile's Medicaid is federal and 25% is state.  The federal grants
also cover a small share of states' cost of running Medicaid, which BEA
line 32 leaves out, so the federal share is a little high.  The federal
share is 57% in 1979 and 74% in 2022.


What counts as a transfer payment?
----------------------------------
A transfer payment is money or a benefit government gives a household
without the household paying the full price for it.  Every transfer
counted here is income to the household that receives it.  There are
four kinds:

  (1) Cash payments: money paid straight to the household (e.g. Social
      Security, SSI, unemployment insurance).
  (2) In-kind transfers: government pays for a specific good or service
      for the household, often by paying a third party (e.g. SNAP,
      Medicaid and Medicare paying doctors, housing vouchers paid to
      landlords, school meals, donated food).
  (3) Government-run services provided below cost to households that
      qualify for them (e.g. care at VA and Indian Health Service
      facilities and state and local government hospitals, public
      college tuition, Job Corps).  The amount counted is the cost the
      household doesn't pay: running costs less what patients, students
      or insurers pay.
  (4) Government loan programs, when borrowers don't pay the full cost
      of the loan (e.g. student loans, USDA rural home loans, FHA and VA
      mortgage guarantees).  The amount counted is the government's
      expected lifetime cost of each year's loans.  A program whose fees
      cover more than its expected losses counts as a negative transfer.

What is not a transfer:
  - General government services provided to everyone, with no condition
    a household has to meet to get them: public K-12 schools, public
    health, police and courts, defense, roads and research.  There is no
    specific recipient to assign them to.
  - Payments to businesses (business subsidies), and tax breaks such as
    the mortgage interest deduction.
  - The government's cost of running a program (staff, offices,
    processing).  Only what reaches households is counted.  For the
    services in (3), the cost of running the hospital, college or center
    is the service itself, so it is counted.  The one exception is
    donated food: USDA's figures include its share of state
    administrative costs and can't be split out.


Where do the national totals come from?

To make sure no program was missed, we checked our list against the
Congressional Research Service's list of federal low-income programs
(CRS R46986, December 2021, Table 2), the latest edition.  It covers
every program aimed at low-income people with at least $100 million in
spending.  In the repo, docs/crs_program_checklist.md goes through each
program and says whether and where it is counted here.

https://www.congress.gov/crs_external_products/R/PDF/R46986/R46986.3.pdf

-----------------------------------
Every program BEA records as a government social benefit to persons comes
from BEA NIPA Table 3.12.  Other sources are used only for:
  (a) transfers BEA does not record as social benefits (listed below)
  (b) the split of Social Security into OASI and DI in the output (SSA
      trust funds)
  (c) Medicare premiums paid by enrollees, which are subtracted from
      Medicare (Medicare Trustees)

(a) Transfers BEA does not record as social benefits
------------------------------------------------
BEA counts these as government purchases, enterprise losses, capital
transfers or financial transactions rather than social benefits to persons,
so no Table 3.12 line includes them.  Unless noted, each is split across
quintiles the way means-tested transfers are.

Housing
  - Rental assistance, public housing and elderly/disabled housing (OMB
    outlays).

  - Housing grants that reach specific low-income households (OMB
    outlays, each its own account): HOME Investment Partnerships
    (025-0205, 1992 on), Housing Opportunities for Persons with AIDS
    (025-0308, 1992 on), Native American housing block grants (025-0313,
    1998 on, since earlier Indian housing was paid from the public
    housing accounts), Neighborhood Stabilization Program (025-0344, 2009
    on) and grants in lieu of low-income housing tax credits (015-0139,
    2009-2011).

  - 2021 rent and mortgage arrears relief (BEA Table 5.11).

Food
  - School meals, child care meals and summer meals (USDA).  USDA prints
    some years with footnote marks (e.g. "1997 4]"), which we read as
    the year, not as zero.

  - Donated food: USDA food distribution programs (TEFAP food bank food,
    Commodity Supplemental Food Program boxes for low-income seniors,
    food on Indian reservations, elderly meal commodities, charitable
    institutions), USDA FNS "Cost of Food Distribution Programs",
    fdfoodcosts-sum.xlsx, columns 1-5.  We don't use the total column,
    because it also includes food sent to prisons and VA hospitals.
    Inmates aren't in the CPS household population, and feeding them is
    part of running a prison, not a transfer to a household.  Food for VA
    inpatients is part of their hospital care, not a separate benefit to
    a family, and VA medical care is already counted on its own here.

    Unlike the other transfers, these figures include the federal share
    of state administrative costs, which can't be separated out.

    File: https://www.fns.usda.gov/pd/food-distribution-program-tables

  - Farmers to Families Food Box, 2020-21 (USDA AMS), from GAO-21-353,
    Figure 1: rounds 1-4 (May-Dec 2020) $4.09 billion, round 5 (Jan-May
    2021) $1.38 billion.  This isn't in the USDA FNS table above because
    a different USDA agency, the Agricultural Marketing Service, ran it
    without FNS, so adding it doesn't double count.  We include it
    because, like TEFAP, the boxes went to food banks and nonprofits that
    handed them out to people in need.  Rounds 3-4 run into fiscal year
    2021 but are booked in 2020.  That only shifts money between the two
    years.

    File: https://www.gao.gov/assets/gao-21-353.pdf

  - Pandemic EBT is already inside BEA's SNAP line.

Health care at government facilities
  - VA medical care at VA hospitals and clinics: OMB subfunction 703
    outlays, less construction and research.  Outlays are net of copays
    and insurance payments VA collects.  From 2015 on, BEA already counts
    VA payments to private doctors and hospitals (Table 3.12 line 20), so
    we subtract line 20 to avoid counting that money twice.  Before 2015
    line 20 is empty.  We don't know which households use VA care, so, as
    with the other work-based benefits (veterans' cash benefits, railroad
    retirement, military medical), we split it across quintiles using
    CBO's quintile shares of social insurance benefits.

    File: data/raw/omb/outlays_fy2027.xlsx.

  - Indian Health Service (OMB 009-0390), care at IHS and tribal clinics.
    The facilities construction account (0391) is left out.

  - State and local government hospitals (county, city, state and
    university hospitals), from the Census Bureau's Annual Survey of
    State and Local Government Finances.  We count the part of their
    costs that taxpayers cover:

    What state and local governments spend on hospitals (E059)
      - what they pay private hospitals (E064), since BEA already counts it
      - what the hospitals collect from patients and insurers, including
        Medicare and Medicaid (R45)
      = the taxpayer-covered loss, which is the transfer

    Example, 2019: $203.2 billion - $1.9 billion - $180.6 billion = $20.7 billion.

    Notes:
      - Medicare and Medicaid already have their own columns.  Their
        payments to these hospitals are part of what we subtract (R45),
        so they aren't counted twice.

      - We use E059, Census's yearly running costs for hospitals, and
        leave out building and equipment spending (E060), because a
        building or machine lasts for years and counting its whole cost
        in the year it's bought would overstate that year's benefit to
        patients.

      - Census stopped reporting payments to private hospitals (E064)
        after 2004.  For 2005-2022 we use their 2004 share of hospital
        spending (0.94%).

      - University hospitals also spend on teaching and research.  Census
        doesn't separate it out, so our number is an upper bound.

    Source: Census Annual Survey of State and Local Government Finances,
    U.S. totals, downloaded from the Tax Policy Center (results.csv, the
    same file the tax script uses).

    File: https://state-local-finance-data.taxpolicycenter.org/

Education and training
  - Public colleges: state and local money that lets public colleges
    charge students less than what their schooling costs.  Students
    qualify by enrolling, so this is a transfer to them, like any other
    subsidized service.

      public college subsidy = state and local money for public
                               colleges' teaching (SHEEO "Education
                               Appropriations")
                               - state student grants (SHEEO "State
                               Public Financial Aid"), since BEA already
                               counts these (line 40)

    Example, 2019: $89.5 billion - $8.5 billion = $81.0 billion.

    Education appropriations leave out research, agricultural extension,
    hospitals and medical schools, so they don't overlap with the
    hospitals above. State student aid is taken out because it is
    already in BEA's state education benefits (line 40).

    Federal Pell grants (in BEA line 26, the "other_fed" column of
    output/transfer_distribution_panel.csv) and federal student loans
    (the "student_loans" column) are counted separately.

    SHEEO reports state aid separately only from FY2001.  For FY1980-2000
    it is set to its FY2001 share of education appropriations (5.0%).
    SHEEO starts in FY1980, so 1979 is the FY1980 value times the
    1979/1980 ratio of Census public college net operating cost (E033
    less R43, from the Census Annual Survey of State and Local Government
    Finances, results.csv).

    The October survey asks for family income (total cash income before
    taxes, including cash benefits like Social Security) only in
    brackets, e.g. $25,000-$29,999.  We can't rank people within a
    bracket, but the brackets themselves are in order.  So we stack the
    brackets from lowest to highest income and count people (with the
    CPS person weight, WTFINL) until we reach each 20% cutoff.  This
    matches CBO's quintiles, which each hold 20% of people.  When a
    quintile cutoff falls inside a bracket, we assume that bracket's
    students are spread evenly across its people and split them by how
    many people fall on each side.  Example: the $25,000-$29,999 bracket
    holds the people from 15% to 25% of the way up.  The bottom quintile
    ends at 20%, so half of the bracket's people (15-20%) fall in the
    bottom quintile and half (20-25%) in the second.  If 1,000 public
    college students come from that bracket, 500 go to each quintile.
    Students living in dorms are counted with their parents' household,
    because the CPS lists them at their parents' address.


    The October survey comes from IPUMS CPS, October 1994-2022.  IPUMS
    data can't be shared, so it isn't stored in this repo; the README
    explains how to make the same extract.  We use:
      FAMINC    family income bracket (996-999 = refused, don't know or
                blank, which we drop)
      EDPUPR    public or private school (10 = public)
      EDGRADE   grade attending (301-304 = college years 1-4,
                401-402 = graduate school years 1-2)
      WTFINL    person weight (counts people)
      EDSUPPWT  school supplement weight (counts students)
    The October survey on IPUMS starts in 1994 here, so 1979-1993 use the
    1994 split.

    Sources: SHEEO, State Higher Education Finance FY2022
             https://shef.sheeo.org/
             IPUMS CPS, October school enrollment supplement
             https://cps.ipums.org/cps/

    Files: data/raw/sheeo/SHEEO_SHEF_FY22_Report_Data.xlsx,
    data/raw/cps_oct/cps_oct_ipums.csv.gz (your own IPUMS extract).

  - Job Corps (Department of Labor residential job training for
    low-income youth ages 16-24), yearly appropriations, FY1985-2022,
    data/raw/dol/job_corps_appropriations.csv (each year lists its source):

      FY1985-2006  DOL ETA budget authority history (tepbah.pdf)
                   https://www.dol.gov/sites/dolgov/files/ETA/budget/pdfs/tepbah.pdf
      FY2007-2012  CRS R43611, Table 1 (FY2009 includes $250 million of
                   Recovery Act money)
                   https://www.congress.gov/crs_external_products/R/PDF/R43611/R43611.11.pdf
      FY2013-2019  DOL FY2020 budget justification
                   https://www.dol.gov/sites/dolgov/files/general/budget/2020/CBJ-2020-V1-04.pdf
      FY2020-2022  DOL FY2024 budget justification
                   https://www.dol.gov/sites/dolgov/files/general/budget/2024/CBJ-2024-V1-04.pdf

    Centers are run under federal contracts, so BEA records the cost under
    federal purchases (BEA's employment and training line, 41, covers
    state grant programs only).  Before FY1985 Job Corps is inside a
    larger DOL account, so 1979-1984 are zero.

Transportation
  - Public transit and passenger rail.  We count the yearly loss
    governments take running buses, subways and trains: what it costs to
    run them minus what riders pay in fares.  There are three pieces:

      (a) State and local transit losses: BEA NIPA Table 3.8 line 14
          (L31224).  BEA reports this as a negative number, so we flip
          the sign.  BEA counts federal aid as transit revenue, so this
          is the loss left after federal aid, and it doesn't double
          count (b).
      (b) Federal operating aid to transit and rail (mainly Amtrak and
          transit operating grants): BEA Table 3.17 line 92 (G17096),
          federal transportation subsidies, minus the parts that aren't
          transit: air carriers (Table 3.13 line 6, L31207) and shipping
          (line 5, L31206).
          2020-21 exception: pandemic airline aid makes BEA's air carrier
          line bigger than its transportation line, so subtracting gives
          a nonsense result.  For those years we instead use the 2019
          value of (b) plus the pandemic transit relief money (OMB
          account 021-2812, Transit Infrastructure Grants, which carried
          the CARES, CRRSAA and ARP transit aid).  As a check, the BEA and
          OMB numbers agree in 2022 ($24.6 vs $24.5 billion).
      (c) Other state and local transportation subsidies: BEA Table 3.17
          line 102 (G17102).

    We leave out money for building things (new rail lines, buses,
    stations), because the government keeps those assets and they last
    for years.

    All three are split by how much each quintile spends on bus and
    subway fares in the BLS Consumer Expenditure Survey (series
    CXU530311LB0102M-06M, 2010 on).  Earlier years use the 2010 split.
    CE quintiles have equal numbers of households, so a quintile's share
    is its average fare spending divided by the sum of the five averages.

    (a) and (c) go in the state_local column, and (b) goes in other_fed.

    Sources: https://apps.bea.gov/national/Release/TXT/NipaDataA.txt
             https://download.bls.gov/pub/time.series/cx/

    Files: data/raw/bea/NipaDataA_transit.csv,
           data/raw/bls_ce/cx_530311_intracity_transit_quintiles.csv

Phone and internet
  - Lifeline (USAC): phone and internet discounts for low-income
    households, 1998-2022.  We use only the "Lifeline ($M)" column of
    USAC's Universal Service Fund table.  The other programs in that
    table (High Cost, E-Rate, Rural Health Care) pay phone companies,
    schools, libraries and rural clinics, not households, so they're
    left out.  BEA counts this fund as part of the business sector, so
    Lifeline isn't in BEA's transfer totals and there's no double
    counting.  There are no yearly totals before 1998, and the program
    was small, so earlier years are zero.  1998-2012 also include Link
    Up (help with phone hookup fees) and Toll Limitation.

    Source: USAC Annual Reports 1999-2023

    https://www.usac.org/about/reports-orders/annual-report/

    File: data/raw/usac/USAC_USF_Disbursements_1998_2022.xlsx

  - Emergency Broadband Benefit (2021) and Affordable Connectivity
    Program (2022), OMB account 356-1911 (Affordable
    Connectivity Fund).

Disaster and flood
  - FEMA home repair and replacement grants, 2002-2022: grants FEMA
    gives homeowners to repair or rebuild homes after a disaster.  Each
    grant is dated by the year its disaster was declared.  FEMA has no
    data before 2002, so those years are zero.  Split by each
    quintile's share of homeowners in the SCF.

    BEA doesn't put these grants in its social benefits table (Table
    3.12), so they aren't a double count.  It records them as a subsidy
    to homeowners inside rental income, which we don't use.

    FEMA rental help and other-needs grants are left out.  BEA's
    "other" federal benefits (Table 3.12, line 26), which we count,
    include FEMA disaster relief.  But BEA describes that mainly as
    hotel and other short-term stays, so we can't tell how much of
    these grants is already in line 26.

    Sources: OpenFEMA Housing Assistance Program Data - Owners
             https://www.fema.gov/openfema-data-page/housing-assistance-program-data-owners-v2

             OpenFEMA Disaster Declarations Summaries (declaration dates)
             https://www.fema.gov/openfema-data-page/disaster-declarations-summaries-v2

             BEA NIPA Handbook, Chapter 12 (FEMA aid in rental income)
             https://www.bea.gov/resources/methodologies/nipa-handbook/pdf/chapter-12.pdf

             BEA State Personal Income Methods, section 6.65 (disaster relief)
             https://www.bea.gov/sites/default/files/2026-10/BEA-State-Personal-Income-and-Employment-Concepts-and-Methods.pdf

    Files: data/raw/fema/HousingAssistanceOwners.csv
           data/raw/fema/DisasterDeclarationsSummaries.csv

  - Flood insurance: the yearly loss the government takes on the
    National Flood Insurance Program (NFIP), i.e. what it pays out in
    claims and operating costs minus the premiums it collects.  From OMB
    outlays, we add:

          National Flood Insurance Fund (024-4236)
      + the Reserve Fund (024-5701)
      + surcharges and investment earnings paid into the Reserve Fund
        (024-570110, 024-570120, both negative)
      + interest the NFIP pays the Treasury (015-143300, negative because
        it's one part of government paying another)

    In years when premiums cover more than costs, the result is negative
    and lowers the total.

    Whether the program lost or made money, we count only the part for
    homes.  The result is multiplied by the share of claim dollars paid
    on homes that year, from FEMA's claim records.  Occupancy types 1, 2,
    3 and 11-16 are homes, and 4, 6 and 17-19 are businesses and other
    buildings.  In a year when premiums cover more than costs,
    homeowners' share is a negative transfer.

    Split by each quintile's share of homeowners in the SCF.

    Sources: OMB outlays by account (FY2027 Budget)
             OpenFEMA FIMA NFIP Redacted Claims
             https://www.fema.gov/openfema-data-page/fima-nfip-redacted-claims-v2

    Files: data/raw/omb/outlays_fy2027.xlsx

           data/raw/fema/NfipClaims_v3_selected_columns.csv.gz

    Homeowner shares for the repair grants and flood insurance come from
    the Federal Reserve's Survey of Consumer Finances (SCF).

    Source: https://www.federalreserve.gov/econres/scfindex.htm

    Files:  data/raw/scf/scfp{year}excel.zip


Federal loans
-------------
  BEA treats loans as financial transactions and records no subsidy
  cost.  We count each year's new federal loans at fair value: what the
  loans would cost a private lender who has to be paid for the risk that
  borrowers don't repay.  That matches our definition of a transfer,
  since it measures how much less than the market price borrowers pay.

      Loan Subsidy = (official loss rate + CBO add-on) x dollars lent

    - Official loss rate: OMB's "current reestimated subsidy rate" in
      the Federal Credit Supplement (Budget of the U.S. Government
      FY2027, FY1992-2022), its latest estimate of the lifetime cost of
      each year's loans.  It values future repayments at the rate the
      Treasury borrows at, so it leaves out the cost of the risk.
      Loans whose fees cover more than expected losses have a negative
      rate.

    - CBO add-on: the extra cost once that risk is priced the way a
      private lender would price it.  For each agency it is CBO's fair-value subsidy rate
      minus the official subsidy rate for 2019 loans, from CBO,
      "Fair-Value Estimates of the Cost of Federal Credit Programs in
      2019" (October 2018), Table 1, "By Department or Agency" rows:

        Agency                         Fair value - Official = Add-on
        Education (student loans)         16.2%   -  -4.1%   = 20.3 points
        HUD (FHA mortgages)                2.7%   -  -3.7%   =  6.4 points
        Veterans Affairs                   2.8%   -   0.7%   =  2.1 points
        Agriculture (USDA)                 5.2%   -  -1.3%   =  6.5 points
        Small Business Administration      9.7%   -   0.0%   =  9.7 points

      CBO prints SBA's official rate as "*" (between -0.05% and 0.05%),
      so we treat it as zero.

  Example: a 2% official loss rate plus HUD's 6.4-point add-on, on
  $100 billion of FHA loans, gives 8.4% x $100 billion = $8.4 billion of
  loan subsidy.

  Limitation: CBO estimated the add-on for 2019 loans only, so the same
  add-on is used for every year from 1992 to 2022.  Before 1992 there
  are no estimates (see each program below).

  Sources: Federal Credit Supplement (official loss rates)
           https://www.govinfo.gov/content/pkg/BUDGET-2027-FCS/xls/BUDGET-2027-FCS.xlsx

           CBO 2019 fair-value report (add-ons), Table 1
           https://www.cbo.gov/publication/54095

  - Student loans.  We count what each year's new federal student
    loans cost the government over their lifetime, at fair value:

      subsidy = (official loss rate + Education's 20.3-point add-on)
                x dollars lent

    The official loss rate covers students who don't repay, interest
    below the government's borrowing cost, and forgiveness.  It already
    includes later rule changes that affect old loans (the 2020-23
    payment pause, income-driven repayment, Public Service Loan
    Forgiveness).  The 2022 mass forgiveness plan was struck down by the
    Supreme Court, so it isn't included.

    Two programs are added together:

      - Direct Loans: the government lends to students itself (1994 on,
        Federal Credit Supplement Table 7).

      - FFEL: banks lent to students and the government guaranteed the
        loans (through 2010, Table 8).

    Before 1992 there are no loss-rate estimates, so we use the yearly
    cash the government spent on the guaranteed loan program (OMB
    account 018-0230), with no add-on.

    Left out: the government's 2008-10 purchases of FFEL loans from
    banks (a rescue deal for lenders, not a new benefit to students),
    TEACH grants, and Perkins and HEAL loans (small).

    Student loan transfers are split by each quintile's share of student
    debt in the Federal Reserve's Survey of Consumer Finances (SCF,
    variable "EDN_INST").  The SCF runs every three years (1989-2022), so
    years in between are interpolated in a straight line.  For example,
    2020 = 2/3 x the 2019 share + 1/3 x the 2022 share.  There's no SCF
    before 1989, so 1979-88 use the 1989 shares.  SCF groups families
    into fifths by total income, which is close to, but not the same as,
    CBO's market-income quintiles.

    Sources: Federal Credit Supplement, Budget of the U.S. Government
             FY2027
             https://www.govinfo.gov/content/pkg/BUDGET-2027-FCS/xls/BUDGET-2027-FCS.xlsx

             Survey of Consumer Finances
             https://www.federalreserve.gov/econres/scfindex.htm

    Files: data/raw/omb/BUDGET-2027-FCS.xlsx
           data/raw/omb/outlays_fy2027.xlsx (OMB 018-0230, before 1992)
           data/raw/scf/scfp{year}excel.zip

  - USDA Section 502 home loans and Section 504 repair loans: loans
    the government makes directly to low-income rural families to buy
    or repair a home.

      subsidy = (official loss rate + Agriculture's 6.5-point add-on)
                x dollars lent

    Official loss rates from Federal Credit Supplement Table 7.  No
    estimates before 1992, so those years are zero.

    Split: only low-income families qualify, so we split these like
    other low-income programs, using CBO's quintile shares of total
    means-tested transfers (CBO Table 6, column "means_tested_transfers",
    which adds up Medicaid and CHIP, SNAP, SSI and other means-tested transfers).

    File: data/raw/omb/BUDGET-2027-FCS.xlsx

  - SBA disaster loans, home part only.  The Small Business
    Administration makes low-interest loans after disasters to both
    homeowners and businesses.

      subsidy = (official loss rate + SBA's 9.7-point add-on)
                x dollars lent to homeowners

    Official loss rates from Federal Credit Supplement Table 7.  The
    Supplement gives one number for home and business loans together,
    so we count only the share that went to homes.  That share comes
    from SBA's Disaster Loan Data, which lists each approved loan as
    home or business.  Example: if 60% of a year's approved loan
    dollars went to homes, we count 60% of that year's dollars lent.
    SBA's data covers FY2000 and FY2004-2022.  For 2001-03 we fill in
    the share on a straight line between 2000 and 2004, and 1992-99 use
    the 2000 share.  No estimates exist before 1992, so those years are zero.

    SBA loans subsidies are split by each quintile's share of homeowners in the SCF.

    Sources: Federal Credit Supplement, Table 7
             SBA Disaster Loan Data
             https://www.sba.gov/funding-programs/disaster-assistance

    Files: data/raw/omb/BUDGET-2027-FCS.xlsx
           data/raw/sba/sba_disaster_loan_data_fy*.xlsx

  - FHA, VA and USDA mortgage guarantees.  A bank makes the mortgage,
    and the government promises to repay the bank if the borrower
    defaults.  Borrowers pay fees for this promise (e.g. FHA mortgage
    insurance premiums).

      subsidy = (official loss rate + agency add-on) x dollars guaranteed

      agency add-on = HUD 6.4 points for FHA single-family mortgages and
                      reverse mortgages (MMI Fund and HECM)
                      VA 2.1 points for VA home loan guarantees
                      Agriculture 6.5 points for USDA Section 502
                      guaranteed rural home loans

    Official loss rates from Federal Credit Supplement Table 8.  On the
    official numbers alone, most recent years' loans make the
    government money, because the fees cover more than expected
    defaults.  Once the risk is priced the way a private insurer would
    price it, every year is a cost to the government (at least $2.4 billion a
    year, 1992-2022).  No estimates before 1992, so those years are zero.

    Split: by each quintile's share of families with a mortgage in the
    SCF.

    File: data/raw/omb/BUDGET-2027-FCS.xlsx (Table 8)


Not counted
-----------
These programs are left out because they can't be separated from
spending we already count, there's no yearly data, or they don't fit our
definition of a transfer payment.

- Public K-12 schools and other services open to everyone.  They're
  provided to the whole public with no condition to qualify, so they
  aren't targeted transfers to households.

- Head Start, TANF-funded services and Older Americans Act meals and
  services.  Part of this money is already inside BEA's payments to
  nonprofits (lines 26 and 39), and we can't separate it out.

- Child care subsidies (CCDF).  States pay providers directly.  Census
  records these as welfare vendor payments, which feed BEA's general
  assistance (line 37), so they're already counted there.

- Weatherization Assistance Program.  Census also records this as
  welfare vendor payments, so it's in line 37 too.

- Smaller health grants (maternal and child health, cancer screening).
  Some of this money goes to private hospitals and is already in BEA
  line 34.  Cancer screening also has no yearly series.

- FEMA trailers and other direct housing.  There are no yearly totals.

- Care for military families and retirees at military hospitals and
  clinics.  Not counted in any year.  Since 1993 the Defense Health
  Program pays for this care, but it doesn't report the cost
  separately from care for active-duty troops.  Before 1993 there was
  no single military medical budget; the money sat inside the Army,
  Navy and Air Force budgets.  TRICARE payments to private doctors are
  counted (BEA line 16).

Refundable tax credits

Refundable tax credits (BEA line 25: EITC, child credit, ACA premium
credits, the 2008 stimulus, 2020-21 recovery rebates) aren't counted
here.  CBO's individual income tax already subtracts them, so
tax_distribution_panel counts them once, as lower federal taxes.


How totals are split across quintiles
-------------------------------------
Unless a program above says otherwise, we split it the same way CBO's
means-tested transfers (Medicaid, SNAP, SSI, etc.) are split.  Social
insurance programs (Social Security, Medicare, unemployment, federal and
state workers' compensation, state temporary disability insurance) use
CBO's social insurance split instead.  CBO counts workers' compensation as
social insurance, so state workers' compensation and temporary disability
(BEA line 28, $18.8 billion in 2022) are split that way too, even though
they're paid by state funds.

CBO reports only the average benefit per household in each quintile.
Quintiles have different numbers of households, so we weight each
average by its households to get the quintile's total dollars:

  quintile dollars = CBO average per household x households in quintile

Each quintile's share is its dollars divided by the sum of all five.

Then, for each program and year:
  dollars per household = national total x quintile share
                          / households in quintile

Example:
                CBO avg   Households   Dollars   Share
  Bottom         $8,000   30 million   $240B     48%
  Second         $4,000   27 million   $108B     22%
  Middle         $2,500   25 million    $63B     13%
  Fourth         $2,000   23 million    $46B      9%
  Top            $2,000   20 million    $40B      8%
  Total                                $497B    100%

  For a $100 billion program, the bottom quintile gets $100B x 48% = $48B,
  or $48B / 30 million = $1,600 per household.

Data: CBO Table 6 (means-tested averages), Table 5 (social insurance
averages), Table 1 (households).  CBO ranks households by market
income, and each quintile has the same number of people, so the bottom
quintile has more households than the top.

Data rules
----------
- Fiscal years: USDA, OMB, SHEEO and Census government finance numbers
  are for fiscal years (October-September for the federal government,
  July-June for most states).  Each fiscal year is treated as the
  calendar year it ends in.

- Missing data: if a source is missing a number the script needs, the
  script stops with an error.  It never fills the gap with zero, a
  nearby year, or equal shares, unless a section above says otherwise
  (e.g. public college for 1979-1993 uses the 1994 CPS, federal loans
  for 1979-1988 use the 1989 SCF, and transit before 2010 uses the 2010
  CE split).

- Zeros: a program is set to zero only in years before it existed, or
  in years noted above as having no published data (e.g. FEMA repair
  grants before 2002).

Output
------
output/transfer_distribution_panel.csv

output/student_loan_subsidy.csv   student loan subsidy by year (official
                                  and fair value)

output/credit_subsidy.csv         every other loan program by year (official
                                  and fair value)

output/v21_additions.csv          the programs BEA does not record as
                                  social benefits, by year
"""

import os
import re
import glob
import numpy as np
import pandas as pd


# ----------------------------------------------------------------------------
# File paths
# ----------------------------------------------------------------------------
# The script lives in <repo>/src/.  Inputs can be anywhere under
# <repo>/data/raw/, and the output goes to <repo>/output/.  Set DATA_ROOT or
# OUTPUT_DIR to override either one.

HERE = os.path.dirname(os.path.abspath(__file__))  # Folder this script is saved in


# Walk up from the script's folder until we reach the project folder,
# the one that contains data/raw.

def find_repo_root(start):
    cur = os.path.abspath(start)  # The folder we're checking now

    for _ in range(8):  # Check at most 8 folders, starting with this one
        if os.path.isdir(os.path.join(cur, "data", "raw")):
            return cur  # Found data/raw, so this is the project folder

        parent = os.path.dirname(cur)  # One folder up

        if parent == cur:
            break  # Already at the top, so there's nowhere higher to look

        cur = parent  # Move up one folder and check again

    return os.path.abspath(start)  # No data/raw found, so fall back to the starting folder


# Project folder: the nearest folder at or above HERE that contains data/raw.
REPO_ROOT  = find_repo_root(HERE)

# Inputs are read from data/raw, unless DATA_ROOT is set when the script
# is run (e.g. DATA_ROOT=/some/folder python3 this_script.py).
DATA_ROOT  = os.environ.get("DATA_ROOT")  or os.path.join(REPO_ROOT, "data", "raw")

# CSV outputs go to output/ (OUTPUT_DIR overrides it the same way).
OUTPUT_DIR = os.environ.get("OUTPUT_DIR") or os.path.join(REPO_ROOT, "output")

os.makedirs(OUTPUT_DIR, exist_ok=True)  # Create the output folder if it doesn't exist yet.


def find_file(pattern):
    """Latest file under DATA_ROOT matching `pattern`.  Stops if none."""
    # Search DATA_ROOT and every subfolder for files matching the pattern.
    # Sorting keeps the order the same on every run.
    matches = sorted(glob.glob(os.path.join(DATA_ROOT, "**", pattern), recursive=True))

    # No match: stop and say what we looked for and where.
    if not matches:
        raise FileNotFoundError(f"No file matching '{pattern}' under {DATA_ROOT}")

    # If more than one file matches, use the last one in A-to-Z order.
    # With years in the names, that's the newest (2023 comes after 2022).
    return matches[-1]


def need(table, year, what):
    """table[year], or stop with a clear message.  No silent zeros."""
    # Look up a year in a {year: value} table.  If the year is missing or
    # blank, stop and name the source that's missing it rather than use 0.
    # "what" is the source's name for the error message.
    if year not in table or pd.isna(table[year]):
        raise SystemExit(f"ERROR: {what} has no value for {year}.")
    return float(table[year])


YEARS     = range(1979, 2023)  # Income years 1979-2022 (range stops before 2023)
QUINTILES = ["bottom", "second", "middle", "fourth", "top"]

# CBO's names for the five quintiles, in the same order as QUINTILES above.

CBO_GROUPS = ["lowest_quintile", "second_quintile", "middle_quintile",
              "fourth_quintile", "highest_quintile"]


# ----------------------------------------------------------------------------
# BEA NIPA Table 3.12, Government Social Benefits ($ millions)
# ----------------------------------------------------------------------------
# Lines used:
#    5  Social Security (US residents)      6  Medicare (gross)
#    7  Unemployment insurance             12  Railroad retirement
#   13  Pension Benefit Guaranty Corp.     14  Veterans life insurance
#   15  Federal workers' compensation      16  Military medical insurance
#   17  Veterans benefits                  21  SNAP
#   22  Black lung                         23  SSI
#   26  Other federal benefits (student aid, payments to nonprofits that
#       serve households, disaster relief, COBRA and ACA cost sharing)
#   27  State and local social benefits, total
#   28  State and local social insurance (workers' comp + temporary disability)
#   32  State and local medical care (Medicaid + CHIP + state medical aid)

# Line 25 (refundable tax credits, which also holds the 2020-21 recovery
# rebates) isn't used.  See the note at the top.
#
# Lines 35, 38 and 39 (family assistance, energy assistance, other public
# assistance) are inside line 27, so they aren't added again.
#
# In the BEA file, row 5 holds the years and column 0 holds the line numbers.

bea_raw   = pd.read_excel(find_file("Table-1.xlsx"), header=None)  # header=None: read every row as data and find the labels ourselves
bea_years = pd.to_numeric(bea_raw.iloc[5, :], errors="coerce")       # Row 5 = the years across the top (text cells become NaN)
bea_lines = pd.to_numeric(bea_raw.iloc[:, 0], errors="coerce")       # Column 0 = the BEA line numbers down the side

# Lookup tables, so a cell can be found by (line, year):
#   bea_col[2022] = the column number holding 2022
#   bea_row[21]   = the row number holding line 21 (SNAP)
# Rows before 7 are the file's title rows, so they're skipped.
bea_col   = {int(y): c for c, y in bea_years.items() if pd.notna(y)}
bea_row   = {int(n): r for r, n in bea_lines.items() if pd.notna(n) and r >= 7}


def bea(line, year):
    """BEA Table 3.12 value in $ millions.  Stops if it is missing."""
    # Example: bea(21, 2022) = SNAP benefits in 2022, in $ millions.
    value = pd.to_numeric(bea_raw.iloc[bea_row[line], bea_col[year]], errors="coerce")
    if pd.isna(value):
        raise SystemExit(f"ERROR: BEA Table 3.12 line {line} is blank for {year}.")
    return float(value)


# ----------------------------------------------------------------------------
# Social Security: OASI and DI benefit payments (SSA trust funds, $ millions)
# ----------------------------------------------------------------------------
# Each file becomes a {year: benefits paid} lookup.  They're used only to
# split BEA line 5 (OASDI) between old-age and survivors (OASI) and
# disability (DI).  The dollar total itself comes from BEA.
oasi_paid = pd.read_csv(find_file("OASI_Trust_Fund_Cost_*.csv")).set_index("Year")["Benefit_Payments"]
di_paid   = pd.read_csv(find_file("DI_Trust_Fund_Cost_*.csv")).set_index("Year")["Benefit_Payments"]


# ----------------------------------------------------------------------------
# Medicare premiums paid by enrollees ($ millions, calendar years)
# ----------------------------------------------------------------------------
# BEA line 6 is gross Medicare spending.  Enrollees pay part of it themselves
# through Part A (voluntary enrollees), Part B and Part D premiums, so those
# are subtracted.  Deductibles and coinsurance aren't, because line 6 counts
# only what the program pays.
#
# Source: 2025 Medicare Trustees Report, Expanded and Supplementary Tables,
# "Operations of the HI Trust Fund" (column 5), "Operations of the Part B
# Account" and "Operations of the Part D Account" (column 1).
# https://www.cms.gov/files/zip/2025-expanded-and-supplementary-tables-and-figures.zip

def read_premiums(pattern, column):
    """{year: premiums in $ millions}.  Each year's first row is the
    historical one; later rows for the same year are projections."""
    raw = pd.read_excel(find_file(pattern), sheet_name=0, header=None)
    out = {}

    # Walk down the table.  Column 0 is the year; "column" holds the premiums.
    for year, value in zip(pd.to_numeric(raw.iloc[:, 0], errors="coerce"),
                           pd.to_numeric(raw.iloc[:, column], errors="coerce")):
        # Keep real years only (Medicare started in 1966) and only the first
        # row for each year.  Later rows are the Trustees' projections.
        if pd.notna(year) and 1966 <= year <= 2024 and int(year) not in out:
            out[int(year)] = value
    return out


premiums_a = read_premiums("Operations of the Hospital Insurance (HI) Trust Fund*.xlsx", 5)  # Part A premiums
premiums_b = read_premiums("Operations of the Part B Account*.xlsx", 1)                      # Part B premiums
premiums_d = read_premiums("Operations of the Part D Account*.xlsx", 1)   # Part D (drug) premiums, starts 2006


# ----------------------------------------------------------------------------
# Housing assistance (OMB Public Budget Database, outlays, $ thousands)
# ----------------------------------------------------------------------------
# BEA records these as housing subsidies (Table 3.13), not social benefits,
# so they aren't in Table 3.12.  All are in budget subfunction 604.
#
# Left out:
#   - Treasury Emergency Rental Assistance.  BEA already counts it: current
#     rent is in Table 3.12, and back rent is the 2021 arrears item below.
#   - CDBG.  Community development projects (roads, buildings) aren't paid
#     to specific households.
#   - Homeless grants (HUD, $4.2 billion in 2022).  Most recipients live in
#     shelters or on the street, and the Census household surveys behind
#     CBO's quintiles don't cover them.  Putting the money in the bottom
#     quintile would add about $135 per household (2022) to families who
#     didn't get it.
#   - Administrative accounts, which are agency overhead, not a benefit.
#
# HOME Investment Partnerships is counted, in the housing grants list
# further down.

HUD  = "Department of Housing and Urban Development"
USDA = "Department of Agriculture"

# OMB's budget file lists spending by account.  Different agencies can use
# the same account number (HUD and USDA could both have an account 137),
# so each account is picked by its agency and its number together.
#
# HUD has renamed and merged these accounts over the years, so several
# accounts cover the same program in different years.  Section 8 vouchers,
# for example, were in 164 until 1999, then 319, then 302 from 2005.

HOUSING_ACCOUNTS = {
    # Section 8 rental assistance (vouchers and subsidized apartments)
    (HUD, 164),    # Annual contributions for assisted housing (to 1999)
    (HUD, 319),    # Housing Certificate Fund (1997-2005)
    (HUD, 302),    # Tenant-based rental assistance, i.e. vouchers (2005 on)
    (HUD, 303),    # Project-based rental assistance (2005 on)
    (HUD, 195),    # Section 8 moderate rehabilitation

    # Public housing
    (HUD, 163),    # Public Housing Operating Fund
    (HUD, 304),    # Public Housing Capital Fund (1998 on)
    (HUD, 481),    # Public Housing Fund (2021 on; merges 163 and 304)
    (HUD, 218),    # HOPE VI (rebuilding public housing)

    # Housing for the elderly and disabled, and older programs
    (HUD, 320),    # Housing for the Elderly (Section 202)
    (HUD, 237),    # Housing for Persons with Disabilities (Section 811)
    (HUD, 206),    # Other assisted housing (Section 236, rent supplement)

    # Rural rental help (USDA)
    (USDA, 137),   # Rural rental assistance
    (USDA, 2002),  # Rural housing vouchers
}

omb = pd.read_excel(find_file("outlays_fy*.xlsx"))  # OMB outlays: one row per account, one column per year
omb = omb[omb["Subfunction Code"] == 604]            # Keep only housing assistance (OMB subfunction 604)

# Keep only the rows whose (agency, account) is on our list above.
omb = omb[[(agency, int(code)) in HOUSING_ACCOUNTS
           for agency, code in zip(omb["Agency Name"], omb["Account Code"])]]

housing = {}   # {year: $ millions}
for year in YEARS:
    # OMB's year columns are named "1979", "1980", and so on.  Stop if one is missing.
    if str(year) not in omb.columns:
        raise SystemExit(f"ERROR: OMB outlays file has no column for {year}.")

    # Take out the commas ("1,234" -> "1234") and convert to numbers.
    # A blank cell means the account had no outlays that year.
    values = pd.to_numeric(omb[str(year)].astype(str).str.replace(",", ""), errors="coerce")

    # Add up the accounts.  OMB is in $ thousands, so divide by 1,000 for $ millions.
    housing[year] = values.fillna(0).sum() / 1000.0


# ----------------------------------------------------------------------------
# School meals, child care meals and summer meals (USDA, $ millions)
# ----------------------------------------------------------------------------
# BEA records these as grants to states, not social benefits.
# cncost.xlsx - school lunch + school breakfast + special milk
# ccsummar.xlsx - Child and Adult Care Food Program
# sfsummar.xlsx - Summer Food Service Program

# In each file, column 0 is the fiscal year and the last column is total
# federal cost.  USDA prints some years with a footnote mark ("1997 4]"),
# so the year is read from the first four characters.

def read_usda_cost(pattern):
    raw = pd.read_excel(find_file(pattern), sheet_name=0, header=None)
    out = {}

    # Column 0 = the year label, column -1 (the last one) = total federal cost.
    for label, value in zip(raw.iloc[:, 0], pd.to_numeric(raw.iloc[:, -1], errors="coerce")):
        # Look for a 4-digit year starting with 19 or 20 at the start of the
        # label, so "1997 4]" -> 1997.  Title and note rows have no year and
        # are skipped.
        match = re.match(r"\s*(19|20)\d\d\b", str(label))
        if match and pd.notna(value):
            out[int(match.group())] = float(value)
    return out  # {year: $ millions}


school_meals = read_usda_cost("cncost.xlsx")    # school lunch + breakfast + milk
care_meals   = read_usda_cost("ccsummar.xlsx")  # child and adult care meals
summer_meals = read_usda_cost("sfsummar.xlsx")  # summer meals


# ----------------------------------------------------------------------------
# Lifeline phone/internet discounts (USAC, $ millions, 1998-2022)
# ----------------------------------------------------------------------------
# Only Lifeline is counted: it discounts the phone or internet bill of
# a specific low-income household that qualifies.  The other three USF
# programs don't pay for any household's service:

#   - High Cost pays phone companies to serve rural areas, which lowers
#     costs for everyone there, businesses included.
#   - E-Rate discounts internet for schools and libraries (a service
#     open to everyone, like K-12).
#   - Rural Health Care discounts phone and internet for rural clinics
#     and hospitals.  Patients benefit, but no patient's bill is paid,
#     so there is no specific household to credit.

usac = pd.read_excel(find_file("USAC_USF_Disbursements*.xlsx"), sheet_name=0, header=None)

# The spreadsheet has title rows above the table.  The header row is the
# first row with a cell that says "Year".
usac_header = next(i for i, row in usac.iterrows()
                   if any(str(v).strip().lower() == "year" for v in row))
usac.columns = [str(c).strip() for c in usac.iloc[usac_header]]  # Use that row as the column names
usac = usac.iloc[usac_header + 1:]                                # Keep only the rows below it

# {year: Lifeline $ millions}, skipping rows without a year (e.g. notes).
usac_year = pd.to_numeric(usac["Year"], errors="coerce")
lifeline  = dict(zip(usac_year[usac_year.notna()].astype(int),
                     pd.to_numeric(usac.loc[usac_year.notna(), "Lifeline ($M)"], errors="coerce")))


# ----------------------------------------------------------------------------
# 2021 rent, mortgage and utility arrears relief (BEA Table 5.11, $ millions)
# ----------------------------------------------------------------------------
# Emergency Rental Assistance and Homeowner Assistance Fund payments for
# back rent, mortgages and utilities.  BEA records them as capital transfers
# to persons in 2021Q1 (Table 5.11 footnote 8), so they aren't in Table
# 3.12.
#
# BEA Table 5.11, line 14 ("Other capital transfers paid to persons")
# normally holds about $6-9 billion a year of government payments into its
# own employees' health funds.  Those are work benefits, not household
# transfers.  In 2021Q1 the line also includes the arrears relief, so we
# count only the 2021Q1 jump above the 2020Q4 level:
#   (196,252 - 7,792) / 4 = about $47.1 billion.
#
# Series W027RC, from https://apps.bea.gov/national/Release/TXT/NipaDataQ.txt

w027 = pd.read_csv(find_file("NipaDataQ_W027RC*.csv"))
# A {quarter: value} lookup, e.g. w027["2021Q1"].  Commas are taken out first.
w027 = pd.to_numeric(w027.set_index("Period")["Value"].astype(str).str.replace(",", ""))

# Quarterly BEA numbers are at annual rates (the quarter x 4), so dividing
# the jump by 4 gives the dollars actually paid in that one quarter.
arrears_2021 = (w027["2021Q1"] - w027["2020Q4"]) / 4.0


# ----------------------------------------------------------------------------
# Internet discounts: Emergency Broadband Benefit and Affordable
# Connectivity Program (OMB account 356-1911, outlays, $ millions)
# ----------------------------------------------------------------------------
# Paid to internet providers for discounts given to low-income households.
# The Emergency Connectivity Fund (356-1913) goes to schools and libraries,
# so it isn't used.

# The full OMB outlays file again, this time with every subfunction, not
# just housing.  Each program below pulls its own rows from it.
omb_all = pd.read_excel(find_file("outlays_fy*.xlsx"))

# Agency 356 = the FCC, account 1911 = the internet discount fund.
acp_rows = omb_all[(omb_all["Agency Code"] == 356) & (omb_all["Account Code"] == 1911)]
if acp_rows.empty:
    raise SystemExit("ERROR: OMB account 356-1911 not found.")

internet = {}   # {year: $ millions}
for year in YEARS:
    values = pd.to_numeric(acp_rows[str(year)].astype(str).str.replace(",", ""), errors="coerce")
    internet[year] = values.fillna(0).sum() / 1000.0  # $ thousands -> $ millions; blank (before 2021) = 0


# ----------------------------------------------------------------------------
# Federal share of Medicaid (OMB outlays, $ millions)
# ----------------------------------------------------------------------------
# Agency 9 = Health and Human Services.  Account 512 = Grants to States for
# Medicaid, account 515 = Children's Health Insurance Fund (1998 on).

medicaid_rows = omb_all[(omb_all["Agency Code"] == 9) & omb_all["Account Code"].isin([512, 515])]
if medicaid_rows.empty:
    raise SystemExit("ERROR: OMB accounts 075-0512 and 075-0515 not found.")

medicaid_federal = {}   # {year: $ millions}
for year in YEARS:
    values = pd.to_numeric(medicaid_rows[str(year)].astype(str).str.replace(",", ""), errors="coerce")
    medicaid_federal[year] = values.fillna(0).sum() / 1000.0  # $ thousands -> $ millions


# ----------------------------------------------------------------------------
# VA medical care at VA facilities (OMB outlays, $ millions)
# ----------------------------------------------------------------------------
# OMB subfunction 703 = hospital and medical care for veterans.  Outlays
# are net of the copays and insurance payments VA collects.  Construction
# and research are left out because they aren't care given to a household.
# BEA line 20 (inside line 17, which is already counted) holds VA payments
# to private providers from 2015 on, so it's subtracted.  Before 2015 it's
# empty.

VA_NOT_CARE = [110, 111, 181,   # construction: major, minor, state homes
               161]             # medical and prosthetic research

# Keep VA medical accounts (subfunction 703) except construction and
# research.  "~" means "not": keep accounts that aren't on VA_NOT_CARE.
va_rows = omb_all[(omb_all["Subfunction Code"] == 703)
                  & (omb_all["Agency Name"] == "Department of Veterans Affairs")
                  & ~omb_all["Account Code"].isin(VA_NOT_CARE)]
if va_rows.empty:
    raise SystemExit("ERROR: OMB subfunction 703 not found.")

va_medical = {}   # {year: $ millions}
for year in YEARS:
    values = pd.to_numeric(va_rows[str(year)].astype(str).str.replace(",", ""), errors="coerce")
    va_total = values.fillna(0).sum() / 1000.0  # All VA medical care, $ millions

    # From 2015 on, BEA already counts VA payments to private doctors
    # (line 20), so they're taken out here.
    already_in_bea = bea(20, year) if year >= 2015 else 0.0
    va_medical[year] = va_total - already_in_bea

    # VA care should never come out zero or negative.  If it does, something is wrong.
    if va_medical[year] <= 0:
        raise SystemExit(f"ERROR: VA medical care is not positive in {year}.")


# ----------------------------------------------------------------------------
# Indian Health Service and targeted housing grants (OMB outlays, $ millions)
# ----------------------------------------------------------------------------
# Each is its own OMB account.  A blank cell means no outlays that year.

TARGETED_ACCOUNTS = [
    (9,  390),   # Indian Health Service
    (25, 205),   # HOME Investment Partnerships
    (25, 308),   # Housing Opportunities for Persons with AIDS
    (25, 313),   # Native American housing block grants
    (25, 344),   # Neighborhood Stabilization Program
    (15, 139),   # Grants to states in lieu of low-income housing tax credits
]

targeted = {year: 0.0 for year in YEARS}   # {year: $ millions}, starting at $0

# For each account, find its rows in OMB and add each year's outlays to the total.
for agency, account in TARGETED_ACCOUNTS:
    rows_ = omb_all[(omb_all["Agency Code"] == agency) & (omb_all["Account Code"] == account)]
    if rows_.empty:
        raise SystemExit(f"ERROR: OMB account {agency}-{account} not found.")
    for year in YEARS:
        values = pd.to_numeric(rows_[str(year)].astype(str).str.replace(",", ""), errors="coerce")
        targeted[year] += values.fillna(0).sum() / 1000.0


# ----------------------------------------------------------------------------
# Job Corps (DOL appropriations, $ millions, FY1985 on; zero before)
# ----------------------------------------------------------------------------

job_corps_raw = pd.read_csv(find_file("job_corps_appropriations*.csv"))

# {fiscal year: $ millions}.  The file is in $ thousands, so divide by 1,000.
job_corps_by_year = dict(zip(job_corps_raw["fiscal_year"], job_corps_raw["appropriation_thousands"] / 1000.0))

job_corps = {}   # {year: $ millions}
for year in YEARS:
    if year < 1985:
        job_corps[year] = 0.0   # Before FY1985 Job Corps is inside a bigger DOL account
    elif year in job_corps_by_year:
        job_corps[year] = float(job_corps_by_year[year])
    else:
        # A year from 1985 on with no number means the file is incomplete.
        raise SystemExit(f"ERROR: Job Corps appropriation missing for {year}.")


# ----------------------------------------------------------------------------
# State and local government hospitals, net cost (Census state and local finance file, $ millions)
# ----------------------------------------------------------------------------
# Running costs of government hospitals, less payments to private hospitals
# (already in BEA line 34, other medical care), less what patients and
# insurers pay.  results.csv is in $ thousands.

# header=2, because the column names are on the file's 3rd row (rows 0-1 are titles).
census = pd.read_csv(find_file("results.csv"), header=2, low_memory=False)
census = census[census["State"] == "United States"].copy()  # Keep U.S. totals only, not each state
census["Year"] = pd.to_numeric(census["Year"], errors="coerce")
census = census.dropna(subset=["Year"]).set_index(census["Year"].astype(int))  # Drop note rows; look up rows by year


def census_col(label):
    """One column of the Census state and local finance file as {year: $ millions}.
    Example: census_col("(R45) Chg-Hospitals (A36)") -> {1979: 180600.0, ... , 2022: 223423.7}"""

    # Take out "$", commas and spaces ("$1,234" -> "1234"), convert to numbers,
    # then $ thousands -> $ millions.
    values = pd.to_numeric(census[label].astype(str).str.replace(r"[$,\s]", "", regex=True),
                           errors="coerce") / 1000.0
    return values.to_dict()


hosp_current  = census_col("(E059) Total Hospital-Cur Op")    # running costs of all government hospitals
hosp_private  = census_col("(E064) Hosp-Other-Direct Exp")    # payments to private hospitals, through 2004 only
hosp_charges  = census_col("(R45) Chg-Hospitals (A36)")       # what patients, insurers, Medicare and Medicaid pay

# Census stops reporting payments to private hospitals after 2004, so later
# years use their 2004 share of hospital running costs (0.94%).
private_share_2004 = hosp_private[2004] / hosp_current[2004]

public_hospitals = {}   # {year: $ millions}
for year in YEARS:
    current = need(hosp_current, year, "Census hospital current operations")
    charges = need(hosp_charges, year, "Census hospital charges")
    if year <= 2004:
        private = need(hosp_private, year, "Census payments to private hospitals")  # reported
    else:
        private = current * private_share_2004                                      # estimated at the 2004 share (0.94%)

    # Government's loss on its own hospitals each year:
    #     running costs
    #   - payments to private hospitals (BEA already counts these)
    #   - fees the hospitals collect (patients, insurers, Medicare, Medicaid)
    # Example, 2019: 203.2 - 1.9 - 180.6 = $20.7B
    public_hospitals[year] = current - private - charges

    if public_hospitals[year] < 0:
        raise SystemExit(f"ERROR: public hospital net cost is negative in {year}.")


# ----------------------------------------------------------------------------
# Public colleges: state and local funding (SHEEO, $ millions)
# ----------------------------------------------------------------------------

sheeo = pd.read_excel(find_file("SHEEO_SHEF_*_Report_Data.xlsx"), sheet_name="Report Data")
sheeo = sheeo[sheeo["State"] == "U.S."].set_index("FY")                 # U.S. totals, looked up by fiscal year
appropriations = (sheeo["Education Appropriations"] / 1e6).to_dict()   # {FY: $ millions}, from SHEEO's dollars
state_aid      = (sheeo["State Public Financial Aid"] / 1e6).to_dict()  # state student aid (already in BEA)

# SHEEO splits out state aid only from FY2001, so earlier years use its 2001 share (5.0%).
aid_share_2001 = state_aid[2001] / appropriations[2001]

# SHEEO starts in FY1980.  For 1979, we scale 1980 by how Census's public
# college net cost (running costs net of tuition and charges) changed from
# 1979 to 1980.
college_net = {y: census_col("(E033) High Ed-NEC-Cur Oper (E18)")[y]
                  - census_col("(R43) Chg-High Ed-Other (A18)")[y] for y in (1979, 1980)}

public_college = {}   # {year: $ millions}
for year in YEARS:
    if year == 1979:
        # 1980's subsidy x (Census 1979 / Census 1980)
        base = need(appropriations, 1980, "SHEEO education appropriations")
        base = base * (1 - aid_share_2001) * college_net[1979] / college_net[1980]
    else:
        base = need(appropriations, year, "SHEEO education appropriations")
        if year >= 2001:
            base = base - need(state_aid, year, "SHEEO state public financial aid")  # actual state aid
        else:
            base = base * (1 - aid_share_2001)
            # FY1980-2000: state aid estimated at its FY2001 share (5.0%)
    public_college[year] = base

# College subsidies are split by who attends: public college students by
# family income (IPUMS CPS October).  The survey gives only family income
# brackets (e.g. $25k-$30k), so the brackets are turned into quintiles below.

cps_oct = pd.read_csv(find_file("cps_oct_ipums*.csv*"),              # IPUMS CPS October extract
                      usecols=["YEAR", "FAMINC", "EDGRADE", "EDPUPR", "WTFINL", "EDSUPPWT"])
cps_oct = cps_oct[cps_oct["FAMINC"] < 996]       # drop FAMINC 996 refused, 997 don't know, 999 blank
in_public_college = ((cps_oct["EDPUPR"] == 10)   # EDPUPR 10 = public school
                     & cps_oct["EDGRADE"].isin([301, 302, 303, 304, 401, 402]))   # college years 1-4, grad school 1-2
college_share = {}

for year in YEARS:
    source_year = max(year, 1994)  # Our IPUMS October extract starts in 1994, so 1979-1993 use 1994

    # People and students per income bracket, lowest bracket first.
    this_year = cps_oct["YEAR"] == source_year
    people   = cps_oct[this_year].groupby("FAMINC")["WTFINL"].sum().sort_index()                        # person weight
    students = cps_oct[this_year & in_public_college].groupby("FAMINC")["EDSUPPWT"].sum()             # supplement weight

    students = students.reindex(people.index, fill_value=0)  # A bracket with no students gets 0
    if people.empty or students.sum() <= 0:
        raise SystemExit(f"ERROR: CPS October data missing for {source_year}.")

    # Line up all people poorest to richest.  Each bracket covers a slice
    # of that line, from "low" to "high" (as shares of all people).  A
    # bracket with low = 0.15 and high = 0.25 covers 15%-25% of the way up.
    low  = (people.cumsum() - people) / people.sum()
    high = people.cumsum() / people.sum()

    shares = np.zeros(5)
    for q in range(5):
        top, bottom = (q + 1) / 5, q / 5  # quintile edges: q=0 is 0-0.2, q=1 is 0.2-0.4, ...

        # How much of each bracket falls inside this quintile (0 to 1).  The
        # 0.15-0.25 bracket is half in quintile 1 (0.15-0.20) and half in
        # quintile 2 (0.20-0.25), so half its students go to each.
        part_in_quintile = (np.minimum(high, top) - np.maximum(low, bottom)).clip(lower=0) / (high - low)
        shares[q] = (students * part_in_quintile).sum()

    college_share[year] = shares / shares.sum()  # Each quintile's share of students (sums to 1)


# ----------------------------------------------------------------------------
# FEMA home repair and replacement grants (OpenFEMA, $ millions)
# ----------------------------------------------------------------------------
# HousingAssistanceOwners.csv has one row per disaster and zip code, with
# the grant in repairReplaceAmount.  DisasterDeclarationsSummaries.csv gives
# each disaster's declaration dates, and a disaster is dated by its first
# one.  A few rows (about $2 million in total) carry FEMA test or
# administrative numbers with no declaration, so they're dropped.
# https://www.fema.gov/openfema-data-page/housing-assistance-program-data-owners-v2
# https://www.fema.gov/openfema-data-page/disaster-declarations-summaries-v2

fema_owners = pd.read_csv(find_file("HousingAssistanceOwners*.csv"))
fema_decl   = pd.read_csv(find_file("DisasterDeclarationsSummaries*.csv"))

# Each disaster's year is the year of its first declaration.  .min() picks
# the earliest date, and .str[:4] keeps "2005" from "2005-08-29...".
declared    = fema_decl.groupby("disasterNumber")["declarationDate"].min().str[:4].astype(int)
fema_owners["year"] = fema_owners["disasterNumber"].map(declared)  # Give each grant row its disaster's year

# Rows with no matching declaration (FEMA test numbers) get no year.  Print how much that is.
dropped = fema_owners.loc[fema_owners["year"].isna(), "repairReplaceAmount"].sum() / 1e6
print(f"FEMA rows with no declaration dropped: ${dropped:.1f} million")

# Repair grants by year, in $ millions.  There's no data before 2002, so those years are 0.
fema_by_year = fema_owners.dropna(subset=["year"]).groupby("year")["repairReplaceAmount"].sum() / 1e6
fema_repair = {year: float(fema_by_year.get(year, 0.0)) if year >= 2002 else 0.0 for year in YEARS}

# Every year from 2002 on should have grants.  Stop if one is missing.
for year in range(2002, 2023):
    if year not in fema_by_year.index:
        raise SystemExit(f"ERROR: OpenFEMA has no repair grants for {year}.")


# ----------------------------------------------------------------------------
# Donated food (USDA FNS food distribution programs, $ millions, FY)
# ----------------------------------------------------------------------------
# In fdfoodcosts-sum.xlsx, column 0 is the fiscal year and columns 1-5 are
# NSIP, FDPIR, charitable institutions, CSFP and TEFAP.  "--" means the
# program didn't exist yet and is read as zero.

fd_raw = pd.read_excel(find_file("fdfoodcosts-sum*.xlsx"), header=None)
fd_year = pd.to_numeric(fd_raw[0].astype(str).str[:4], errors="coerce")  # First 4 characters = the year
# The five program columns, with "--" set to 0
fd_cost = fd_raw[[1, 2, 3, 4, 5]].replace("--", 0).apply(pd.to_numeric, errors="coerce")

donated_food = {}   # {year: $ millions}
for year in YEARS:
    match = fd_cost[fd_year == year]  # That year's row
    if match.empty or match.isna().any(axis=None):
        raise SystemExit(f"ERROR: USDA food distribution cost missing for {year}.")
    donated_food[year] = float(match.iloc[0].sum())  # Add up the five programs

# Farmers to Families Food Box, GAO-21-353 Figure 1, purchases ($ millions).
# 2020 = rounds 1-4 ($4.09 billion), 2021 = round 5 ($1.38 billion).
FOOD_BOX = {2020: 950 + 1790 + 870 + 480, 2021: 1380}
for year, value in FOOD_BOX.items():
    donated_food[year] += value


# ----------------------------------------------------------------------------
# Flood insurance net cost, home part (OMB outlays and OpenFEMA, $ millions)
# ----------------------------------------------------------------------------

# (agency, account): the flood insurance fund, the reserve fund, the surcharges and
# investment earnings paid into it, and the interest paid to the Treasury.
NFIP_ACCOUNTS = [(24, 4236), (24, 5701), (24, 570110), (24, 570120), (15, 143300)]

nfip_net = {}   # {year: $ millions}, negative in years premiums cover more than costs
for year in YEARS:
    total = 0.0
    for agency, account in NFIP_ACCOUNTS:
        rows_ = omb_all[(omb_all["Agency Code"] == agency) & (omb_all["Account Code"] == account)]
        total += pd.to_numeric(rows_[str(year)].astype(str).str.replace(",", ""), errors="coerce").fillna(0).sum() / 1000.0
    nfip_net[year] = total
if omb_all[(omb_all["Agency Code"] == 24) & (omb_all["Account Code"] == 4236)].empty:
    raise SystemExit("ERROR: OMB account 024-4236 not found.")

# How much of the flood program goes to homes rather than businesses,
# measured by claim payouts.
claims = pd.read_csv(find_file("NfipClaims_v3_selected_columns*.csv*"))

# Total paid on each claim = building + contents + rebuilding-to-code payments.
claims["paid"] = claims[["amountPaidOnBuildingClaim", "amountPaidOnContentsClaim",
                         "amountPaidOnIncreasedCostOfComplianceClaim"]].fillna(0).sum(axis=1)

# True if the insured building is a home (single family, 2-4 units, apartments, etc.).
claims["home"] = claims["occupancyType"].isin([1, 2, 3, 11, 12, 13, 14, 15, 16])

# One row per year, two columns: dollars paid to homes (True) and to non-homes (False).
by_year = claims.groupby(["yearOfLoss", "home"])["paid"].sum().unstack(fill_value=0)
nfip_home_share = (by_year[True] / by_year.sum(axis=1)).to_dict()  # {year: home share of claim dollars}

nfip_home = {}   # {year: $ millions}
for year in YEARS:
    if year not in nfip_home_share:
        raise SystemExit(f"ERROR: no NFIP claims for {year}.")
    nfip_home[year] = nfip_net[year] * nfip_home_share[year]  # Only the home part of the net cost counts


# ----------------------------------------------------------------------------
# Student loan subsidy ($ millions)
# ----------------------------------------------------------------------------
# See the note at the top.  In the Federal Credit Supplement, column 0 is
# the cohort label ("FY 2019...."), column 1 the original subsidy rate (%),
# column 2 the current reestimated rate (%) and column 8 total
# disbursements to date ($ thousands).

FCS = find_file("BUDGET-*-FCS.xlsx")


# A "cohort" is all the loans made in one fiscal year (e.g. the FY 2019 cohort).
def read_cohorts(sheet, header):
    raw = pd.read_excel(FCS, sheet_name=sheet, header=None)
    labels = raw[0].astype(str)  # Column 0 holds program names and "FY 2019..." cohort labels

    # Find the program's header row (e.g. "Federal Direct Student Loans:").
    start = labels[labels.str.strip() == header].index[0]
    out = {}

    # The program's cohorts sit right under its header, one row per year.
    # Read down until a row isn't a cohort (that's the next program).
    for j in range(start + 1, len(raw)):
        match = re.match(r"\s*FY (\d{4})", labels[j])
        if not match:
            break
        row = pd.to_numeric(raw.iloc[j], errors="coerce")
        # Rates are in %, dollars in $ thousands -> $ millions.
        # Example (made-up numbers): out[2019] = {"original_rate": -1.2, "current_rate": 8.5, "disbursed": 95000}
        out[int(match.group(1))] = {"original_rate": row[1], "current_rate": row[2],
                                    "disbursed": row[8] / 1000.0}
    return out


direct_loans = read_cohorts("Table7", "Federal Direct Student Loans:")  # loans the government makes itself
ffel_loans   = read_cohorts("Table8", "FFEL Guarantees:")                # bank loans the government guaranteed

# There are no cohort rates before 1992, so those years use the old guaranteed loan program's cash outlays.
ffel_cash = omb_all[(omb_all["Agency Code"] == 18) & (omb_all["Account Code"] == 230)]

# CBO add-on for Education: 16.2% fair value - (-4.1%) official = 20.3 points
# (CBO, "Fair-Value Estimates of the Cost of Federal Credit Programs in 2019", Table 1).
EDUCATION_ADD_ON = 0.203

student_loans = {}   # {year: $ millions}
loan_rows = []       # one row per year for output/student_loan_subsidy.csv
for year in YEARS:
    if year < 1992:
        # Before credit reform: cash outlays of the guaranteed loan program.
        cash = pd.to_numeric(ffel_cash[str(year)].astype(str).str.replace(",", ""), errors="coerce").fillna(0).sum() / 1000.0
        student_loans[year] = cash
        loan_rows.append({"year": year, "basis": "cash outlays (OMB 018-0230)",
                          "disbursed": np.nan, "fcra_original": np.nan,
                          "fcra_current": round(cash), "fair_value": np.nan})
        continue
    # 1992 on: that year's Direct Loan and FFEL cohorts.  Either can be
    # missing, since Direct Loans start in 1994 and FFEL ends in 2010.
    cohorts = [c[year] for c in (direct_loans, ffel_loans) if year in c]
    if not cohorts:
        raise SystemExit(f"ERROR: no student loan cohort for {year}.")

    # Subsidy = (official loss rate + add-on) x dollars lent.
    # Example (made-up numbers): (-4% + 20.3%) x $95,000 million = $15,485 million.
    disbursed = sum(c["disbursed"] for c in cohorts)                              # dollars lent
    original  = sum(c["original_rate"] / 100 * c["disbursed"] for c in cohorts)  # first official estimate (output only)
    current   = sum(c["current_rate"]  / 100 * c["disbursed"] for c in cohorts)  # latest official estimate (output only)
    fair      = current + EDUCATION_ADD_ON * disbursed                            # fair value (counted)
    student_loans[year] = fair
    loan_rows.append({"year": year, "basis": "cohort subsidy (FCS)",
                      "disbursed": round(disbursed), "fcra_original": round(original),
                      "fcra_current": round(current),
                      "fair_value": round(fair)})

# SCF quintile shares, by survey year.  The SCF runs every 3 years and is
# used for three splits:
#   edu_debt  - who holds student debt (for student loans)
#   owners    - who owns a home (for FEMA repair grants, SBA home loans, flood insurance)
#   mortgages - who has a mortgage (for FHA, VA and USDA mortgage guarantees)
SCF_YEARS = [1989, 1992, 1995, 1998, 2001, 2004, 2007, 2010, 2013, 2016, 2019, 2022]
scf_share = {}
for y in SCF_YEARS:
    scf = pd.read_csv(find_file(f"scfp{y}excel.zip"),
                      usecols=["WGT", "INCCAT", "EDN_INST", "HOUSES", "NH_MORT"])
    # INCCAT is the family's income group.  Groups 5 (80-90th percentile) and
    # 6 (90-100th) together are the top quintile, so 6 becomes 5.
    group = scf["INCCAT"].clip(upper=5)

    # WGT is the survey weight (how many U.S. families each family stands for).
    #   edu_debt:  weight x dollars of student debt
    #   owners:    weight x 1 if they own a home (True = 1, False = 0)
    #   mortgages: weight x 1 if they have a mortgage
    for key, weight in [("edu_debt",  scf["WGT"] * scf["EDN_INST"]),
                        ("owners",    scf["WGT"] * (scf["HOUSES"] > 0)),
                        ("mortgages", scf["WGT"] * (scf["NH_MORT"] > 0))]:
        total = weight.groupby(group).sum()  # Add up within each quintile
        # Each quintile's share (sums to 1), in order 1-5.  Example: scf_share[("owners", 2022)]
        scf_share[(key, y)] = (total / total.sum()).reindex([1, 2, 3, 4, 5]).to_numpy()


def scf_shares(key, year):
    """SCF quintile shares for `key`, linear between survey years,
    1989 shares held for earlier years."""
    if year <= SCF_YEARS[0]:
        return scf_share[(key, SCF_YEARS[0])]  # 1979-1989 use 1989

    later = next(y for y in SCF_YEARS if y >= year)  # The first survey year at or after this year
    if later == year:
        return scf_share[(key, year)]  # A survey year: use it as is

    # In between surveys: a straight line between the two survey years around it.
    # Example: 2020 sits 1/3 of the way from 2019 to 2022, so 2/3 x 2019 + 1/3 x 2022.
    earlier = max(y for y in SCF_YEARS if y < year)
    w = (year - earlier) / (later - earlier)
    return (1 - w) * scf_share[(key, earlier)] + w * scf_share[(key, later)]


def student_loan_shares(year):
    return scf_shares("edu_debt", year)


loan_table = pd.DataFrame(loan_rows)


# ----------------------------------------------------------------------------
# Other federal loans to households ($ millions)
# ----------------------------------------------------------------------------
# Same method as student loans: (official loss rate + CBO add-on for the
# agency) x dollars lent, by cohort, from the Federal Credit Supplement
# (see "Federal loans" at the top).

# SBA disaster loans: home share of approved dollars, SBA Disaster Loan Data
# https://data.sba.gov/dataset/disaster-loan-data
# SBA lends to both homeowners and businesses after a disaster.  We want only
# the home part, so each fiscal year's share is home / (home + business) dollars.
sba_home_share = {}   # {fiscal year: home share}

# One SBA file per fiscal year.  The file names come in two spellings.
for path in sorted(glob.glob(os.path.join(DATA_ROOT, "**", "*isaster_Loan_Data_FY*.xlsx"), recursive=True)
                + glob.glob(os.path.join(DATA_ROOT, "**", "sba_disaster_loan_data_fy*.xlsx"), recursive=True)):
    fy = 2000 + int(re.search(r"(?i)fy(\d\d)", os.path.basename(path)).group(1))  # "..._FY05.xlsx" -> 2005
    if fy in sba_home_share:
        continue  # Same year under the other spelling, already done
    book = pd.ExcelFile(path)
    dollars = {}
    for kind in ("Home", "Business"):
        # Find the sheet with "Home" (or "Business") in its name, skipping the menu sheet.
        sheet = next(n for n in book.sheet_names if kind.lower() in n.lower() and "menu" not in n.lower())
        raw = pd.read_excel(book, sheet_name=sheet, header=None)
        # The header row is the first row (within the top 15) that mentions "Approved".
        header = next(i for i in range(15) if any("Approved" in str(v) for v in raw.iloc[i]))
        cols = [str(c) for c in raw.iloc[header]]
        data = raw.iloc[header + 1:]
        data.columns = cols
        # approved real estate + contents (+ economic injury for businesses)
        dollars[kind] = sum(pd.to_numeric(data[c], errors="coerce").fillna(0).sum()
                            for c in cols if c.startswith("Approved Amount"))
    sba_home_share[fy] = dollars["Home"] / (dollars["Home"] + dollars["Business"])
# FY2000 and every year 2004-2022 are needed.  Stop if any is missing.
for fy in range(2004, 2023):
    if fy not in sba_home_share or 2000 not in sba_home_share:
        raise SystemExit(f"ERROR: SBA Disaster Loan Data missing for FY{fy} or FY2000.")

# There are no SBA files for 2001-2003, so draw a straight line from 2000 to 2004.
for fy in (2001, 2002, 2003):
    w = (fy - 2000) / 4
    sba_home_share[fy] = (1 - w) * sba_home_share[2000] + w * sba_home_share[2004]

# No files before 2000, so 1992-1999 use the 2000 share.
for fy in range(1992, 2000):
    sba_home_share[fy] = sba_home_share[2000]

# Each loan program: (our name, FCS sheet, its header in the FCS, CBO add-on
# for its agency, quintile split).
#   means_tested - like CBO's means-tested transfers (USDA loans to low-income rural buyers)
#   owners       - by SCF homeowners
#   mortgages    - by SCF families with a mortgage
CREDIT_PROGRAMS = [
    ("usda_502_direct",     "Table7", "Section 502 Single Family Housing:",           0.065, "means_tested"),
    ("usda_504_repair",     "Table7", "Section 504 Housing Repair:",                  0.065, "means_tested"),
    ("sba_disaster_home",   "Table7", "Disaster Assistance Loans:",                   0.097, "owners"),
    ("fha_mmi",             "Table8", "MMI Fund:",                                    0.064, "mortgages"),
    ("fha_hecm",            "Table8", "MMI HECM:",                                    0.064, "mortgages"),
    ("va_guaranty",         "Table8", "Housing Guaranteed Loans:",                    0.021, "mortgages"),
    ("usda_502_guar_pre11", "Table8", "Guaranteed 502 Single Family Housing, Purchase:", 0.065, "mortgages"),
    ("usda_502_guar_refi",  "Table8", "Guaranteed 502, Refinance:",                   0.065, "mortgages"),
    ("usda_502_guar",       "Table8", "Guaranteed 502 Single Family Housing:",        0.065, "mortgages"),
]

# One running total per split, e.g. credit["mortgages"][2022] = all mortgage
# guarantee subsidies in 2022.  Every year starts at $0, so years before 1992 stay 0.
credit = {key: {year: 0.0 for year in YEARS} for key in ("means_tested", "owners", "mortgages")}
credit_rows = []  # one row per program per year, for output/credit_subsidy.csv
for name, sheet, header, add_on, key in CREDIT_PROGRAMS:
    cohorts = read_cohorts(sheet, header)
    for year in range(1992, 2023):
        if year not in cohorts:
            continue  # The program had no loans that year

        c = cohorts[year]
        scale = sba_home_share[year] if name == "sba_disaster_home" else 1.0  # SBA: home part only
        disbursed = c["disbursed"] * scale
        fcra = c["current_rate"] / 100 * disbursed   # Official cost (output only), negative if the loans make money
        fair = fcra + add_on * disbursed             # Fair-value cost (counted)
        credit[key][year] += fair                    # Add to that split's total
        credit_rows.append({"year": year, "program": name, "disbursed": round(disbursed),
                            "fcra": round(fcra), "fair_value": round(fair), "split_by": key})
# Print each program's first and last cohort year, as a check.
for name, *_ in CREDIT_PROGRAMS:
    years = {r["year"] for r in credit_rows if r["program"] == name}
    print(f"  {name}: cohorts {min(years)}-{max(years)}")

# Add each quintile's student-debt share to the student loan output, e.g. "share_bottom".
for i, q in enumerate(QUINTILES):
    loan_table[f"share_{q}"] = [round(student_loan_shares(y)[i], 3) for y in YEARS]


# ----------------------------------------------------------------------------
# CBO tables: household counts and quintile shares
# ----------------------------------------------------------------------------

def read_cbo(table_number):
    # {table_number:02d} writes 1 as "01", so it finds "..._table_01_...".
    path = find_file(f"households_ranked_by_market_inc_table_{table_number:02d}_*_1979_*.csv")
    df = pd.read_csv(path)
    # All households and the five quintiles only (drops groups such as "top_1_percent").
    df = df[(df["household_type"] == "all_households") & (df["income_group"].isin(CBO_GROUPS))]
    # Look rows up by (year, quintile), e.g. cbo_t01.loc[(2022, "lowest_quintile"), "num_households"]
    return df.set_index(["year", "income_group"])


cbo_t01 = read_cbo(1)   # num_households, millions
cbo_t05 = read_cbo(5)   # social insurance, average $ per household
cbo_t06 = read_cbo(6)   # means-tested transfers, average $ per household


def quintile_shares(table, year, column):
    """Each quintile's share of a program's dollars (five numbers, sum 1)."""
    # CBO gives the average per household, so average x households = the quintile's dollars.
    # Example (made-up numbers): $2,000 SNAP per household x 30 million households = $60 billion.
    dollars = np.array([table.loc[(year, g), column] * cbo_t01.loc[(year, g), "num_households"]
                        for g in CBO_GROUPS], dtype=float)
    if np.isnan(dollars).any() or dollars.sum() <= 0:
        raise SystemExit(f"ERROR: CBO column '{column}' unusable for {year}.")
    return dollars / dollars.sum()


# ----------------------------------------------------------------------------
# Public transit and passenger rail operating losses (BEA, OMB, $ millions)
# ----------------------------------------------------------------------------

nipa = pd.read_csv(find_file("NipaDataA_transit.csv"))
nipa["Value"] = pd.to_numeric(nipa["Value"].astype(str).str.replace(",", ""), errors="coerce")
# One row per year, one column per BEA series, e.g. nipa.loc[2022, "L31224"].
nipa = nipa.pivot(index="Period", columns="SeriesCode", values="Value")

transit_sl = {}    # {year: $ millions}, state and local
transit_fed = {}   # {year: $ millions}, federal
for year in YEARS:
    # Stop if any of the five series is missing a year.
    for code in ["L31224", "G17096", "L31207", "L31206", "G17102"]:
        if year not in nipa.index or pd.isna(nipa.loc[year, code]):
            raise SystemExit(f"ERROR: BEA series {code} missing for {year}.")

    # State and local: transit's surplus (negative = a loss, so flip the sign) + transportation subsidies.
    transit_sl[year] = -nipa.loc[year, "L31224"] + nipa.loc[year, "G17102"]

    # Federal: all transportation subsidies, minus airlines and shipping.
    transit_fed[year] = nipa.loc[year, "G17096"] - nipa.loc[year, "L31207"] - nipa.loc[year, "L31206"]

# In 2020-21 COVID airline relief makes BEA's airline line bigger than its
# whole transportation line, so the federal number above breaks.  Those years
# use OMB's transit relief account (021-2812) plus the 2019 federal number.
relief_rows = omb_all[(omb_all["Agency Code"] == 21) & (omb_all["Account Code"] == 2812)]
if relief_rows.empty:
    raise SystemExit("ERROR: OMB account 021-2812 not found.")
for year in [2020, 2021]:
    relief = pd.to_numeric(relief_rows[str(year)].astype(str).str.replace(",", ""), errors="coerce").fillna(0).sum() / 1000.0
    transit_fed[year] = relief + transit_fed[2019]

# Who rides: each quintile's average spending on bus and subway fares (BLS
# Consumer Expenditure Survey).  Series ...LB0102M through ...LB0106M are
# quintiles 1-5.
cx = pd.read_csv(find_file("cx_530311_intracity_transit_quintiles.csv"))
cx = cx[cx["series_id"].str.match(r"CXU530311LB010[2-6]M")]
cx["value"] = pd.to_numeric(cx["value"], errors="coerce")
# One row per year, five columns (bottom to top quintile).
cx_means = cx.pivot(index="year", columns="series_id", values="value").sort_index(axis=1)
if cx_means.isna().any().any() or cx_means.shape[1] != 5:
    raise SystemExit("ERROR: CE transit fare series incomplete.")

transit_share = {}
for year in YEARS:
    source_year = max(year, int(cx_means.index.min()))  # Years before the data starts (2010) use the first year
    if source_year not in cx_means.index:
        raise SystemExit(f"ERROR: no CE transit fares for {source_year}.")
    means = cx_means.loc[source_year].to_numpy(dtype=float)

    # CE quintiles are the same size, so each quintile's share is its average
    # over the sum of the five averages.  Example (made-up numbers): $50 / ($50+$40+$45+$60+$105) = 0.17.
    transit_share[year] = means / means.sum()


# ----------------------------------------------------------------------------
# Build the panel
# ----------------------------------------------------------------------------

# The dollar columns, used for the "average" row and the 2022 printout.
DOLLAR_COLS = ["total_govt", "total_fed", "oasi", "ssdi", "medicare",
               "medicaid_chip", "medicaid_fed", "medicaid_state", "snap", "student_loans",
               "other_fed", "state_local"]

rows = []

for year in YEARS:
    # Households in each quintile that year (CBO gives millions, so x 1e6).
    # The bottom quintile has more households than the top, because each quintile
    # holds 20% of people and poorer households are smaller.
    households = np.array([cbo_t01.loc[(year, g), "num_households"] for g in CBO_GROUPS]) * 1e6

    # National total -> dollars per household in each quintile:
    #   total ($ millions -> dollars) x the quintile's share / the quintile's households
    # Example (made-up numbers): $100 billion x 0.30 / 30 million households = $1,000 each.
    def per_household(total_millions, shares):
        return np.round(total_millions * 1e6 * shares / households).astype(int)

    # Quintile shares: how CBO splits each program across the five quintiles that year.
    # Table 5 = social insurance, Table 6 = means-tested transfers.
    social_security = quintile_shares(cbo_t05, year, "social_security")     # OASI and DI together
    medicare_share  = quintile_shares(cbo_t05, year, "medicare")
    ui_share        = quintile_shares(cbo_t05, year, "unemployment_insurance")
    social_ins      = quintile_shares(cbo_t05, year, "social_insurance_benefits")
    medicaid_share  = quintile_shares(cbo_t06, year, "medicaid_and_chip")
    snap_share      = quintile_shares(cbo_t06, year, "snap")
    ssi_share       = quintile_shares(cbo_t06, year, "ssi")
    means_tested    = quintile_shares(cbo_t06, year, "means_tested_transfers")

    # National totals ($ millions)
    #
    # Social Security: BEA gives one total, split here by SSA's OASI share.
    # Example (made-up numbers): OASI $900 billion / (OASI $900 + DI $100) = 0.90 old-age and survivors.
    oasi_fraction = need(oasi_paid, year, "OASI benefits") / (
        need(oasi_paid, year, "OASI benefits") + need(di_paid, year, "DI benefits"))
    oasi = bea(5, year) * oasi_fraction        # old-age and survivors
    ssdi = bea(5, year) * (1 - oasi_fraction)  # disability

    # Medicare net of enrollee premiums (Part D exists only from 2006).
    premiums = need(premiums_a, year, "Part A premiums") + need(premiums_b, year, "Part B premiums")
    if year >= 2006:
        premiums += need(premiums_d, year, "Part D premiums")
    medicare = bea(6, year) - premiums

    medicaid = bea(32, year)  # Medicaid + CHIP + state medical aid

    # Federal share of Medicaid.  Example (made-up numbers): $600 billion of
    # federal grants / $800 billion of Medicaid = 0.75.
    medicaid_fed_share = medicaid_federal[year] / medicaid
    if not 0 < medicaid_fed_share < 1:
        raise SystemExit(f"ERROR: federal share of Medicaid is {medicaid_fed_share:.2f} in {year}.")
    snap     = bea(21, year)  # food stamps

    unemployment = bea(7, year)   # unemployment insurance
    ssi          = bea(23, year)  # Supplemental Security Income
    # Earnings-based or service-based benefits: veterans (17, 14), VA
    # medical care, military medical (16), federal workers' comp (15),
    # railroad retirement (12), PBGC (13), black lung (22).  Split like
    # social insurance.
    work_based = (sum(bea(line, year) for line in [12, 13, 14, 15, 16, 17, 22])
                  + va_medical[year])
    # Everything else is split like means-tested transfers.
    low_income = (bea(26, year)                                               # other federal benefits
                  + housing[year]                                             # rental aid, public housing
                  + need(school_meals, year, "USDA school meals")
                  + need(care_meals, year, "USDA child and adult care meals")
                  + need(summer_meals, year, "USDA summer meals")
                  + (need(lifeline, year, "USAC Lifeline") if year >= 1998 else 0.0)  # no data before 1998
                  + (arrears_2021 if year == 2021 else 0.0)                   # 2021 back rent and mortgages only
                  + internet[year]                                            # EBB and ACP
                  + donated_food[year]
                  + targeted[year]                                            # Indian Health Service + housing grants
                  + job_corps[year]
                  + credit["means_tested"][year])                             # USDA rural home loans
    # Homeowner programs: FEMA repair grants, SBA home disaster loans and
    # flood insurance
    homeowner = fema_repair[year] + credit["owners"][year] + nfip_home[year]
    mortgage  = credit["mortgages"][year]  # FHA, VA and USDA mortgage guarantees

    # State workers' compensation and temporary disability (line 28), split
    # like social insurance, the same as federal workers' compensation.
    state_social = bea(28, year)

    # State and local benefits other than medical care.  Line 32 is taken
    # out because it's the medicaid_chip column, line 28 because it's split
    # on its own (above), and the net cost of government hospitals is added.
    state_local = bea(27, year) - bea(32, year) - state_social + public_hospitals[year]

    # These two should never be negative.  If one is, a number was read wrong.
    for name, value in [("Medicare net of premiums", medicare), ("state and local", state_local)]:
        if value < 0:
            raise SystemExit(f"ERROR: {name} is negative in {year}.")

    # Dollars per household: each national total is split with its own quintile shares.
    # Each hh_ variable holds five numbers, bottom quintile first.
    hh_oasi     = per_household(oasi,     social_security)
    hh_ssdi     = per_household(ssdi,     social_security)
    hh_medicare = per_household(medicare, medicare_share)
    hh_medicaid = per_household(medicaid, medicaid_share)
    hh_medicaid_fed   = np.round(hh_medicaid * medicaid_fed_share).astype(int)  # federal part
    hh_medicaid_state = hh_medicaid - hh_medicaid_fed                           # state part
    hh_snap     = per_household(snap,     snap_share)
    hh_other    = (per_household(unemployment, ui_share)
                   + per_household(ssi,        ssi_share)
                   + per_household(work_based, social_ins)
                   + per_household(low_income, means_tested)
                   + per_household(homeowner,  scf_shares("owners", year))
                   + per_household(mortgage,   scf_shares("mortgages", year)))
    hh_other    = hh_other + per_household(transit_fed[year], transit_share[year])  # + federal transit, split by riders
    hh_state    = (per_household(state_local, means_tested)                         # state/local benefits + hospitals
                   + per_household(state_social, social_ins)                        # state workers' comp + disability
                   + per_household(transit_sl[year], transit_share[year])           # state/local transit, by riders
                   + per_household(public_college[year], college_share[year]))      # public colleges, by students
    hh_loans    = per_household(student_loans[year], student_loan_shares(year))     # student loans, by student debt

    # One row per quintile.  i is the position (0 = bottom ... 4 = top).
    year_rows = []
    for i, quintile in enumerate(QUINTILES):
        total_fed = int(hh_oasi[i] + hh_ssdi[i] + hh_medicare[i]
                        + hh_medicaid_fed[i] + hh_snap[i] + hh_loans[i] + hh_other[i])
        year_rows.append({
            "income_year":     year,
            "quintile":        quintile,
            "hh_per_quintile": int(round(households[i])),
            "total_govt":      total_fed + int(hh_medicaid_state[i]) + int(hh_state[i]),
            "total_fed":       total_fed,
            "oasi":            int(hh_oasi[i]),
            "ssdi":            int(hh_ssdi[i]),
            "medicare":        int(hh_medicare[i]),
            "medicaid_chip":   int(hh_medicaid[i]),
            "medicaid_fed":    int(hh_medicaid_fed[i]),
            "medicaid_state":  int(hh_medicaid_state[i]),
            "snap":            int(hh_snap[i]),
            "student_loans":   int(hh_loans[i]),
            "other_fed":       int(hh_other[i]),
            "state_local":     int(hh_state[i]),
        })

    # Average over all households, with each quintile weighted by its
    # households.  The quintiles differ in size, so a plain average of the five
    # rows would be wrong.
    average = {"income_year": year, "quintile": "average",
               "hh_per_quintile": int(round(households.mean()))}
    for col in DOLLAR_COLS:
        average[col] = round(sum(r[col] * h for r, h in zip(year_rows, households))
                             / households.sum())

    rows.extend(year_rows)
    rows.append(average)


# ----------------------------------------------------------------------------
# Save
# ----------------------------------------------------------------------------

panel = pd.DataFrame(rows)
output_csv = os.path.join(OUTPUT_DIR, "transfer_distribution_panel.csv")
panel.to_csv(output_csv, index=False)
print(f"Saved {len(panel)} rows to {output_csv}")

loan_csv = os.path.join(OUTPUT_DIR, "student_loan_subsidy.csv")
loan_table.to_csv(loan_csv, index=False)
print(f"Saved {loan_csv}  ($ millions; shares are SCF education-debt shares)")

# Print 2022 as a quick check.
print("\n2022, dollars per household:")
print(panel[panel["income_year"] == 2022][["quintile"] + DOLLAR_COLS].to_string(index=False))

credit_csv = os.path.join(OUTPUT_DIR, "credit_subsidy.csv")
pd.DataFrame(credit_rows).to_csv(credit_csv, index=False)

# One row per year for each program BEA doesn't count as a social benefit
# ($ millions), plus a few quintile shares, for checking against the sources.
extras = pd.DataFrame({"year": list(YEARS),
                       "internet_discounts": [round(internet[y]) for y in YEARS],
                       "fema_repair_grants": [round(fema_repair[y]) for y in YEARS],
                       "donated_food": [round(donated_food[y]) for y in YEARS],
                       "flood_insurance_net": [round(nfip_net[y]) for y in YEARS],
                       "flood_insurance_home_share": [round(nfip_home_share[y], 3) for y in YEARS],
                       "flood_insurance_home": [round(nfip_home[y]) for y in YEARS],
                       "transit_state_local": [round(transit_sl[y]) for y in YEARS],
                       "transit_rail_federal": [round(transit_fed[y]) for y in YEARS],
                       "transit_bottom_share": [round(transit_share[y][0], 3) for y in YEARS],
                       "transit_top_share": [round(transit_share[y][4], 3) for y in YEARS],
                       "va_medical_care": [round(va_medical[y]) for y in YEARS],
                       "ihs_and_targeted_housing": [round(targeted[y]) for y in YEARS],
                       "job_corps": [round(job_corps[y]) for y in YEARS],
                       "public_hospitals": [round(public_hospitals[y]) for y in YEARS],
                       "public_college": [round(public_college[y]) for y in YEARS],
                       "public_college_bottom_share": [round(college_share[y][0], 3) for y in YEARS],
                       "public_college_top_share": [round(college_share[y][4], 3) for y in YEARS]})
extras.to_csv(os.path.join(OUTPUT_DIR, "v21_additions.csv"), index=False)
print(f"Saved {credit_csv} and v21_additions.csv ($ millions)")
