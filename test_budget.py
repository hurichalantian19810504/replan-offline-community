"""Public API examples for a fixed time budget, with time already spent."""
import unittest

from app.budget import plan


def task(key, minutes, value, done=0):
    return dict(id=key, title=key, minutes=minutes, value=value, done=done)


class FixedWindow(unittest.TestCase):
    def test_two_smaller_jobs_can_outscore_the_largest_job(self):
        jobs = [task("a", 40, 9), task("b", 20, 6), task("c", 20, 5)]
        result = plan({"minutes": 50, "reserve": 10, "tasks": jobs})
        self.assertEqual(result["selected"], ["b", "c"])
        self.assertEqual(result["value"], 11)
        self.assertEqual(result["free"], 10)

    def test_completed_and_partial_work_are_charged_only_once(self):
        jobs = [{**task("past", 20, 9, 25), "finished": True}, task("resume", 40, 5, 30), task("wait", 20, 3)]
        result = plan(dict(minutes=75, reserve=10, tasks=jobs))
        self.assertEqual(result["selected"], ["resume"])
        self.assertEqual((result["spent"], result["planned"], result["free"]), (55, 10, 10))
        self.assertEqual(result["completed"], ["past"])
        self.assertEqual(result["deferred"], ["wait"])

    def test_shrinking_window_shows_overrun_and_lost_reserve(self):
        result = plan(dict(minutes=35, reserve=5,
                           tasks=[task("start", 60, 8, 42), task("next", 1, 10)]))
        self.assertEqual(result["selected"], [])
        self.assertEqual(result["overrun"], 7)
        self.assertEqual(result["reserve_lost"], 5)
        self.assertEqual(result["free"], 0)

    def test_ties_prefer_continuity_then_time_then_input_order(self):
        jobs = [task("short", 9, 8), task("partial", 15, 8, 5)]
        self.assertEqual(plan(dict(minutes=15, tasks=jobs))["selected"], ["partial"])
        jobs = [task("long", 10, 8), task("early", 9, 8), task("late", 9, 8)]
        self.assertEqual(plan(dict(minutes=10, tasks=jobs))["selected"], ["early"])

    def test_rejects_invalid_fields_before_planning(self):
        good = task("a", 20, 2)
        bad = [None, {"tasks": []}, dict(minutes=True, tasks=[]),
               dict(minutes=30, tasks=[good, good]), dict(minutes=1441, tasks=[]),
               dict(minutes=30, tasks=[good], surplus=4), dict(minutes=30, tasks=["x"])]
        for key, value in [("value", 11), ("minutes", 0), ("done", -1), ("title", " "),
                           ("title", "a\nb"), ("id", {}), ("id", "a/b"), ("minutes", 1.5)]:
            bad.append(dict(minutes=30, tasks=[{**good, key: value}]))
        for data in bad:
            with self.subTest(data=data), self.assertRaises(ValueError):
                plan(data)

    def test_compare_240_small_windows_to_exhaustive_search(self):
        from itertools import combinations
        from random import Random
        rng = Random(720)
        for _ in range(240):
            jobs = [task(str(i), rng.randint(4, 40), rng.randint(1, 10), rng.randrange(6))
                    for i in range(rng.randint(0, 8))]
            total, buffer = rng.randrange(151), rng.randrange(25)
            pending = [t for t in jobs if t["done"] < t["minutes"]]
            limit = max(0, total - buffer - sum(t["done"] for t in jobs))
            def cost(group):
                return sum(t["minutes"] - t["done"] for t in group)
            def ranking(group):
                return (sum(t["value"] for t in group), sum(t["done"] > 0 for t in group),
                        -cost(group), [t in group for t in jobs])
            feasible = (g for n in range(len(pending) + 1)
                        for g in combinations(pending, n) if cost(g) <= limit)
            best = max(feasible, key=ranking)
            actual = plan(dict(minutes=total, reserve=buffer, tasks=jobs))
            self.assertEqual(actual["selected"], [t["id"] for t in best])

    def test_completion_is_explicit_even_when_an_estimate_is_exhausted(self):
        tasks = [{**task("finished", 30, 9, 12), "finished": True},
                 task("ran_long", 10, 8, 12), task("exact", 10, 4, 10)]
        result = plan({"minutes": 60, "tasks": tasks})
        self.assertEqual(result["completed"], ["finished"])
        self.assertEqual(result["needs_estimate"], ["ran_long", "exact"])
        self.assertEqual(result["selected"] + result["deferred"], [])
        self.assertEqual(result["spent"], 34)
        with self.assertRaises(ValueError):
            plan({"minutes": 60, "tasks": [{**tasks[0], "finished": "false"}]})

    def test_extra_time_keeps_both_current_choices_and_reserve(self):
        tasks = [task("keep", 45, 9, 10), task("later", 25, 3)]
        result = plan({"minutes": 60, "reserve": 10, "tasks": tasks})
        self.assertEqual(result["selected"], ["keep"])
        self.assertEqual(result["extra_minutes"], {"later": 20})
        overrun = plan({"minutes": 5, "reserve": 10, "tasks": tasks})
        self.assertEqual(overrun["extra_minutes"], {"keep": 50, "later": 40})
