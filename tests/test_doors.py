"""The doors for other programs: home/api.py, ask.py on a command line, mcp_server.py for agents. They all say the same, in plain data."""
import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import ask
import mcp_server
from home import api, cost, score as S, settings
from home.kit import Kit
from tests import GOAL, Case, documented, line

THICK = {"panel.wall": .15}


def run(*words, said=None):
    """What ask.py prints for these words, as data, and its status."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        old, sys.stdin = sys.stdin, io.StringIO(said or "")
        try:
            code = ask.main(list(words))
        finally:
            sys.stdin = old
    return code, json.loads(out.getvalue())


class FromPrograms(Case):
    def test_price_and_specification(self):
        got = api.calculate("line-kit", THICK)
        kit = Kit(settings.changed(line(), THICK))
        self.assertEqual(got["price"]["won"], round(sum(cost.standing(kit, GOAL.world()).values())))
        self.assertAlmostEqual(sum(got["price"]["of_which"].values()), got["price"]["won"], delta=10)
        self.assertEqual({t["id"]: t["status"] for t in got["targets"]["each"]}, {id: status for id, (status, _) in S.score(kit.design, GOAL).items()})
        self.assertEqual(sum(got["targets"][word] for word in api.WORDS.values()), got["targets"]["of"])

    def test_everything_is_plain_data(self):
        for do in ("designs", "settings", "schema", "calculate", "compare", "questions", "parts", "drawing"):
            with self.subTest(function=do):
                out = getattr(api, do)()
                self.assertEqual(json.loads(json.dumps(out)), out)

    def test_what_a_change_does(self):
        got = api.compare("line-kit", THICK)
        self.assertEqual(got["won_more"], got["after"]["won"] - got["before"]["won"])
        self.assertAlmostEqual(sum(got["of_which"].values()), got["won_more"], delta=10)
        rows = {row["id"]: row for row in got["specification"]}
        self.assertLess(rows["loss"]["after"], rows["loss"]["before"])
        self.assertNotIn("headroom", rows)                          # it stays as it is, so it is not said
        two = api.compare("line-kit", None, "open-kit")
        self.assertEqual((two["before"]["design"], two["after"]["design"]), ("open-kit", "line-kit"))

    def test_the_schema_accepts_what_the_house_has(self):
        schema = api.schema()
        for path, rule in schema["properties"].items():
            now = settings.value_of(line(), path)
            with self.subTest(setting=path):
                self.assertEqual(rule["default"], now)
                if "enum" in rule:
                    self.assertIn(now, rule["enum"])
                elif "pattern" in rule:
                    self.assertRegex(now, rule["pattern"])
                else:
                    self.assertTrue(rule["minimum"] <= now <= rule["maximum"])

    def test_the_best_house(self):
        got = api.best("line-kit", "price", {"panel.wall": .16}, ["inland"])
        self.assertEqual(got["choices"]["panel.wall"], .16)
        self.assertEqual(got["still_misses"], {})
        self.assertEqual(api.calculate("line-kit", got["choices"])["price"]["won"], got["price"]["won"])          # the choices alone make the same house

    def test_what_to_order(self):
        got, kit = api.parts(), Kit(line())
        self.assertEqual(sum(p["count"] for p in got["panels"]), kit.panels)
        self.assertAlmostEqual(got["kg_with_screws"], kit.kg() + kit.anchor_kg(), delta=.01)
        for site in ("inland", "coast"):
            self.assertEqual(sum(s["count"] for s in got["ground_screws"] if s["site"] == site), kit.anchor_count(site))
        self.assertTrue(got["more_for_the_coast"]["pieces"])

    def test_one_load_in_finite_elements(self):
        got = api.prove("line-kit", {"house.length": 4, "windows.count": 2}, loads=["snow"])
        self.assertEqual((list(got["cases"]), got["stands"]), (["snow"], True))

    def test_mistakes_are_explained(self):
        for call, words in ((lambda: api.calculate("nowhere"), "no design"), (lambda: api.calculate("line-kit", {"panel.wal": .15}), "panel.wal"), (lambda: api.calculate("line-kit", {"panel.wall": 9}), "0.05 to 0.3"),
                            (lambda: api.calculate("line-kit", ["panel.wall"]), "choices"), (lambda: api.parts("folding-house"), "only kits"), (lambda: api.best(aim="beauty"), "aim"), (lambda: api.best(sites=["moon"]), "sites"),
                            (lambda: api.prove(site="moon"), "site"), (lambda: api.prove(loads=["flood"]), "flood")):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                call()


class FromACommandLine(Case):
    def test_documented_commands_work(self):
        """Every line in its own help and in the guides, except the slow ones that other tests run."""
        shown = [x.strip().split("  ")[0].split()[2:] for x in ask.__doc__.splitlines() if x.strip().startswith("python3 ask.py")] + [words for words in documented("ask.py") if "--help" not in words]
        self.assertGreater(len(shown), 15)
        with tempfile.TemporaryDirectory() as folder:
            for words in shown:
                if "--prove" not in words:
                    words = [str(Path(folder) / w) if w.endswith(".glb") else w for w in words]
                    with self.subTest(words=words):
                        code, out = run(*words)
                        self.assertEqual(code, 0)
                        self.assertTrue(out)
            self.assertEqual((Path(folder) / "house.glb").read_bytes()[:4], b"glTF")

    def test_the_same_as_from_a_program(self):
        code, out = run("line-kit", "--set", "panel.wall=0.15")
        done = out.pop("what_the_change_did")
        self.assertEqual((code, out), (0, json.loads(json.dumps(api.calculate("line-kit", THICK)))))
        self.assertEqual(done["won_more"], api.compare("line-kit", THICK)["won_more"])

    def test_a_question_in_json(self):
        ask_for = lambda **q: run("-", said=json.dumps(q))
        self.assertEqual(ask_for(do="calculate", design="line-kit", choices=THICK)[1]["price"], api.calculate("line-kit", THICK)["price"])
        for wrong in ({"do": "a_kit"}, {"do": "calculate", "house": "line-kit"}, {"design": "line-kit"}):       # only what is meant to be asked
            code, out = ask_for(**wrong)
            self.assertEqual((code, list(out)), (2, ["error"]))
        self.assertEqual(run("-", said="{")[0], 2)

    def test_a_mistake_ends_with_status_2(self):
        code, out = run("line-kit", "--set", "panel.wal=0.15")
        self.assertEqual(code, 2)
        self.assertIn("panel.wal", out["error"])


class ForAgents(Case):
    def talk(self, *messages):
        """What the server answers to these messages."""
        out = []
        mcp_server.serve([m if isinstance(m, str) else json.dumps(m) for m in messages], lambda text: out.append(json.loads(text)))
        return out

    def ask(self, method, version=None, **params):
        if version:
            params["_meta"] = {"io.modelcontextprotocol/protocolVersion": version}
        return self.talk({"jsonrpc": "2.0", "id": 7, "method": method, "params": params})[0]

    def test_an_older_client(self):
        """It begins with initialize and then says that it is ready, which asks for no answer."""
        hello = self.ask("initialize", protocolVersion="2025-06-18", capabilities={}, clientInfo={"name": "test", "version": "1"})["result"]
        self.assertEqual((hello["protocolVersion"], hello["serverInfo"]["name"]), ("2025-06-18", "portable-home"))
        self.assertEqual(self.ask("initialize", protocolVersion="1999-01-01")["result"]["protocolVersion"], mcp_server.OLD[0])
        self.assertEqual(self.talk({"jsonrpc": "2.0", "method": "notifications/initialized"}), [])
        self.assertNotIn("resultType", self.ask("tools/list")["result"])

    def test_a_newer_client(self):
        """It brings its version with every request."""
        self.assertEqual(self.ask("server/discover", "2026-07-28")["result"]["supportedVersions"], ["2026-07-28"])
        self.assertEqual(self.ask("tools/list", "2026-07-28")["result"]["resultType"], "complete")
        self.assertEqual(self.ask("tools/list", "2031-01-01")["error"]["code"], -32022)

    def test_every_tool_says_what_it_needs(self):
        tools = {t["name"]: t for t in self.ask("tools/list")["result"]["tools"]}
        self.assertEqual(set(tools), set(mcp_server.TOOLS))
        for name, t in tools.items():
            with self.subTest(tool=name):
                self.assertRegex(name, "^[a-z_]+$")
                self.assertGreater(len(t["description"]), 40)
                self.assertEqual(t["inputSchema"]["type"], "object")
                self.assertLessEqual(set(t["inputSchema"]["required"]), set(t["inputSchema"]["properties"]))
                self.assertEqual(t["annotations"]["readOnlyHint"], name != "save_model")

    def test_every_tool_answers(self):
        """All but the finite elements, which test_one_load_in_finite_elements asks for."""
        with tempfile.TemporaryDirectory() as folder:
            for name in mcp_server.TOOLS:
                if name == "prove_strength":
                    continue
                needs = mcp_server.TOOLS[name][2]["required"]
                given = {"design": "line-kit", "aim": "price", "file": str(Path(folder) / "house.glb")}
                got = self.ask("tools/call", name=name, arguments={k: given[k] for k in needs})["result"]
                with self.subTest(tool=name):
                    self.assertFalse(got["isError"])
                    self.assertEqual(json.loads(got["content"][0]["text"]), got["structuredContent"])
                    self.assertIsInstance(got["structuredContent"], dict)
                    self.assertLess(len(got["content"][0]["text"]), 25_000, "too long for an agent to read")

    def test_mistakes_come_back_as_text(self):
        """So that the agent can try again."""
        for arguments, words in (({"design": "nowhere"}, "no design"), ({}, "missing"), ({"design": "line-kit", "colour": "red"}, "colour"), ({"design": "line-kit", "choices": "thick"}, "choices"), ({"design": "line-kit", "choices": {"panel.wall": 9}}, "0.05 to 0.3")):
            got = self.ask("tools/call", name="calculate_house", arguments=arguments)["result"]
            self.assertTrue(got["isError"])
            self.assertIn(words, got["content"][0]["text"])
        self.assertEqual(self.ask("tools/call", name="build_house", arguments={})["error"]["code"], -32602)
        self.assertEqual(self.ask("prompts/list")["error"]["code"], -32601)
        self.assertEqual([m["error"]["code"] for m in self.talk("{", "[]", '"hello"')], [-32700, -32600, -32600])

    def test_as_a_program(self):
        """Started as an agent starts it, from another folder."""
        lines = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}}, {"jsonrpc": "2.0", "method": "notifications/initialized"},
                 {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "calculate_house", "arguments": {"design": "line-kit"}}}]
        r = subprocess.run([sys.executable, str(S.ROOT / "mcp_server.py")], input="\n".join(map(json.dumps, lines)) + "\n", capture_output=True, text=True, cwd=tempfile.gettempdir(), encoding="utf-8")
        first, second = map(json.loads, r.stdout.splitlines())
        self.assertEqual((first["id"], second["id"], r.stderr), (1, 2, ""))
        self.assertEqual(second["result"]["structuredContent"]["price"], api.calculate()["price"])

    def test_claude_code_finds_it(self):
        entry = json.loads((S.ROOT / ".mcp.json").read_text())["mcpServers"]["portable-home"]
        self.assertTrue(entry["args"][-1].endswith("/mcp_server.py"))
        skill = (S.ROOT / ".claude/skills/house-calculator/SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(skill, r"(?s)^---\nname: house-calculator\ndescription: .{60,}?\n---\n")
        for name in re.findall(r"`([a-z]+(?:_[a-z]+)+)`", skill):
            self.assertIn(name, {*mcp_server.TOOLS, "won_more", "still_misses", "missed_ones", "every_target"}, "the skill names a tool that is not there")


if __name__ == "__main__":
    unittest.main()
