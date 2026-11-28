# Rezolve Labs capabilities

| Capability | Role in Counterfoil | Status |
| --- | --- | --- |
| TraceWare commerce claim verification | Called after the policy check and before send. It checks every price and stock claim in an outgoing message against recorded tool actions (catalogue lookups, price calculations) and returns a decision with evidence. Only passing messages are sent; on a fail, or if verification is unavailable, a claim-free reply or walk-away is sent instead. | Planned, not yet integrated |

Integration is pending Rezolve Labs account access (team coupon). In the current build, the deterministic policy check and final re-check gate are the only pre-send controls. Every claim already passes the harness truthfulness check: 0 truthfulness violations in 210 dev negotiations.
