-- Gold: the headline table. One trusted row per member: are they renewed, what is at risk, why, and what to do next.
CREATE OR REFRESH MATERIALIZED VIEW gold.gold_member_renewal_outlook (
  CONSTRAINT has_member_id EXPECT (member_id IS NOT NULL),
  CONSTRAINT open_members_have_a_chance EXPECT (NOT is_undecided OR renewal_chance IS NOT NULL)
)
COMMENT 'Exactly one row per 2026 season-ticket member as of November 30, 2026. Officially renewed means a 2027 order exists AND the first payment cleared. Undecided members get a renewal chance from similar members last year; value_at_risk_usd is annual value times the chance they leave. call_priority 1 is the largest value at risk. Synthetic data, not real Mariners figures.'
AS WITH ord AS (
  SELECT member_id, MIN(order_date) AS order_date FROM silver.silver_renewal_orders WHERE NOT is_cancelled GROUP BY member_id
),
pay AS (
  SELECT member_id, MIN(CASE WHEN is_cleared THEN payment_date END) AS cleared_date, COUNT_IF(NOT is_cleared) > 0 AS has_uncleared
  FROM silver.silver_payments WHERE is_renewal_deposit GROUP BY member_id
),
crm AS (
  SELECT member_id, MAX_BY(crm_renewal_status, last_contact_date) AS crm_renewal_status,
    MAX_BY(assigned_rep, last_contact_date) AS assigned_rep, MAX(last_contact_date) AS last_contact_date
  FROM silver.silver_crm_contacts WHERE member_id IS NOT NULL GROUP BY member_id
),
use AS (
  SELECT s.member_id,
    try_divide(SUM(CASE WHEN g.season_half = 'First half' THEN s.tickets_scanned END), SUM(CASE WHEN g.season_half = 'First half' THEN s.tickets_held END)) AS first_half_ticket_use,
    try_divide(SUM(CASE WHEN g.season_half = 'Second half' THEN s.tickets_scanned END), SUM(CASE WHEN g.season_half = 'Second half' THEN s.tickets_held END)) AS second_half_ticket_use
  FROM silver.silver_gate_scans AS s JOIN silver.silver_games AS g ON s.game_id = g.game_id
  GROUP BY s.member_id
),
note AS (
  -- The latest note that raises a concern; a positive note only if there is no concern on file.
  SELECT member_id, note_reason, note_text, note_date
  FROM silver.silver_call_notes WHERE member_id IS NOT NULL
  QUALIFY ROW_NUMBER() OVER (PARTITION BY member_id ORDER BY (note_reason = 'Positive or no concern') ASC, note_date DESC, note_id DESC) = 1
),
survey AS (
  SELECT member_id, MAX_BY(satisfaction_score, survey_date) AS satisfaction_score FROM silver.silver_surveys WHERE member_id IS NOT NULL GROUP BY member_id
),
m AS (
  SELECT a.member_id, a.account_id, a.member_name, a.member_since, a.tenure_years, a.plan_type, a.seat_tier, a.seats, a.annual_value_usd,
    u.first_half_ticket_use, u.second_half_ticket_use,
  CASE WHEN a.tenure_years = 1 THEN 'First year' WHEN a.tenure_years < 5 THEN '2 to 4 years' ELSE '5+ years' END AS tenure_group,
  CASE WHEN u.first_half_ticket_use - u.second_half_ticket_use >= 0.20 THEN 'Falling' ELSE 'Steady' END AS attendance_trend,
    ord.order_date, pay.cleared_date, crm.crm_renewal_status, crm.assigned_rep, crm.last_contact_date,
    CASE
      WHEN ord.order_date IS NOT NULL AND pay.cleared_date IS NOT NULL THEN 'Renewed'
      WHEN crm.crm_renewal_status = 'Declined' THEN 'Declined'
      WHEN ord.order_date IS NOT NULL THEN 'Ordered, payment not cleared'
      WHEN pay.cleared_date IS NOT NULL THEN 'Paid, no order'
      WHEN crm.crm_renewal_status = 'Renewed' THEN 'Verbal yes only'
      ELSE 'No decision yet'
    END AS renewal_status,
    COALESCE(n.note_reason, 'No note on file') AS main_concern, n.note_text AS latest_note, survey.satisfaction_score
  FROM silver.silver_accounts AS a
  LEFT JOIN ord ON a.member_id = ord.member_id
  LEFT JOIN pay ON a.member_id = pay.member_id
  LEFT JOIN crm ON a.member_id = crm.member_id
  LEFT JOIN use AS u ON a.member_id = u.member_id
  LEFT JOIN note AS n ON a.member_id = n.member_id
  LEFT JOIN survey ON a.member_id = survey.member_id
),
r AS (
  SELECT m.*,
    m.renewal_status = 'Renewed' AS is_officially_renewed,
    m.renewal_status NOT IN ('Renewed', 'Declined') AS is_undecided,
    CASE WHEN m.renewal_status = 'Renewed' THEN 1 WHEN m.renewal_status = 'Declined' THEN 0 ELSE s.renewal_chance END AS renewal_chance
  FROM m LEFT JOIN gold.gold_similar_member_rates AS s ON m.tenure_group = s.tenure_group AND m.attendance_trend = s.attendance_trend
)
SELECT
  member_id, account_id, member_name, renewal_status, is_officially_renewed, is_undecided,
  CASE WHEN is_undecided THEN ROW_NUMBER() OVER (PARTITION BY is_undecided ORDER BY annual_value_usd * (1 - renewal_chance) DESC, member_id) END AS call_priority,
  annual_value_usd, renewal_chance,
  ROUND(annual_value_usd * renewal_chance, 2) AS expected_2027_revenue_usd,
  CASE WHEN is_undecided THEN ROUND(annual_value_usd * (1 - renewal_chance), 2) ELSE 0 END AS value_at_risk_usd,
  main_concern,
  CASE
    WHEN renewal_status = 'Renewed' THEN 'None: renewed'
    WHEN renewal_status = 'Declined' THEN 'Win-back later: already declined'
    WHEN renewal_status = 'Ordered, payment not cleared' THEN 'Fix the payment'
    WHEN renewal_status = 'Paid, no order' THEN 'Create the missing order'
    WHEN main_concern = 'Price' THEN 'Offer a payment plan or smaller plan'
    WHEN main_concern = 'Seat location' THEN 'Offer a seat move'
    WHEN main_concern = 'Cannot attend enough games' THEN 'Offer a smaller or flexible plan'
    WHEN main_concern = 'Service or ballpark experience' THEN 'Manager call to make it right'
    WHEN main_concern = 'Team performance' THEN 'Share the 2027 plan before asking'
    WHEN renewal_status = 'Verbal yes only' THEN 'Send the payment link'
    ELSE 'Call to find out why'
  END AS recommended_action,
  tenure_group, attendance_trend, member_since, tenure_years, plan_type, seat_tier, seats,
  ROUND(first_half_ticket_use, 4) AS first_half_ticket_use, ROUND(second_half_ticket_use, 4) AS second_half_ticket_use,
  satisfaction_score, assigned_rep, last_contact_date, crm_renewal_status, order_date, cleared_date,
  CASE WHEN is_officially_renewed THEN GREATEST(order_date, cleared_date) END AS official_renewal_date,
  latest_note
FROM r;
