"""Cost controls: pinned agent models, short descriptions, lean agent core, the after-job reminder, the Fable warning, budget flags."""
import json, os, re, sys, unittest
from unittest import mock

from tests.helpers import ROOT, SCRIPTS, run, temp_home, transcript

sys.path.insert(0, str(SCRIPTS))

EXPECTED_MODELS = {"figma-maintainer": "opus", "client-comments": "sonnet", "qa-checker": "sonnet", "consistency-auditor": "sonnet",
                   "content-auditor": "sonnet", "accessibility-auditor": "sonnet", "usage-reporter": "haiku"}


def frontmatter(p):
    m = re.match(r"---\n(.*?)\n---", p.read_text(), re.S)
    return dict(l.split(":", 1) for l in m.group(1).splitlines() if ":" in l and not l.startswith(" "))


class Agents(unittest.TestCase):
    def test_every_agent_has_a_pinned_model(self):
        for name, model in EXPECTED_MODELS.items():
            fm = frontmatter(ROOT / "agents" / f"{name}.md")
            self.assertEqual(fm.get("model", "").strip(), model, f"{name} must run on {model}, not inherit the session's model")

    def test_descriptions_stay_short(self):  # sent in every session where the plugin is enabled
        total = 0
        for p in (ROOT / "agents").glob("*.md"):
            d = frontmatter(p).get("description", "").strip()
            total += len(d)
            self.assertLessEqual(len(d), 800, f"{p.name} description is {len(d)} chars")
        self.assertLessEqual(total, 4000)

    def test_maker_core_is_lean_and_guides_exist(self):
        core = (ROOT / "agents" / "figma-maintainer.md").read_text()
        self.assertLess(len(core) // 4, 7000, "figma-maintainer.md core grew back: move task-specific parts into guides/")
        for g in re.findall(r"guides/(maintainer-[a-z-]+\.md)", core):
            self.assertTrue((ROOT / "guides" / g).exists(), g)

    def test_light_qa_is_wired(self):
        self.assertIn("Level: light", (ROOT / "agents" / "qa-checker.md").read_text())
        self.assertIn("Level: light", (ROOT / "commands" / "client-comment.md").read_text())
        self.assertIn("context.json", (ROOT / "agents" / "client-comments.md").read_text())


class Reminder(unittest.TestCase):
    def test_reminder_once_after_qa_clears_the_last_job(self):
        td, home = temp_home()
        try:
            main = transcript(home, ["Use figma-maintainer: fix it"], fm_session=True, name="s1")
            (home / "qa-pending.json").write_text(json.dumps({"s1": [{"agent_id": "a1", "files": ["K"], "job": "/x/work/p/a/b/jobs/2026-11-18-fix",
                                                                      "at": "2099-01-01T00:00:00+00:00"}]}))
            qa = home / "s1" / "subagents" / "agent-q.jsonl"; qa.parent.mkdir(parents=True)
            qa.write_text(json.dumps({"type": "user", "message": {"content": "Job folder: /x/work/p/a/b/jobs/2026-11-18-fix\nFile: K"}}) + "\n")
            run("qa_gate.py", {"agent_type": "figma-maintainer:qa-checker", "agent_id": "q", "transcript_path": str(main),
                               "agent_transcript_path": str(qa)}, home, args=["--subagent-stop"])
            stop = lambda: run("qa_gate.py", {"transcript_path": str(main), "stop_hook_active": False}, home, args=["--stop"])[0]
            first = json.loads(stop())
            self.assertIn("start a new conversation", first.get("systemMessage", ""))
            self.assertNotIn("decision", first)
            self.assertEqual(stop().strip(), "", "the reminder shows only once")
        finally:
            td.cleanup()


class Doctor(unittest.TestCase):
    def test_default_model_detection(self):
        import doctor
        with mock.patch.dict(os.environ, {"ANTHROPIC_MODEL": "claude-fable-5-2"}):
            m, where = doctor.default_model()
        self.assertEqual((m, where), ("claude-fable-5-2", "ANTHROPIC_MODEL"))
        self.assertTrue(doctor.expensive_model(m))
        self.assertFalse(doctor.expensive_model("claude-opus-5-5"))
        td, home = temp_home()
        try:
            (home / "settings.json").write_text(json.dumps({"model": "sonnet"}))
            env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_MODEL"}
            env["CLAUDE_CONFIG_DIR"] = str(home)
            with mock.patch.dict(os.environ, env, clear=True):
                self.assertEqual(doctor.default_model(), ("sonnet", "settings.json"))
        finally:
            td.cleanup()


class Budget(unittest.TestCase):
    def test_heavy_flags_are_token_based(self):
        import usage_report as u
        base = {"agent": "figma-maintainer:qa-checker", "models": ["claude-sonnet-5-5"], "tool_calls": 30,
                "input": 10, "cache_write": 100_000, "cache_read": 1_000_000}
        self.assertEqual(u.budget_flag(base), "")
        self.assertIn("70 tool calls", u.budget_flag(dict(base, tool_calls=70)))
        self.assertIn("input tokens", u.budget_flag(dict(base, cache_read=4_000_000)))
        self.assertIn("Fable", u.budget_flag(dict(base, models=["claude-fable-5-2"])))
        self.assertEqual(u.budget_flag(dict(base, agent="figma-maintainer:figma-maintainer", cache_read=5_000_000)), "")
        self.assertNotIn("$", u.budget_flag(dict(base, tool_calls=99, models=["claude-fable-5-2"])))

    def test_task_line_shows_tokens_not_dollars(self):
        import usage_report as u
        t = {"client": "Acme › Site", "description": "Fix hero", "models": {"claude-opus-5-5"}, "tool_calls": 12, "minutes": 3,
             "input": 20, "cache_write": 1_000, "cache_read": 50_000, "output": 2_000, "thinking": 300, "usd": 1.23,
             "per_model": {"claude-opus-5-5": {}}, "agent": "figma-maintainer:figma-maintainer"}
        pricing = json.loads((ROOT / "knowledge" / "pricing.json").read_text())
        line = u.task_line(t, {"currencies": ["USD", "INR"], "fx": {}}, pricing)
        self.assertNotIn("$", line); self.assertNotIn("INR", line)
        for part in ("Opus 5.5", "input 51,020", "uncached 20", "cache write 1,000", "cache read 50,000", "output 2,000", "reasoning 300", "total 53,020"):
            self.assertIn(part, line)


class CostReports(unittest.TestCase):
    def _home(self):
        td, home = temp_home()
        (home / "pricing.json").symlink_to(ROOT / "knowledge" / "pricing.json")
        return td, home

    def _transcript(self, home, n_main):
        main = home / "sessX.jsonl"
        rows = [{"type": "user", "cwd": "/tmp/work", "timestamp": "2026-11-18T10:00:00Z", "message": {"content": "Use figma-maintainer: x"}}]
        for i in range(n_main):
            rows.append({"type": "assistant", "timestamp": f"2026-11-18T10:0{i + 1}:00Z", "isSidechain": False,
                         "message": {"id": f"m{i}", "model": "claude-opus-5-5", "content": [],
                                     "usage": {"input_tokens": 1000, "output_tokens": 500, "cache_read_input_tokens": 10000}}})
        main.write_text("".join(json.dumps(r) + "\n" for r in rows))
        sub = home / "sessX" / "subagents"; sub.mkdir(parents=True, exist_ok=True)
        (sub / "agent-a1.jsonl").write_text(json.dumps({"type": "assistant", "timestamp": "2026-11-18T10:05:00Z", "isSidechain": True,
            "message": {"id": "s1", "model": "claude-sonnet-5-5", "content": [], "usage": {"input_tokens": 2000, "output_tokens": 800}}}) + "\n")
        (sub / "agent-a1.meta.json").write_text(json.dumps({"agentType": "figma-maintainer:qa-checker", "description": "QA test"}))
        return main

    def test_session_row_upsert(self):
        td, home = self._home()
        try:
            main = self._transcript(home, 2)
            hook = {"transcript_path": str(main), "agent_id": "a1", "agent_type": "figma-maintainer:qa-checker"}
            run("usage_report.py", hook, home, args=["--hook-subagent-stop"])
            rows = [json.loads(l) for l in (home / "usage-sessions.jsonl").read_text().splitlines()]
            self.assertEqual(len(rows), 1); self.assertEqual(rows[0]["session"], "sessX"); self.assertEqual(rows[0]["tasks"], 1)
            first = rows[0]["main_usd"]
            self._transcript(home, 4)  # the conversation grew: same session, updated row
            run("usage_report.py", hook, home, args=["--hook-subagent-stop"])
            rows = [json.loads(l) for l in (home / "usage-sessions.jsonl").read_text().splitlines()]
            self.assertEqual(len(rows), 1); self.assertGreater(rows[0]["main_usd"], first)
        finally:
            td.cleanup()

    def test_consolidated_report_sums_and_filters(self):
        td, home = self._home()
        try:
            (home / "usage-log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in [
                {"date": "2026-11-10", "agent": "figma-maintainer:figma-maintainer", "client": "Acme › Site", "usd": 2.0, "new_tokens": 1, "cache_read": 1, "tool_calls": 10, "models": ["claude-opus-5-5"]},
                {"date": "2026-11-12", "agent": "figma-maintainer:qa-checker", "client": "Acme › Site", "usd": 1.0, "new_tokens": 1, "cache_read": 1, "tool_calls": 5, "models": ["claude-sonnet-5-5"]},
                {"date": "2026-11-12", "agent": "other-plugin:builder", "client": "", "usd": 50.0, "new_tokens": 1, "cache_read": 1, "tool_calls": 5, "models": []}]))
            (home / "usage-sessions.jsonl").write_text(json.dumps({"session": "s1", "first": "2026-11-10", "last": "2026-11-12", "main_usd": 4.0,
                                                                  "tasks": 2, "tasks_usd": 3.0, "clients": ["Acme › Site"]}) + "\n")
            out = run("usage_report.py", {}, home, args=["--all"])[0]
            self.assertIn("1 session(s), 2 plugin task(s)", out)
            self.assertIn("$7.00", out)  # estimated cost: 4 main + 3 tasks; the other plugin's $50 is left out
            self.assertIn("Tokens: input", out)
            out2 = run("usage_report.py", {}, home, args=["--all", "--since", "2026-11-11"])[0]
            self.assertIn("1 plugin task(s)", out2)
        finally:
            td.cleanup()

    def test_default_report_is_one_conversation_or_task(self):
        cmd = (ROOT / "commands" / "cost-report.md").read_text()
        self.assertNotIn("client <name>", cmd); self.assertNotIn("all-sessions", cmd)
        allc = (ROOT / "commands" / "cost-report-all.md").read_text()
        self.assertIn("disable-model-invocation: true", allc); self.assertIn("--all", allc)
        self.assertIn("Consolidated:", (ROOT / "agents" / "usage-reporter.md").read_text())


class ModelRouting(unittest.TestCase):
    """The pinned models are defaults. Callers pick lighter or heavier ones by job weight, and the hook stays cheap."""

    def test_models_follow_job_weight(self):
        maker = frontmatter(ROOT / "agents" / "figma-maintainer.md")["description"]
        for word in ("'sonnet'", "Opus"):
            self.assertIn(word, maker)
        self.assertNotIn("'fable'", maker)
        self.assertEqual(frontmatter(ROOT / "commands" / "apply-comments.md").get("model", "").strip(), "sonnet")
        for cmd in ("apply-comments.md", "client-comment.md"):
            self.assertIn("Model by job weight", (ROOT / "commands" / cmd).read_text(), cmd)
        resp = (ROOT / "commands" / "make-responsive.md").read_text()
        self.assertIn("no `model` override", resp); self.assertNotIn("model: fable", resp)

    def test_fast_run_is_opt_in(self):
        apply = (ROOT / "commands" / "apply-comments.md").read_text()
        self.assertIn("only when my request contains the word `fast`", apply)
        self.assertIn("`effort: medium`", apply)
        self.assertIn("the QA check and the hold rule all stay", apply)

    def test_reports_are_saved_by_the_plugin_not_retyped(self):
        self.assertIn("never write that one", (ROOT / "agents" / "figma-maintainer.md").read_text())
        self.assertIn("Don't write `qa.md`", (ROOT / "agents" / "qa-checker.md").read_text())
        apply = (ROOT / "commands" / "apply-comments.md").read_text()
        self.assertIn("the plugin saves the maker's reply as `report.md`", apply)
        self.assertIn("usage_report.py --session", apply)

    def test_prompt_hook_hands_over_the_session_id(self):
        td, home = temp_home()
        try:
            out = run("image_gate.py", {"prompt": "Use figma-maintainer: fix the hero copy, images from iStock",
                                        "transcript_path": "", "session_id": "abcd1234-0000-4000-8000-123456789abc"}, home)[0]
            self.assertIn("usage_report.py --session: abcd1234-0000-4000-8000-123456789abc", out)
        finally:
            td.cleanup()


if __name__ == "__main__":
    unittest.main()
