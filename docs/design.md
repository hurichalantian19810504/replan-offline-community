# Design and verification

## One budget, two interfaces

The browser sends the current list to the local Python process. The CLI reads one JSON object. Both validate input using `app.inputs.parse` and compute the result with `app.budget.plan`. Calling `plan` directly accepts a Python dictionary. Neither path uses an account, an inference model, an external service, a real-time clock or a database.

## Invariants

1. Every row contributes its recorded minutes exactly once, regardless of completion.
2. A finished row never consumes additional capacity. An unfinished row at or above its estimate awaits a revised estimate.
3. The capacity for new work is the larger of zero and the window minus spent time minus the reserve.
4. Each unfinished task can be selected at most once. Only its remaining time counts against capacity.
5. Free minutes include the reserve. Overrun measures past work outside the revised window. A reserve shortfall is reported separately.
6. Selected, deferred, completed and awaiting-estimate IDs partition the input. Each list follows input order.

## Why a table of reachable durations works

For each exact duration, retain the best score, number of resumed tasks and a bit mask for the chosen rows. The first input row gets the highest bit. For identical score and resumed count at a given duration, the larger mask wins. Since future jobs add the same possibilities to either candidate, the discarded candidate cannot improve the final rank.

Process durations in descending order so the same task cannot contribute twice. At the end prefer higher score, more resumed tasks, fewer minutes and finally the larger mask. For 100 tasks and a 1,440-minute window the table has at most 1,441 states. Sorting reachable durations on each step costs at most O(n × B log(B + 1)) time with O(B + 1) states, where B is the capacity and n is the row count. Masks use up to n bits.

## Reproduce the checks

`python -m unittest -v` includes 240 deterministic comparisons against exhaustive enumeration of every subset for lists of up to eight rows. The comparison enumerates subsets directly. Separate cases check explicit completion, overrun, time limits, duplicate keys, input validation and the HTTP boundary.

The local editor binds only to IPv4 loopback, accepts a fixed list of resources and checks the Host, Origin and media type on plan requests. It is designed for a single local user. Do not expose it through a network proxy. Downloaded files and browser history remain under user control.

## Limitations and possible extensions

Task scores are additive. Appointments, hard dependencies, multiple workers and resources are outside this model. For each deferred item the editor shows its extra time requirement if the current set stays fixed. Changing the total time recalculates the best set from scratch. A future version could offer a separately specified dependency-aware policy after collecting examples where the current assumption breaks down.
