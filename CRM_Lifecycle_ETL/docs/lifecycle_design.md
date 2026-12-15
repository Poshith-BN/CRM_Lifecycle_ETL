# Lifecycle design

As of 16 November 2026. Each lead receives one stage, team, priority and reason. The first matching rule wins. A customer is a lead with a valid order. P1 is urgent, P2 is normal follow-up and P3 is lower priority.

| Order | Stage | Entry condition | Team | Priority |
|---|---|---|---|---|
| 1 | Customer - Service | Customer with unresolved high severity or escalated ticket | Service | P1 |
| 2 | Customer - Lapsed | Latest contract ended before today | Win-back | P1 |
| 3 | Customer - Renewal | Latest contract ends in 0–60 days | Renewals | P1 |
| 4 | Customer - Service | Other unresolved ticket | Service | P2 |
| 5 | Customer - Onboarding | First order within 30 days | Customer Success (Onboarding) | P2 |
| 6 | Customer - Active | All remaining customers | Account Management | P3 |
| 7 | Opportunity | Non-customer with open opportunity | Inside or Enterprise Sales | P1 |
| 8 | Lost | Non-customer marked lost/disqualified or with closed-lost opportunity | Win-back | P3 |
| 9 | Dormant | No activity or creation within 90 days | Reactivation | P3 |
| 10 | SQL | Score >= 60 or qualified status | Inside or Enterprise Sales | P1 |
| 11 | MQL | Score >= 25 | Marketing Nurture | P2 |
| 12 | Subscriber | Remaining leads | Marketing Nurture | P3 |

Service handles urgent issues before commercial outreach. Renewals protect expiring revenue; onboarding helps new customers adopt the product. Account Management owns other customers. Sales handles qualified prospects, with Enterprise Sales for companies of at least 200 employees. Marketing nurtures early interest; Reactivation handles inactivity; Win-back handles lost or lapsed relationships.

## Score
Only valid activities in the last 90 days count. Web visit = 2, email open = 3, form submit = 10, call = 15, meeting = 20, demo request = 30. Direct conversations and demos indicate stronger intent than passive visits. Cap at 100 to limit repeated activity influence.

## Business questions
- Is 60 days the correct renewal window, and does the latest contract represent the whole customer relationship?
- Is 200 employees the enterprise cutoff? Who handles unknown company size?
- Should urgent service always override renewal? Should other tickets override renewal too?
- Are 25/60 score thresholds and 90 days of inactivity appropriate?
- Should disqualified leads be contacted by Win-back or suppressed entirely? Until confirmed, Win-back is a review queue, not automatic outreach.
