-- Gold: how many member tickets were actually used, game by game.
CREATE OR REFRESH MATERIALIZED VIEW gold.gold_game_day_attendance (
  CONSTRAINT used_within_held EXPECT (tickets_scanned <= tickets_held)
)
COMMENT 'One row per 2026 home game and member tenure group: member tickets held, scanned and not used. Ticket use across games is SUM(tickets_scanned) / SUM(tickets_held), never an average of rates. Synthetic schedule and scans.'
AS SELECT g.game_id, g.game_date, date_trunc('MONTH', g.game_date)::DATE AS game_month, g.season_half, g.day_of_week, g.opponent, g.is_giveaway, o.tenure_group,
  SUM(s.tickets_held) AS tickets_held, SUM(s.tickets_scanned) AS tickets_scanned, SUM(s.tickets_held - s.tickets_scanned) AS tickets_not_used,
  ROUND(try_divide(SUM(s.tickets_scanned), SUM(s.tickets_held)), 4) AS ticket_use_rate
FROM silver.silver_gate_scans AS s
JOIN silver.silver_games AS g ON s.game_id = g.game_id
JOIN gold.gold_member_renewal_outlook AS o ON s.member_id = o.member_id
GROUP BY ALL;
