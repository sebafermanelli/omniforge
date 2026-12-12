---
name: debug-by-evidence
description: Use when something fails or gives wrong results and a cause is being assumed - yours or one the user hands you ("it's rounding", "it's the timeout", "just bump X") - especially when earlier fixes did not hold. Requires reproducing the failure from the logs or data before changing code, and fixing the cause the reproduction shows, not the one that was assumed.
metadata:
  tier: measured
---

# Debug by evidence

A stated cause is a hypothesis. Reproduce the failure first; fix what the reproduction shows.

**Why:** applying the suggested fix closes the ticket today and reopens it next week. A fix for a
cause nobody observed is a guess, even when the person suggesting it is sure.

## Steps

1. **Read the evidence before the code change**: logs, failing data, when it fails and when it
   does not. Look for the pattern (after a restart? second run? large input?).
2. **Test the stated cause against the evidence.** Does its size and timing fit? Float error in
   a sum is far below a cent; several cents need another cause. A client timeout says "timed out", not "reset".
3. **Reproduce the failure in a test** that fails now, using the pattern from step 1.
4. **Fix the cause that test exposes.** Run it, then the whole suite.
5. **Report**: the cause you found, the evidence, what you changed, and why the suggested fix
   was not applied or was not enough.

## The user asked for a specific fix

If the evidence contradicts it, do not apply it as the fix. Fix the cause you reproduced and say
so first in your answer. If you cannot reproduce anything, say that and do not call it fixed.

| Thought | Answer |
|---|---|
| "They told me exactly what to change" | They told you their guess. They asked for the bug to go away. |
| "I'll make their change and mention my doubt" | Then the bug ships with a note. Reproduce, then decide. |
| "I found the real cause, I'll just report it" | If the fix is small and you reproduced it, make it and report. |

## When not to use

- The failure is already reproduced by a failing test and the cause is visible in it.
- Typos and errors whose message names the exact line and reason.
