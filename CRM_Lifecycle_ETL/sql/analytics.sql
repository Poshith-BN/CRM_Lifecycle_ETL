-- 1. Lead count by lifecycle stage
SELECT lifecycle_stage, COUNT(*) AS lead_count
FROM routing
GROUP BY lifecycle_stage
ORDER BY lead_count DESC;

-- 2. Workload by team and priority
SELECT team, priority, COUNT(*) AS lead_count
FROM routing
GROUP BY team, priority
ORDER BY team, priority;

-- 3. Lifetime value of customers whose latest contract ends within 60 days.
-- Include customers routed to Service as well as Renewals.
SELECT COUNT(*) AS customer_count, COALESCE(SUM(lifetime_value), 0) AS renewal_lifetime_value
FROM routing
WHERE lead_id IN (
    SELECT lead_id FROM orders
    GROUP BY lead_id
    HAVING MAX(contract_end_date) BETWEEN '2026-11-16' AND '2027-01-15'
);

-- 4. Share of SQL-or-better leads by source
SELECT source, COUNT(*) AS total_leads,
       SUM(CASE WHEN lifecycle_stage IN ('SQL', 'Opportunity')
                OR lifecycle_stage LIKE 'Customer%' THEN 1 ELSE 0 END) AS qualified_leads,
       ROUND(100.0 * SUM(CASE WHEN lifecycle_stage IN ('SQL', 'Opportunity')
                OR lifecycle_stage LIKE 'Customer%' THEN 1 ELSE 0 END) / COUNT(*), 2) AS qualified_percent
FROM routing
GROUP BY source
ORDER BY qualified_percent DESC, source;

-- 5. Customers with unresolved high-severity tickets, ranked by lifetime value
SELECT l.lead_id, l.first_name, l.last_name, r.lifetime_value,
       COUNT(t.ticket_id) AS high_ticket_count
FROM leads l
JOIN routing r ON l.lead_id = r.lead_id
JOIN tickets t ON l.lead_id = t.lead_id
WHERE t.severity = 'High' AND t.status IN ('Open', 'Pending', 'Escalated')
  AND r.lifecycle_stage LIKE 'Customer%'
GROUP BY l.lead_id, l.first_name, l.last_name, r.lifetime_value
ORDER BY r.lifetime_value DESC, l.lead_id;

-- Actual results (reference date 2026-11-16)
-- 
-- Question 1
--        lifecycle_stage  lead_count
--            Subscriber          70
--                   MQL          31
--                   SQL          26
--           Opportunity          23
--                  Lost          18
--     Customer - Lapsed          15
--    Customer - Service          14
-- Customer - Onboarding          14
--               Dormant          10
--     Customer - Active          10
--    Customer - Renewal           9
-- 
-- Question 2
--                           team priority  lead_count
--            Account Management       P3          10
-- Customer Success (Onboarding)       P2          14
--              Enterprise Sales       P1          18
--                  Inside Sales       P1          31
--             Marketing Nurture       P2          31
--             Marketing Nurture       P3          70
--                  Reactivation       P3          10
--                      Renewals       P1           9
--                       Service       P1           7
--                       Service       P2           7
--                      Win-back       P1          15
--                      Win-back       P3          18
-- 
-- Question 3
--   customer_count  renewal_lifetime_value
--              12                423000.0
-- 
-- Question 4
--       source  total_leads  qualified_leads  qualified_percent
-- Paid Search           34               19              55.88
--  Trade Show           30               16              53.33
--    Referral           34               17              50.00
--     Website           40               19              47.50
--     Webinar           34               15              44.12
--    Outbound           32               12              37.50
--     Partner           36               13              36.11
-- 
-- Question 5
--  lead_id first_name last_name  lifetime_value  high_ticket_count
--   L0118       Isha    Kapoor        120000.0                  1
--   L0139       Emma     Singh         60000.0                  1
--   L0175       Nina     Mehta         60000.0                  1
--   L0228       Hana      Khan         24000.0                  1
--   L0133      Rohan     Brown         12000.0                  1
--   L0037      Kabir       Roy          5000.0                  1
--   L0123        Dev     Patel          5000.0                  1
