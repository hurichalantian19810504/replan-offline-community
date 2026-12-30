# Scheduling issue / 排程问题

Copy the relevant section. Use invented task names and durations only. 请用虚构数据复现。

- **Version / 版本** — commit ID if known, Python version, operating system and browser
- **Entry point / 操作入口** — editor, CLI or Python
- **Steps / 操作步骤** — include any edits after loading the sample
- **Expected / 预计结果** — task IDs, time used, reserve and any completion flags
- **Actual / 实际结果** — include the smallest difference you can show

## Minimal input / 最小输入

Replace the sample with your own synthetic case. Run it with `python -m app case.json`.

```json
{
  "minutes": 30,
  "reserve": 5,
  "tasks": [
    {"id": "one", "title": "Test a display", "minutes": 25, "done": 10, "value": 5}
  ]
}
```

For this example the planner should keep 10 spent minutes, select `one`, plan 15 additional minutes and leave 5 free.

## Feature suggestion / 功能建议

Describe the decision you cannot make today, how you currently handle it, and one small example of the desired result. Leave out account information and private project files.
