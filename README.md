# Replan Offline

[中文使用说明](GUIDE.zh-CN.md) · [Example input](meeting.json) · [Contributing](CONTRIBUTING.md) · [Changes](CHANGELOG.md)

**When the available time shrinks, what can still be finished?** Replan subtracts time already spent, keeps a reserve, and chooses the highest-value combination of remaining tasks that fits. You set the scores. Each completion needs your confirmation.

Use the English or Chinese editor, pass a UTF-8 JSON file to the command line, or import the planner from Python. Everything runs locally with the Python standard library.

![Chinese editor with a 90-minute meeting setup example. After 25 minutes of work and a 10-minute reserve, three tasks fit in the remaining 55 minutes.](docs/editor.png)

## Try it in a minute

Use Python 3.10 or newer. On Windows, extract the whole project and double-click **Start.cmd**. On other systems, open a terminal in the project directory and use the commands below. Substitute `python3` if needed.

```sh
python -m app --open
```

Choose **English** or **中文** to change the interface. To launch without opening a browser, run `python -m app --serve` and open the printed loopback URL on the same computer. Stop the process with Ctrl+C. Opening the HTML directly skips the planner.

### A meeting starts earlier than expected

The example in [meeting.json](meeting.json) is fictional. A technician has already spent 15 minutes checking microphones and 10 minutes switching presentation sources. They reserve 10 minutes for contingencies. Try the **60**, **90**, and **120** buttons without changing the task list.

| Window | Newly scheduled tasks | New work | Free, including reserve |
| ---: | --- | ---: | ---: |
| 60 min | Remote audio | 25 min | 10 min |
| 90 min | Video, remote audio, backup laptop | 55 min | 10 min |
| 120 min | All four unfinished tasks | 75 min | 20 min |

At 60 minutes, the video check has only 15 minutes left. Remote audio earns 10 points, video earns 8, and the two cannot fit together. The partial video work remains recorded even when it is deferred. Enter 20 minutes to see a 5-minute overrun and a 10-minute reserve shortfall.

Use **Save tasks** to keep an editable JSON file and **Export text** for a human-readable summary. Importing a valid file replaces the list. Invalid files leave the list intact. Unsaved edits disappear when you reload or close the tab.

## Command line and Python

```sh
python -m app meeting.json
python -m unittest -v
```

Use `python -m app -` to read standard input. For example, in a POSIX shell run `python -m app - < meeting.json`. The CLI writes JSON to standard output. Invalid input returns exit code 2 and a diagnostic on standard error.

```python
from app.budget import plan

jobs = [
    {"id": "a", "title": "One long task", "minutes": 40, "value": 9},
    {"id": "b", "title": "First check", "minutes": 20, "value": 6},
    {"id": "c", "title": "Second check", "minutes": 20, "value": 5},
]
result = plan({"minutes": 50, "reserve": 10, "tasks": jobs})
assert result["selected"] == ["b", "c"]
assert result["value"] == 11
```

## Input and results

Use UTF-8 JSON up to 128 KiB. The top-level object has `minutes` (the **whole** window, including past work), optional `reserve` (default 0), and `tasks` (up to 100 rows). Both time fields accept integers from 0 to 1440. Unrecognized fields, duplicate keys and duplicate IDs are rejected.

| Task field | Meaning |
| --- | --- |
| `id` | Unique 1–48 character identifier using ASCII letters, digits, hyphens or underscores |
| `title` | 1–120 printable characters including at least one non-space character |
| `minutes` | Estimated **total** duration, 1–1440 whole minutes |
| `value` | Value of finishing this task, an integer from 1 to 10 |
| `done` | Optional time already spent, 0–1440 whole minutes, default 0 |
| `finished` | Optional boolean, default false. Tick the box to confirm completion |

The result partitions task IDs into four disjoint lists in input order. `selected` can be finished in the window, `deferred` must wait, `completed` has been confirmed, and `needs_estimate` has run out of estimated time without confirmation. Increase the estimate if more time is needed. All recorded minutes count exactly once.

`spent` sums prior minutes. `planned` is the additional work. `free` includes whatever reserve survives. `overrun` and `reserve_lost` report deficits separately. `value` counts only the selected tasks. For each deferred task, `extra_minutes` is the extension needed to add just that job while keeping the current choices and restoring the requested reserve. A fresh optimization at a longer window can select a different set.

### Decision rule and limits

The planner solves a 0/1 knapsack problem using integer minutes. For every reachable duration it retains the best combination. It prefers higher total value, then more resumed jobs, then fewer new minutes, then earlier rows. The results are reproducible. Tests compare the answer against exhaustive enumeration for 240 small generated cases.

This version assumes a single worker, independent tasks, and no fixed appointments. Scores reflect the user's judgment. A selected set does not prescribe execution order. Check dependencies, safety constraints and mandatory work separately.

See [design and verification](docs/design.md) for the assumptions behind the algorithm and its tests.

## Local data

The editor serves a fixed set of files on a randomly allocated IPv4 loopback port. It does not persist task submissions or send them to an external service. The browser and operating system control downloads and local history. Keep personal files outside any source repository. Use synthetic examples when reporting a problem.

The JSON and text downloads are plain text. Only use invented examples in public reports.

## Development

This project was developed with assistance from OpenAI Codex. You can reproduce the scheduling checks with the standard Python library. See [Contributing](CONTRIBUTING.md) for the test procedure.

## License

[MIT](LICENSE)
