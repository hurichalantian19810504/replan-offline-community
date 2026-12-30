# Contributing

## Reproduce a scheduling problem

Copy the [issue template](docs/issue-template.md) into a report. Supply the smallest synthetic input that reproduces the behavior. Remove real appointments, client names, locations and credentials. A command and the expected selection are more useful than a screenshot alone.

Run the example and tests from the repository root, with Python 3.10 or newer.

```sh
python -m app meeting.json
python -m unittest -v
```

If the editor is involved, run `python -m app --serve`, visit the printed loopback URL and describe the action that changed the outcome. Include the interface language, operating system, browser and Python version.

## Propose a focused change

1. Add one small regression test using the public interface that shows the incorrect behavior.
2. Fix the issue and run the whole suite. If the ranking rule changes, explain the new tie order with an example and update the independent exhaustive comparison.
3. For browser changes, check both languages, a narrow screen, keyboard operation, an invalid import and a JSON save/import round trip.
4. Keep sample data fictional. Keep local exports, private notes, virtual environments and credentials out of the patch.
5. Describe the problem, the change, a before/after example, and the commands actually run. Mention anything untested.

The [design notes](docs/design.md) list the invariants and explain how the planner breaks ties.
