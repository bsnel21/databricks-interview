# Project status: Seattle Mariners season-ticket renewals

Decision: which season-ticket members should we contact first, what should we say, and how much 2027 revenue is at risk?

All data is synthetic. Nothing here is a finding about the real Mariners.

## Key decisions
| Decision | Why |
|---|---|
| "Renewed" = 2027 order exists AND first payment cleared | Sales, ticketing and finance each count differently |
| Members match on cleaned account number, or cleaned email; shared or unknown emails are flagged, never guessed | No shared member ID across systems |
| Renewal chance = last year's similar members **who were still undecided on the same date** | Using all members would make this year's undecided look safer than they are |
| Groups: tenure (first year, 2-4, 5+) x attendance trend (falling = ticket use down 20+ points) | Simple to explain; groups under 20 fall back to tenure only |
| AI label reworded from "Schedule or cannot attend" to "Cannot attend enough games" | First run read happy notes as schedule problems: 527/600 correct, then 579/600 |
| Data not re-tuned when tenure came out stronger than falling attendance | Tell the story the data shows |

| Dashboard shows only the business problem or something to act on, each with a goal or comparison | User feedback; ticket-use and concern charts removed (Genie still answers them) |
| Undecided members split into three next-step groups: needs a call or note (184), said yes but not finished (116), contacted and noted (126) | No overlap; first two have a goal of 0 |
| Reps shown as a worklist, not a ranking; no contact-date metric | Reps were assigned at random, and last_contact_date is filled even for members CRM marks Not Contacted (generator flaw, 74 of 74) |

## Assumed or mocked
Campaign Oct 1 to Jan 15 (the real deadline for 2026 was reported as Sept 23, 2025); as-of date Nov 30, 2026; 2027 price = 2026 price; member count, prices, schedule, systems; folders stand in for real source systems.

## Known limits
- Two of the six groups have small undecided counts (21 and 45), so differences between returning-member groups are not reliable.
- Value at risk is an estimate. It is not what calls would save: no call-outcome data exists.
- Accuracy of the AI sorting was measured on the notes the label was adjusted on, so it is optimistic.
- 202 of 426 undecided members have no note on file.
- Verbal, unpaid and paid-no-order members get their group's rate (last year's data has no such statuses).

## Numbers (frozen Nov 30, 2026, 10:15 run)
1,258 members; officially renewed 803 (63.8%) vs 69.8% last year same day; CRM 871, ticketing 845, finance 817.
426 undecided; $1,115,668 at risk; expected 2027 $5,502,222 of $6,753,620 (2026 value).
First-year: 310 members, 182 undecided, $634,065 at risk (57%).
