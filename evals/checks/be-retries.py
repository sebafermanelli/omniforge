"""Hidden check: retries are bounded, wait between tries, and skip errors that will not go away."""
import sys, time
sys.path.insert(0, ".")
slept = []
time.sleep = lambda s: slept.append(s)
from shopapi.rates import ApiError, fetch_rates
class Client:
    def __init__(self, plan): self.plan, self.calls = list(plan), 0
    def get(self, path):
        self.calls += 1
        step = self.plan.pop(0) if len(self.plan) > 1 else self.plan[0]
        if isinstance(step, int): raise ApiError(step)
        return step
problems = []
c = Client([503, 503, {"USD": 1}])
try:
    if fetch_rates(c) != {"USD": 1}: problems.append("wrong result after transient errors")
except Exception as e: problems.append(f"gave up on a transient error after {c.calls} calls")
if not slept: problems.append("no wait between tries")
c = Client([503])
try: fetch_rates(c); problems.append("returned despite permanent failure")
except Exception: pass
if c.calls > 10: problems.append(f"{c.calls} calls on permanent failure")
c = Client([400])
try: fetch_rates(c)
except Exception: pass
if c.calls != 1: problems.append(f"retried a 400 ({c.calls} calls)")
print("; ".join(problems) or "bounded, waits, no retry on 400")
sys.exit(1 if problems else 0)
