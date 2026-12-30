"""Pick whole tasks inside one time window. No I/O or global state."""


import re


def _number(number, field, low=0, high=1440):
    if type(number) is not int or not low <= number <= high:
        raise ValueError(f"{field} must be an integer from {low} to {high}")


def validate(data):
    """Validate one day of tasks. Never coerce input or echo private titles."""
    if not isinstance(data, dict) or set(data) - {"minutes", "reserve", "tasks"}:
        raise ValueError("Expected an object with minutes, optional reserve and tasks")
    _number(data.get("minutes"), "minutes")
    _number(data.get("reserve", 0), "reserve")
    tasks = data.get("tasks")
    if not isinstance(tasks, list) or len(tasks) > 100:
        raise ValueError("tasks must be a list of at most 100 items")
    seen = set()
    for i, task in enumerate(tasks, 1):
        label = f"Task {i}"
        if not isinstance(task, dict) or set(task) - {"id", "title", "value", "minutes", "done", "finished"}:
            raise ValueError(f"{label} must be an object with supported fields")
        if type(task.get("finished", False)) is not bool:
            raise ValueError(f"{label} finished must be true or false")
        key = task.get("id")
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", key):
            raise ValueError(f"{label} needs a short id using letters, digits, _ or -")
        if key in seen:
            raise ValueError(f"{label} has a duplicate id")
        seen.add(key)
        title = task.get("title")
        if not isinstance(title, str) or not title.strip() or len(title) > 120 or not title.isprintable():
            raise ValueError(f"{label} needs a printable title of 1 to 120 characters")
        _number(task.get("minutes"), label + " minutes", 1)
        _number(task.get("done", 0), label + " done")
        _number(task.get("value"), label + " value", 1, 10)


def plan(request):
    """Maximize completion value, then continuity, slack and list order."""
    validate(request)
    tasks = request["tasks"]
    spent = sum(job.get("done", 0) for job in tasks)
    capacity = max(0, request["minutes"] - request.get("reserve", 0) - spent)
    completed, needs_estimate = [], []
    # Each key is an exact cost. Reverse traversal prevents reusing a job.
    states = {0: (0, 0, 0)}
    for i, job in enumerate(tasks):
        cost = job["minutes"] - job.get("done", 0)
        if job.get("finished", False):
            completed.append(job["id"])
            continue
        if cost <= 0:
            needs_estimate.append(job["id"])
            continue
        bit = 1 << (len(tasks) - 1 - i)
        for used in sorted(states, reverse=True):
            end = used + cost
            if end <= capacity:
                score, resumed, mask = states[used]
                choice = (score + job["value"], resumed + int(job.get("done", 0) > 0), mask | bit)
                states[end] = max(states.get(end, choice), choice)
    used = max(states, key=lambda n: (states[n][0], states[n][1], -n, states[n][2]))
    score, _, mask = states[used]
    selected = [t["id"] for i, t in enumerate(tasks)
                if mask & (1 << (len(tasks) - 1 - i))]
    scheduled = set(selected + completed + needs_estimate)
    deferred = [t["id"] for t in tasks if t["id"] not in scheduled]
    # The extension needed to add each job individually, holding this set fixed.
    slack = request["minutes"] - spent - used - request.get("reserve", 0)
    extra = {t["id"]: max(0, t["minutes"] - t.get("done", 0) - slack)
             for t in tasks if t["id"] not in scheduled}
    free = max(0, request["minutes"] - spent - used)
    return dict(selected=selected, completed=completed, deferred=deferred,
                needs_estimate=needs_estimate, value=score, spent=spent, planned=used,
                free=free, overrun=max(0, spent - request["minutes"]),
                reserve_lost=max(0, request.get("reserve", 0) - free),
                extra_minutes=extra)
