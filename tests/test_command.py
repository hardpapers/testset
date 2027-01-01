"""The command as a stranger runs it."""
import ast
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "examples" / "invented"


def run(*args, cwd="/"):
    return subprocess.run([sys.executable, "-I", str(ROOT / "testset.py"), *map(str, args)],
                          capture_output=True, text=True, cwd=cwd, timeout=60)


class Command(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def outputs(self, which="perfect"):
        paths = []
        for r in ("A", "B", "C1", "C2"):
            path = self.dir / f"{which}-{r}.jsonl"
            done = run("baseline", which, "--run", r, "--answers", EXAMPLE / "answers.jsonl",
                       "--library", EXAMPLE / f"library-{'b' if r == 'B' else 'a'}.jsonl", "--to", path)
            self.assertEqual(done.returncode, 0, done.stderr)
            paths.append(path)
        return paths

    def test_check_the_example(self):
        done = run("check", "--answers", EXAMPLE / "answers.jsonl", "--votes", EXAMPLE / "votes.jsonl",
                   "--library-a", EXAMPLE / "library-a.jsonl", "--library-b", EXAMPLE / "library-b.jsonl")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_check_names_the_line(self):
        bad = self.dir / "bad.jsonl"
        bad.write_text('{"format":"testset-output/1"}\n{"paper":"p001","status":"ok","refs":[{"text":"x"}]}\nnot json\n', encoding="utf-8")
        done = run("check", "--output", bad)
        self.assertEqual(done.returncode, 1)
        for words in ("line 1", "line 2", "line 3"):
            self.assertIn(words, done.stdout)

    def test_score_writes_the_same_bytes_twice(self):
        outs = self.outputs()
        seen = []
        for name in ("one", "two"):
            to = self.dir / name
            done = run("score", "--answers", EXAMPLE / "answers.jsonl", "--to", to, *outs)
            self.assertEqual(done.returncode, 0, done.stderr)
            seen.append({p.name: p.read_bytes() for p in sorted(to.iterdir())})
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(sorted(seen[0]), ["card.html", "card.json", "card.md", "faults.json", "faults.tsv"])
        card = seen[0]["card.md"].decode()
        self.assertIn("SELF-REPORTED", card)
        self.assertIn("Levels 2 and 3 were chosen to be hard", card)
        groups = {g["id"]: g for g in json.loads(seen[0]["card.json"])["groups"]}
        self.assertEqual(groups["drawn"]["lookalikes_right_in_both"],
                         {"exact": {"right": 4, "of": 4}, "wide": {"right": 2, "of": 4}})
        self.assertIn("papers on which Example Reader was built", card)
        read = {g: next(r for r in x["rows"] if r["row"] == "References read correctly, PDF as published")["cells"] for g, x in groups.items()}
        self.assertEqual({c: v["of"] for c, v in read["drawn"].items()}, {"Level 1": 6, "Level 2": 3})
        self.assertEqual({c: v["of"] for c, v in read["dev-example"].items()}, {"All": 1}, "the as-read entry is not counted")
        self.assertNotIn("rows", json.loads(seen[0]["card.json"]), "there is no common table")

    def test_compare_names_the_loss_and_sets_the_exit_code(self):
        old = self.outputs()[0]
        done = run("compare", "--answers", EXAMPLE / "answers.jsonl", "--before", old, "--after", old)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        new = self.dir / "new.jsonl"
        lines = [json.loads(x) for x in old.read_text(encoding="utf-8").splitlines()]
        lines[0]["version"] = "2"
        gone = lines[1]["refs"].pop(1)
        lines[1]["marks"] = [m for m in lines[1]["marks"] if m["ref"] != gone["id"]]
        for link in lines[1]["links"]:
            link["to"] = [t for t in link["to"] if t != gone["id"]]
        new.write_text("\n".join(map(json.dumps, lines)) + "\n", encoding="utf-8")
        done = run("compare", "--answers", EXAMPLE / "answers.jsonl", "--before", old, "--after", new)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("p001-ref-0002", done.stdout)
        lines[0]["program"] = "another"
        new.write_text("\n".join(map(json.dumps, lines)) + "\n", encoding="utf-8")
        done = run("compare", "--answers", EXAMPLE / "answers.jsonl", "--before", old, "--after", new)
        self.assertEqual(done.returncode, 2)
        self.assertIn("same program", done.stderr)

    def test_partial_run_has_no_headline(self):
        outs = self.outputs()
        done = run("score", "--answers", EXAMPLE / "answers.jsonl", "--to", self.dir / "part", outs[0])
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("PARTIAL", (self.dir / "part" / "card.md").read_text(encoding="utf-8"))

    def test_failed_paper_does_not_improve_the_false_marks(self):
        rates = []
        for fail in (False, True):
            outs = []
            for path in self.outputs("nearest-title")[:2]:
                lines = path.read_text(encoding="utf-8").splitlines()
                if fail:
                    lines[2] = '{"paper": "p002", "status": "failed"}'
                path = self.dir / f"{fail}-{path.name}"
                path.write_text("\n".join(lines) + "\n", encoding="utf-8")
                outs.append(path)
            done = run("score", "--answers", EXAMPLE / "answers.jsonl", "--to", self.dir / str(fail), *outs)
            self.assertEqual(done.returncode, 0, done.stderr)
            card = json.loads((self.dir / str(fail) / "card.json").read_text(encoding="utf-8"))
            row = next(r for r in card["groups"][0]["rows"] if r["row"] == "False marks when absent, exact work")
            rates.append(row["cells"]["Level 2"])
        self.assertEqual((rates[0]["n"], rates[0]["of"]), (1, 1))
        self.assertEqual((rates[1]["n"], rates[1]["of"]), (0, 0))

    def test_outputs_of_two_programs_are_refused(self):
        outs = self.outputs()
        text = outs[1].read_text(encoding="utf-8").replace('"program": "perfect', '"program": "other', 1)
        outs[1].write_text(text, encoding="utf-8")
        done = run("score", "--answers", EXAMPLE / "answers.jsonl", "--to", self.dir / "x", *outs)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("program", done.stderr)

    def test_only_the_standard_library_and_no_network(self):
        network = {"socket", "ssl", "urllib", "http", "ftplib", "smtplib", "asyncio", "xmlrpc", "webbrowser", "subprocess"}
        sources = [ROOT / "testset.py", *(ROOT / "testset_tools").glob("*.py")]
        self.assertGreater(len(sources), 5)
        for path in sources:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                    [node.module] if isinstance(node, ast.ImportFrom) and not node.level else []
                for name in names:
                    top = name.split(".")[0]
                    self.assertTrue(top == "testset_tools" or top in sys.stdlib_module_names, (path.name, top))
                    self.assertNotIn(top, network, path.name)


if __name__ == "__main__":
    unittest.main()
