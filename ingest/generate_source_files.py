# Databricks notebook source
# MAGIC %md
# MAGIC # Generate the synthetic source files
# MAGIC
# MAGIC Everything here is **synthetic**. No real Mariners member, price, schedule or renewal figure is used.
# MAGIC The notebook writes files the way separate systems would export them, one landing folder per system.
# MAGIC The systems deliberately do not share a member ID, and they count "renewed" differently.
# MAGIC
# MAGIC | Prompt's words | Simulated system | Folder | Member ID used |
# MAGIC |---|---|---|---|
# MAGIC | Databases | Ticketing | ticketing_accounts, ticketing_games, ticketing_renewal_orders | `A-004512` |
# MAGIC | Databases | Finance | finance_payments | `4512` |
# MAGIC | Data warehouse | Old reporting warehouse | warehouse_member_history (Parquet) | `a-004512` |
# MAGIC | Cloud storage | Gate scans | gate_scans | `A-004512` |
# MAGIC | Cloud storage | Call notes (documents) | call_notes (JSON Lines) | email |
# MAGIC | SaaS | CRM | crm_contacts | CRM ID and email |
# MAGIC | SaaS | Surveys | surveys | email, messy |
# MAGIC
# MAGIC **Patterns planted on purpose**
# MAGIC 1. Many members joined in 2026, and first-year members renew less often.
# MAGIC 2. Attendance falling in the second half of the season is the strongest warning sign.
# MAGIC 3. Low attendance alone misleads: long-time members who come less still tend to renew.
# MAGIC 4. Reasons in the call notes vary, and some members follow no pattern.

# COMMAND ----------

import json, os, shutil
import numpy as np
import pandas as pd

SEED = 2026
rng = np.random.default_rng(SEED)
dbutils.widgets.text("landing_path", "/Volumes/databricks_interview/raw/landing")
LANDING = dbutils.widgets.get("landing_path")
AS_OF = pd.Timestamp("2026-11-30")        # "today" in the story
OPEN_MMDD, DEADLINE = "10-01", "01-15"    # assumed renewal window, both years
OPEN_TO_ASOF = 60                         # Oct 1 -> Nov 30
WINDOW_DAYS = 106                         # Oct 1 -> Jan 15
N_2025, N_NEW_2026 = 1100, 310

def folder(name):
    """Start from an empty folder so old files never mix with new ones."""
    p = f"{LANDING}/{name}"
    if os.path.isdir(p):
        shutil.rmtree(p)
    os.makedirs(p)
    return p

def sig(x): return 1 / (1 + np.exp(-x))

# COMMAND ----------

# MAGIC %md ## Members and their behaviour
# COMMAND ----------

FIRST = "Alex Jordan Taylor Morgan Casey Riley Jamie Avery Quinn Drew Cameron Reese Skyler Dana Robin Kerry Shawn Leslie Devon Marley Emerson Hayden Rowan Finley Parker Sage Blake Kendall Logan Harper".split()
LAST = "Nguyen Olsen Garcia Kim Patel Johnson Larsen Martinez Chen Williams Tanaka Brown Davis Wilson Lee Anderson Thompson Lopez Clark Lewis Young King Wright Scott Hill Green Adams Baker Nelson Carter Reyes Sato Singh Murphy Foster Hayes Bennett Cole Reed Ward".split()
PLANS = {"Full Season": (81, 1.00), "Half Season": (41, 0.53), "Quarter Season": (20, 0.28)}
TIERS = {"Lower Infield": 5200, "Lower Outfield": 3100, "Club": 7400, "Upper": 1700}

def make_members(n, first_acct, start_year_fn, season):
    plan = rng.choice(list(PLANS), n, p=[.34, .36, .30])
    tier = rng.choice(list(TIERS), n, p=[.28, .27, .10, .35])
    seats = rng.choice([1, 2, 3, 4], n, p=[.08, .62, .10, .20])
    price = np.array([TIERS[t] * PLANS[p][1] * s for t, p, s in zip(tier, plan, seats)]) * rng.normal(1, .05, n)
    nums = first_acct + np.sort(rng.choice(n * 4, n, replace=False))
    return pd.DataFrame(dict(num=nums, plan=plan, tier=tier, seats=seats,
                             value=(price / 10).round() * 10, since=start_year_fn(n)))

def behaviour(m, season, mean_drop, shock):
    """Latent attendance and renewal tendency for one season."""
    n = len(m); tenure = season - m.since.values + 1
    first, loyal = tenure == 1, tenure >= 5
    h1 = np.clip(rng.beta(6, 2.4, n) - .03 * first, .15, .99)
    # About a third of members fade in the second half; first-year members fade a little more often.
    fades = rng.random(n) < (.26 + .10 * first + mean_drop)
    drop = np.where(fades, rng.normal(.30, .09, n), rng.normal(.02, .06, n))
    h2 = np.clip(h1 - drop, .02, .99)
    level = (h1 + h2) / 2
    logit = (2.1 + shock - 1.0 * first + .8 * loyal - 5.0 * np.maximum(0, (h1 - h2) - .08) * np.where(loyal, .55, 1)
             - .5 * (first & (level < .5)) + rng.normal(0, .5, n))
    final = rng.random(n) < sig(logit)
    early = final & (rng.random(n) < np.clip(.60 + .085 * logit, .30, .92))
    day = np.where(early, np.round(OPEN_TO_ASOF * rng.beta(1.15, 1.5, n)), rng.integers(OPEN_TO_ASOF + 1, WINDOW_DAYS + 1, n))
    return m.assign(tenure=tenure, h1=h1, h2=h2, final=final, early=early, day=day.astype(int))

# 2025 members
since25 = lambda n: np.where(rng.random(n) < .19, 2025, 2025 - rng.integers(1, 16, n))
m25 = behaviour(make_members(N_2025, 1001, since25, 2025), 2025, 0.0, 0.0)

# 2026 members = everyone who renewed, plus a big first-year class
cont = m25[m25.final][["num", "plan", "tier", "seats", "value", "since"]].copy()
cont["value"] = (cont.value * 1.03 / 10).round() * 10
new = make_members(N_NEW_2026, 6001, lambda n: np.full(n, 2026), 2026)
m26 = behaviour(pd.concat([cont, new], ignore_index=True), 2026, 0.05, -0.15)
n = len(m26)
m26["name"] = [f"{a} {b}" for a, b in zip(rng.choice(FIRST, n), rng.choice(LAST, n))]
m26["email"] = [f"{x.lower().replace(' ', '.')}{num}@example.com" for x, num in zip(m26.name, m26.num)]
# Twelve pairs of accounts share one email (a household with two accounts): must be flagged, not guessed.
shared = rng.choice(n, 24, replace=False).reshape(12, 2)
for a, b in shared: m26.loc[b, "email"] = m26.loc[a, "email"]
m26["acct"] = [f"A-{x:06d}" for x in m26.num]

# Where each 2026 member stands today
u = rng.random(n)
m26["state"] = np.where(m26.early, "paid", np.select(
    [u < .12, u < .22, u < .30, u < .32], ["verbal", "unpaid", "declined", "paid_no_order"], "open"))
print(len(m25), "members in 2025;", n, "in 2026;", m26.state.value_counts().to_dict())

# COMMAND ----------

# MAGIC %md ## Ticketing (database exports, CSV)
# COMMAND ----------

acc = m26[["acct", "name", "email", "since", "plan", "tier", "seats", "value"]].copy()
acc.columns = ["account_id", "account_name", "email", "member_since", "plan_type", "seat_tier", "seats", "annual_value_usd"]
acc["last_updated"] = "2026-11-28"
old = acc.sample(15, random_state=1).assign(last_updated="2026-04-02", seats=1)  # stale duplicate rows
acc_out = pd.concat([acc, old]).sample(frac=1, random_state=2)
acc_out.to_csv(f"{folder('ticketing_accounts')}/accounts_export.csv", index=False)

dates = pd.date_range("2026-03-26", "2026-09-27")
dates = dates[(dates < "2026-07-13") | (dates > "2026-07-16")]
blocks = [dates[i:i + 6] for i in range(0, len(dates), 12)]   # home stands
home = [d for b in blocks for d in b][:]
extra = [d for d in dates if d not in set(home)]
home = sorted(home + list(rng.choice(np.array(extra), 81 - len(home), replace=False)) if len(home) < 81 else home[:81])
home = [pd.Timestamp(d) for d in home]
OPP = ["Houston", "Texas", "Los Angeles (AL)", "Sacramento", "New York (AL)", "Boston", "Toronto", "Cleveland", "Chicago (AL)", "San Diego", "Minnesota", "Detroit"]
games = pd.DataFrame(dict(game_id=[f"G2026-{i+1:03d}" for i in range(81)], game_date=[d.strftime("%m/%d/%Y") for d in home],
    opponent=[OPP[(i // 3) % len(OPP)] for i in range(81)], first_pitch=[("1:10 PM" if d.dayofweek == 6 else "6:40 PM") for d in home],
    giveaway=np.where(rng.random(81) < .18, "Y", "N")))
games.to_csv(f"{folder('ticketing_games')}/home_games_2026.csv", index=False)

o = m26[m26.state.isin(["paid", "unpaid"])].copy()
o["odate"] = [pd.Timestamp("2026-10-01") + pd.Timedelta(days=int(min(d, OPEN_TO_ASOF))) for d in np.where(o.state == "paid", o.day, rng.integers(20, 58, len(o)))]
orders = pd.DataFrame(dict(order_id=range(70001, 70001 + len(o)), account_id=o.acct.values, season=2027, order_date=[d.strftime("%Y-%m-%d") for d in o.odate],
    order_status="OPEN", seats=o.seats.values, order_value_usd=o.value.values))
cancelled = m26[m26.state == "declined"].head(12)
orders = pd.concat([orders, pd.DataFrame(dict(order_id=range(79001, 79001 + len(cancelled)), account_id=cancelled.acct.values, season=2027,
    order_date="2026-10-20", order_status="CANCELLED", seats=cancelled.seats.values, order_value_usd=cancelled.value.values))])
orders = pd.concat([orders, orders.head(10)])   # ten exact duplicate rows
orders.to_csv(f"{folder('ticketing_renewal_orders')}/renewal_orders_2027.csv", index=False)

# COMMAND ----------

# MAGIC %md ## Finance (database export, CSV)
# COMMAND ----------

rows = []; pid = 500001
paid_day = dict(zip(o.acct, o.odate))
for r in m26.itertuples():
    if r.state in ("paid", "unpaid", "paid_no_order"):
        d = paid_day.get(r.acct, pd.Timestamp("2026-11-10"))
        status = "CLEARED" if r.state != "unpaid" else rng.choice(["FAILED", "PENDING"], p=[.6, .4])
        rows.append((pid, r.num, "2027 RENEWAL DEPOSIT", d.strftime("%Y-%m-%d"), round(r.value * .25, 2), status)); pid += 1
    if rng.random() < .55:   # unrelated payments that must not count as renewals
        rows.append((pid, r.num, rng.choice(["PARKING", "GROUP TICKETS", "2026 PLAYOFF DEPOSIT"]), "2026-08-%02d" % rng.integers(1, 29), round(float(rng.uniform(40, 600)), 2), "CLEARED")); pid += 1
pd.DataFrame(rows, columns=["payment_id", "customer_no", "payment_type", "payment_date", "amount_usd", "payment_status"]).to_csv(
    f"{folder('finance_payments')}/payments_2026.csv", index=False)

# COMMAND ----------

# MAGIC %md ## Old reporting warehouse (Parquet)
# COMMAND ----------

# Last year's ticket use is measured the same noisy way as this year's scans, so the two years are comparable.
def measured(rate, plan, seats):
    k = max(PLANS[plan][0] // 2, 1)
    whole = rng.random(k) < .8
    used = np.where(whole, np.where(rng.random(k) < rate, seats, 0), rng.binomial(seats, rate, k))
    return round(float(used.sum() / (k * seats)), 4)
h = pd.DataFrame(dict(account_id=[f"a-{x:06d}" for x in m25.num], season=2025, tenure_years=m25.tenure.astype("int32"), plan_type=m25.plan, seat_tier=m25.tier,
    seats=m25.seats.astype("int32"), annual_value_usd=m25.value.astype(float),
    first_half_ticket_use=[measured(a, b, c) for a, b, c in zip(m25.h1, m25.plan, m25.seats)],
    second_half_ticket_use=[measured(a, b, c) for a, b, c in zip(m25.h2, m25.plan, m25.seats)],
    renewed_for_2026=m25.final,
    renewed_date=[(pd.Timestamp("2025-10-01") + pd.Timedelta(days=int(d))).date() if f else None for d, f in zip(m25.day, m25.final)]))
h.to_parquet(f"{folder('warehouse_member_history')}/member_history_2025.parquet", index=False)

# COMMAND ----------

# MAGIC %md ## Gate scans (cloud storage, CSV per month)
# COMMAND ----------

gd = pd.DataFrame(dict(game_id=games.game_id, d=home)); gd["half2"] = gd.d >= "2026-07-13"
out = []
for r in m26.itertuples():
    k = PLANS[r.plan][0]
    idx = np.arange(81) if k == 81 else np.sort(rng.choice(81, k, replace=False))
    p = np.where(gd.half2.values[idx], r.h2, r.h1)
    # Households tend to come together: most games are all or nothing.
    whole = rng.random(len(idx)) < .8
    used = np.where(whole, np.where(rng.random(len(idx)) < p, r.seats, 0), rng.binomial(r.seats, p))
    out.append(pd.DataFrame(dict(account_id=r.acct, game_id=gd.game_id.values[idx], d=gd.d.values[idx], tickets_held=r.seats, tickets_scanned=used)))
scans = pd.concat(out)
f = folder("gate_scans")
for mth, g in scans.groupby(scans.d.dt.strftime("%Y_%m")):
    g.drop(columns="d").to_csv(f"{f}/gate_scans_{mth}.csv", index=False)
print(len(scans), "scan rows")

# COMMAND ----------

# MAGIC %md ## CRM and surveys (SaaS exports, CSV)
# COMMAND ----------

REPS = ["M. Alvarez", "J. Whitfield", "S. Okafor", "T. Lindqvist", "P. Ramos"]
def crm_status(s):
    if s == "paid": return rng.choice(["Renewed", "Contacted"], p=[.96, .04])
    if s == "unpaid": return rng.choice(["Renewed", "Contacted"], p=[.9, .1])
    if s == "verbal": return "Renewed"               # a verbal yes, booked as renewed
    if s == "declined": return "Declined"
    return rng.choice(["Contacted", "No Response", "Not Contacted"], p=[.4, .35, .25])
def messy(e): return {0: e, 1: e.upper(), 2: f" {e}", 3: e.capitalize()}[int(rng.integers(0, 4))]
crm = pd.DataFrame(dict(crm_contact_id=[f"CRM-{x}" for x in rng.choice(np.arange(100000, 999999), n, replace=False)], full_name=m26.name,
    email=[messy(e) for e in m26.email], assigned_rep=rng.choice(REPS, n), renewal_status=[crm_status(s) for s in m26.state],
    last_contact_date=[(AS_OF - pd.Timedelta(days=int(x))).strftime("%m/%d/%Y") for x in rng.integers(1, 75, n)]))
changed = rng.choice(n, 30, replace=False)           # members who gave the CRM a different email
crm.loc[changed, "email"] = [f"new.address{i}@example.com" for i in range(30)]
crm.sample(frac=1, random_state=3).to_csv(f"{folder('crm_contacts')}/crm_contacts_export.csv", index=False)

s = m26.sample(500, random_state=4)
score = np.clip(np.round(8.1 - 5 * np.maximum(0, s.h1 - s.h2) + rng.normal(0, 1.5, 500)), 1, 10).astype(int)
pd.DataFrame(dict(response_id=range(1, 501), email=[messy(e) for e in s.email], survey_date="2026-10-%02d" % 6, satisfaction_1_to_10=score)).to_csv(
    f"{folder('surveys')}/postseason_survey_2026.csv", index=False)

# COMMAND ----------

# MAGIC %md ## Call notes (documents, one JSON Lines file per month)
# COMMAND ----------

T = {
 "Price": ["Said the {pct} bump is hard to justify with everything else going up. Wants to see a payment plan before deciding.", "Budget is tight this year, kid starting college. Loves the seats, can't swing the cost.",
   "Asked twice what the cheapest way to stay in would be. Sticker shock on the invoice.", "Comparing our cost to just buying single games on resale, thinks resale comes out ahead.",
   "Company cut the entertainment budget; would have to pay out of pocket now."],
 "Seat location": ["Afternoon sun in their section is brutal, has asked to move {yrs} years running.", "Wants to be closer to the infield. Will stay if we can move them, otherwise probably not.",
   "Complained that the view is blocked by the railing in their row.", "New handrail in front of them, wants a different row on the aisle.", "Friends sit two sections over and they'd like to be near them."],
 "Team performance": ["Frustrated with how the season went. Wants to see what the club does this winter first.", "Said they're not paying to watch another losing year.",
   "Big fan but tired of the bullpen. Waiting on roster moves before committing.", "Let down after last year, says the club didn't build on it."],
 "Cannot attend enough games": ["New job with evening shifts, missed most of August and September.", "Moved to {city}, the drive on weeknights is too much.",
   "Kid's travel ball eats every weekend now, they gave away most of their tickets.", "Too many weeknight games for their schedule. Would look at something smaller.", "Health issue this summer, couldn't get to the park much."],
 "Service or ballpark experience": ["Waited 40 minutes to get in on a giveaway night and missed the first two innings.", "Ticket app kept logging them out at the gate. Third time this year.",
   "Left two voicemails with us in September and nobody called back.", "Unhappy with concession lines and parking exit, said it ruined the night."],
 "Positive or no concern": ["Had a great time this year, just hasn't gotten around to the paperwork.", "Happy with everything, asked when the 2027 schedule comes out.",
   "Loved the member event. Said they'll be back.", "Quick check-in, no issues. Asked about a spring training package."],
}
OPENERS = ["", "Spoke by phone. ", "Returned my call. ", "Caught them at the member event. ", "Left vm, they called back. ", "Email exchange. "]
TAILS = ["", "", " Follow up next week.", " Asked for a call after Thanksgiving.", " Wants an email summary.", " Seemed friendly overall."]
def fill(t): return t.format(pct=rng.choice(["3%", "price", "renewal"]), yrs=rng.choice(["two", "three"]), city=rng.choice(["Olympia", "Bellingham", "Spokane"]))
risk = np.where(m26.state == "paid", .35, 1.0); risk = risk / risk.sum()
pick = m26.iloc[rng.choice(n, 600, p=risk)]          # a member can have more than one note
key, notes = [], []
for i, r in enumerate(pick.itertuples()):
    fade, firsty = (r.h1 - r.h2) > .15, r.tenure == 1
    w = np.array([.22, .12, .18, .12 + .30 * fade, .12, .24 + (.35 if r.state == "paid" else 0)]); w[0] += .12 * firsty
    reason = rng.choice(list(T), p=w / w.sum())
    txt = fill(rng.choice(T[reason]))
    if reason != "Positive or no concern" and rng.random() < .15:   # a second, lesser concern
        other = rng.choice([x for x in T if x not in (reason, "Positive or no concern")])
        extra_txt = fill(rng.choice(T[other]))
        txt += " Also mentioned: " + extra_txt[0].lower() + extra_txt[1:]
    d = pd.Timestamp("2026-06-01") + pd.Timedelta(days=int(rng.integers(0, 181)))
    email = f"unknown{i}@example.com" if rng.random() < .02 else r.email
    notes.append(dict(note_id=f"N{i+1:04d}", note_date=d.strftime("%Y-%m-%d"), member_email=email, rep=str(rng.choice(REPS)), note_text=rng.choice(OPENERS) + txt + rng.choice(TAILS)))
    key.append((f"N{i+1:04d}", reason))
f = folder("call_notes")
for mth in sorted({x["note_date"][:7] for x in notes}):
    with open(f"{f}/call_notes_{mth.replace('-', '_')}.jsonl", "w") as fh:
        fh.writelines(json.dumps({k: str(v) for k, v in x.items()}) + "\n" for x in notes if x["note_date"][:7] == mth)
# Test key, used only to check the AI's sorting. The pipeline never reads this folder.
pd.DataFrame(key, columns=["note_id", "true_reason"]).to_csv(f"{folder('_test_key_call_notes')}/true_reasons.csv", index=False)

# COMMAND ----------

drop = m26.h1 - m26.h2
print(dict(renewed_2025_final=round(m25.final.mean(), 3), by_nov30_2025=round(m25.early.mean(), 3), by_nov30_2026=round(m26.early.mean(), 3),
           first_year_2025=round((m25.tenure == 1).mean(), 3), first_year_2026=round((m26.tenure == 1).mean(), 3)))
dbutils.notebook.exit(json.dumps(dict(members_2025=len(m25), members_2026=n, scans=len(scans), orders=len(orders), payments=len(rows), notes=len(notes), states=m26.state.value_counts().to_dict(),
    final25=round(float(m25.final.mean()), 3), nov30_25=round(float(m25.early.mean()), 3), nov30_26=round(float(m26.early.mean()), 3), first26=round(float((m26.tenure == 1).mean()), 3),
    home_games=len(home), dup_dates=int(len(home) - len(set(home))))))
