# North-star metric + guardrail (Tier A)

## North-star metric
**Trusted resolutions per agent-hour** = number of tickets resolved using a copilot answer that
the agent accepted (pasted/sent) **and** that was grounded (passed K1), divided by agent hours.

Why this is the north star: it captures the whole value chain in one number - the answer must be
*retrieved* (K3), *grounded/trusted* (K1) enough that the agent acts on it, and *fast/cheap*
enough (K4/K5) to actually raise throughput. It rises only when the copilot is simultaneously
correct, trustworthy, and efficient. It maps directly to the business KPI (handle-time reduction,
K6) but is leading rather than lagging.

## Paired guardrail metric
**Grounded-acceptance rate** = of the answers agents accept, the % that are grounded (per-claim,
K1) and correctly cited.

Why pair them: the north star could be gamed by pushing agents to accept more answers (volume up,
quality down). The guardrail prevents that - if acceptance rises while groundedness falls, we are
shipping confident wrong answers, exactly the failure leadership fears. **We only celebrate a
rising north star if the guardrail holds at or above its floor (>= 95% grounded-acceptance).**

| | Metric | Direction | Floor |
|---|--------|-----------|-------|
| North star | Trusted resolutions / agent-hour | maximize | n/a (track trend) |
| Guardrail | Grounded-acceptance rate | hold | >= 95% |
