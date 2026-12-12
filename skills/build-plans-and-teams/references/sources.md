# Sources

Most lines are backed by a task with a check, run on 2026-12-11 on fixture `plans`, or name the skill that measures them. The last paragraph lists the ones that are not.

| Practice | Check |
|---|---|
| One limit for the create, the copy and the import; per team; a team over the limit keeps its notes | `sp-limit` |
| One trial; an instant in UTC; the team's own plan not overwritten | `sp-trial` |
| Whole cents; between zero and the price; dates outside the period and an empty period | `sp-prorate` |
| Event only when the action happened; who and whom; no secret; admins of that team only; bounded; newest first | `sp-audit` |
| Keys long and different, from a secure generator (read in the source), not stored whole or in part, not shown in listings, team-scoped, revocable one by one, garbage refused | `sp-apikey` |
| A current admin only; everything removed; other teams untouched; nothing left pointing at a missing team | `sp-erase` |

No task checks these lines: the key prefix; the "when" of an audit event; the event written in the same transaction as the action (the check only sees that a failed add leaves none); the audit reader's role "checked now"; a team deleted in one transaction (the check sees the end state, not a failure halfway); the trial end stored as an instant in UTC (the check passes aware datetimes only); "no function edits or deletes single events"; "ask before inventing the rule"; "never the last admin of a team that stays"; "an account: its owner"; "back up first".
