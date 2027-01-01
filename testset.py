#!/usr/bin/env python3
"""One command for the test set: check files, make baselines, score, compare. Standard library only, no network.

  python3 testset.py check --answers answers.jsonl --votes votes.jsonl --library-a a.jsonl --library-b b.jsonl
  python3 testset.py check --output my-A.jsonl --answers answers.jsonl
  python3 testset.py check --cases cases.jsonl
  python3 testset.py score --answers answers.jsonl --to card/ my-A.jsonl my-B.jsonl my-C.jsonl
  python3 testset.py compare --answers answers.jsonl --before old-A.jsonl --after new-A.jsonl
  python3 testset.py convert --answers second.jsonl --to new/ second-A.jsonl
  python3 testset.py take-in --answers answers.jsonl --votes votes.jsonl --to new/ reading-R1.jsonl reading-R2.jsonl
  python3 testset.py baseline nearest-title --run A --answers answers.jsonl --library library-a.jsonl --to out.jsonl
"""
import argparse
import hashlib
import errno
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from testset_tools import ai, baselines, card, cases, challenge, changes, compare, convert, faults as wrong, files, reading, score  # noqa: E402
from testset_tools.status import THE_TEST_SET


def stop(problems):
    show("\n".join(problems), sys.stderr)
    sys.exit(2)


def show(text, stream=None):
    """Print. If nobody reads any more (`| head`), go on in silence: the exit code still says what was found."""
    try:
        print(text, flush=True, file=stream or sys.stdout)
    except OSError as e:
        if e.errno not in (errno.EPIPE, errno.EINVAL):
            raise
        os.dup2(os.open(os.devnull, os.O_WRONLY), (stream or sys.stdout).fileno())


def save(path, text):
    data = text.encode("utf-8")  # before the file is opened, so that a fault leaves the old file as it was
    Path(path).write_bytes(data)


def read_all(answers_path, output_paths, edition=None):
    """The answers and the outputs, once their form and sense are right; else say what is wrong and stop."""
    problems = well_formed(answers_path, "answers") + [x for p in output_paths for x in well_formed(p, "output")]
    if problems:
        stop(problems)
    lines = files.read_lines(answers_path)
    problems = files.problems_in_answers(lines)
    if problems:
        stop(problems)
    answers = files.make_answers(lines)
    problems = [f"{p}: {x}" for p in output_paths for x in files.problems_in_output(files.read_lines(p), answers, edition)]
    if problems:
        stop(problems)
    return answers, [files.read_output(p) for p in output_paths]


def fingerprint(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def well_formed(path, name):
    problems = files.check_lines(path, name)
    return [f"{path}: {p}" for p in problems]


def check(args):
    if args.cases:
        if args.answers or args.votes or args.output or args.library_a or args.library_b:
            stop(["--cases is checked alone"])
        found, count = cases.check(args.cases)
        show("\n".join([*found, f"{len(found)} problems. Correct them and run the check again" if found else f"{count} cases, no problem found"]))
        return 1 if found else 0
    if args.tools:
        if args.answers or args.votes or args.output or args.library_a or args.library_b:
            stop(["--tools is checked alone"])
        found, count = files.check_tools(args.tools)
        show("\n".join([*found, f"{len(found)} problems" if found else f"{count} tools, no problem found"]))
        return 1 if found else 0
    named = [(args.answers, "answers"), (args.votes, "votes"), (args.output, "output"), (args.library_a, "library"), (args.library_b, "library")]
    given = [(p, n) for p, n in named if p]
    if not given:
        stop(["nothing to check: give --cases, --tools, or --answers, --votes, --library-a and --library-b, or --output"])
    found = [x for p, n in given for x in well_formed(p, n)]
    if not found:
        lines = files.read_lines(args.answers) if args.answers else None
        if args.output:
            wrong = files.problems_in_answers(lines) if lines else []
            if wrong:
                stop([f"{args.answers}: {x}" for x in wrong])
            found += files.problems_in_output(files.read_lines(args.output), files.make_answers(lines) if lines else None)
        elif lines:
            votes = files.read_lines(args.votes) if args.votes else None
            both = {"A": files.read_library(args.library_a), "B": files.read_library(args.library_b)} if args.library_a and args.library_b else None
            found += files.problems_in_answers(lines, votes, both)
    show("\n".join([*found, f"{len(found)} problems" if found else "no problem found"]))
    return 1 if found else 0


def make_baseline(args):
    answers, _ = read_all(args.answers, [])
    problems = well_formed(args.library, "library") if args.library else []
    if problems:
        stop(problems)
    if args.which == "perfect":
        out = baselines.perfect(answers, args.run)
    elif args.which == "nothing":
        out = baselines.nothing(answers, args.run)
    else:
        if not args.library:
            stop(["nearest-title needs --library"])
        out = baselines.nearest_title(answers, args.run, files.read_library(args.library))
    save(args.to, "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in [out.header, *out.papers.values()]))
    return 0


def make_score(args):
    answers, read = read_all(args.answers, args.outputs, edition=args.output_edition)
    problems, outputs, prints = [], {}, {"answers": fingerprint(args.answers)}
    if args.output_edition not in (None, answers.header["edition"]):
        known = Path(args.answers).resolve().parent / "editions.json"
        problems += files.other_papers(answers, args.output_edition, files.read_json(known.read_text(encoding="utf-8")) if known.exists() else None)
    for path, out in zip(args.outputs, read):
        run = out.header["run"]
        if run in outputs:
            problems.append(f"{path}: a second output for run {run}")
        outputs[run] = out
        prints[f"output {run}"] = fingerprint(path)
    first = outputs[sorted(outputs)[0]].header
    for run, out in outputs.items():
        problems += [f"run {run}: {k} differs from the other outputs" for k in ("program", "version", "mode", "features") if out.header[k] != first[k]]
    stated = json.loads(Path(args.info).read_text(encoding="utf-8")) if args.info else {}
    problems += [f"{args.info}: {k!r} is not known" for k in stated if k not in (*dict(card.STATED), "ai")]
    if "ai" in stated:
        problems += [f"{args.info}: ai: {p}" for p in (ai.problems(stated["ai"]) if isinstance(stated["ai"], dict) else ["must be {\"uses\": ..., \"pdf_leaves\": ...}"])]
    if problems:
        stop(problems)
    accept = ("validated",) if not args.count_drafts else score.DRAFTS
    results = {run: score.score(answers, out, accept) for run, out in sorted(outputs.items())}
    tools = Path(args.answers).resolve().parent / "tools.json"  # which tools belong to the makers of this set
    makers = [x["name"] for x in files.read_json(tools.read_text(encoding="utf-8")).get("tools", []) if x.get("test_set")] if tools.exists() else []
    made = card.make(answers, results, outputs, stated, prints, accept, makers)
    faults = ["run\tpaper\trow\tfault\tanswer\tgiven", *("\t".join([run, *map(str, f)]) for run, x in results.items() for f in x.faults)]
    texts = {"card.json": json.dumps(made, ensure_ascii=False, indent=1) + "\n", "card.md": card.markdown(made), "card.html": card.web_page(made), "faults.tsv": "\n".join(faults) + "\n",
             "faults.json": json.dumps(wrong.make(answers, results, outputs, prints), ensure_ascii=False, indent=1) + "\n"}
    to = Path(args.to)
    to.mkdir(parents=True, exist_ok=True)
    for name, text in texts.items():  # only when all are made
        save(to / name, text)
    show(f"written: {to / 'card.html'}, card.md, card.json, faults.tsv, faults.json")
    return 0


def make_compare(args):
    """Exit code 0: nothing lost; 1: something lost; 2: the files cannot be compared."""
    answers, (old, new) = read_all(args.answers, [args.before, args.after])
    problems = []
    if old.header["program"] != new.header["program"]:
        problems.append("both outputs must be of the same program: this is for authors to guard their own work")
    problems += [f"the two outputs differ in {k}" for k in ("run", "mode") if old.header[k] != new.header[k]]
    if problems:
        stop(problems)
    result = compare.compare(answers, old, new)
    if args.to:
        save(args.to, json.dumps(result, ensure_ascii=False, indent=1) + "\n")
    show(compare.text(result, old.header, new.header).rstrip("\n"))
    return 1 if result["lost"] or result["new_faults"] else 0


def make_convert(args):
    """Exit code 0: written and checked; 1: written, but the check finds something; 2: not written."""
    old = files.read_lines(args.answers)
    if not old or old[0].get("format") != "testset-answers/1" or "type" in old[0]:
        stop([f"{args.answers}: this is not an answer file of the second draft (its header has no `type`)"])
    new, papers, ids, lost = convert.answers(old, args.date)
    made, said = {"answers.jsonl": new}, [("answers", lost)]
    pages = {x["id"]: x["pages"] for x in new if x["type"] == "paper"}
    for path in args.outputs:
        name = Path(path).name
        if name in (*made, "ids.tsv"):
            stop([f"{path}: a second file with the name {name}"])
        made[name], lost = convert.output(files.read_lines(path), papers, pages, new[0]["edition"])
        said.append((name, lost))
    to = Path(args.to)
    there = [n for n in (*made, "ids.tsv") if (to / n).exists()]
    if there:
        stop([f"{to}: {', '.join(there)} would be written over; give an empty folder"])
    to.mkdir(parents=True, exist_ok=True)
    for name, lines in made.items():
        save(to / name, "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines))
    save(to / "ids.tsv", "".join(f"{a}\t{b}\n" for a, b in [*papers.items(), *ids.items()]))
    words = [f"{name}: {n} x {what}" for name, lost in said for what, n in sorted(lost.items()) if n]
    found = [x for name in made for x in well_formed(to / name, "answers" if name == "answers.jsonl" else "output")]
    if not found:
        found = files.problems_in_answers(new) + [f"{n}: {x}" for n in made if n != "answers.jsonl" for x in files.problems_in_output(made[n], files.make_answers(new))]
    show("\n".join([f"written: {', '.join(made)} and ids.tsv (old name, new name) in {to}", *words, *found, f"{len(found)} problems" if found else "no problem found"]))
    return 1 if found else 0


def take_in(args):
    lines = files.read_lines(args.answers)
    votes = files.read_lines(args.votes) if args.votes and os.path.exists(args.votes) else []
    taking = reading.Taking(lines, votes, files.read_lines(args.planted) if args.planted else ())
    program = None
    if args.account and args.tools:
        listed = files.read_json(Path(args.tools).read_text(encoding="utf-8"))["tools"]
        program = next((THE_TEST_SET if x.get("test_set") else x["name"] for x in listed if args.account.lower() in [a.lower() for a in x.get("people", [])]), None)
    for path in args.readings:
        try:
            reading_lines = files.read_lines(path)
            if args.who:
                reading_lines = [{**x, "who": args.who} if "who" in x else x for x in reading_lines]
            taking.take(reading_lines, program)
        except reading.Refused as e:
            stop([f"{path}: {e}"])
    new = taking.finish()
    problems = files.problems_in_answers(new, taking.votes)
    if problems:
        stop(["the answers would not be sound:"] + problems)
    os.makedirs(args.to, exist_ok=True)

    def write(name, what):
        save(os.path.join(args.to, name), "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in what))
    write("answers.jsonl", new)
    write("votes.jsonl", taking.votes)
    write("differences.jsonl", taking.differences)
    write("remarks.jsonl", taking.remarks)
    save(os.path.join(args.to, "reasons.json"), json.dumps({k: {**v, **({"issue": args.issue} if args.issue else {})} for k, v in taking.changed.items()}, ensure_ascii=False, indent=1) + "\n")
    if args.planted:
        write("planted.jsonl", taking.planted)
    show(f"{len(taking.votes) - len(votes)} votes taken in, {len(taking.differences)} differences for the third reader, {len(taking.remarks)} remarks")
    for m in reading.minutes(taking.votes[len(votes):], taking.items):
        show(f"  {m['kind']}, saw {m['saw']}: {m['questions']} questions, median {m['median']:g} s, 90 % within {m['ninety']} s, {m['minutes']} min")
    for who in sorted({p["who"] for p in taking.planted}):
        mine = [p for p in taking.planted if p["who"] == who]
        show(f"  {who}: {sum(p['found'] for p in mine)} of {len(mine)} planted mistakes found")
    for t in taking.times:
        show(f"  {t['who']}: sitting {t['start']} to {t['end']}" + (" (end guessed)" if t.get("guessed") else ""))


def list_changes(args):
    old, new = files.read_lines(args.before), files.read_lines(args.after)
    try:
        found = changes.compare(old, new)
    except changes.Unmarked as e:
        show(f"{e}\nAn answer may not change without a new revision.")
        return 1
    show(changes.text(found))
    return 0


def make_credits(args):
    answers, _ = read_all(args.answers, [])
    problems = well_formed(args.contributors, "contributors")
    if problems:
        stop(problems)
    problems = files.problems_in_contributors(files.read_lines(args.contributors))
    if problems:
        stop(problems)
    people = challenge.credits(answers, files.read_lines(args.contributors))
    if args.to:
        save(args.to, json.dumps(people, ensure_ascii=False, indent=1) + "\n")
    show("\n".join(["| Who | Confirmed cases | Waiting | What was hard |", "|---|---|---|---|",
                    *(f"| {x['name']}{' (' + x['program'] + ')' if 'program' in x else ''} | {x['confirmed']} | {x['waiting']} | {', '.join(x['kinds'])} |" for x in people)]))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("check", help="check the form and the sense of a file")
    for name in ("cases", "tools", "answers", "votes", "output", "library-a", "library-b"):
        p.add_argument("--" + name)
    p.set_defaults(do=check)
    p = sub.add_parser("baseline", help="write the output of a baseline")
    p.add_argument("which", choices=["perfect", "nothing", "nearest-title"])
    p.add_argument("--run", choices=["A", "B", "C1", "C2"], required=True)
    p.add_argument("--answers", required=True)
    p.add_argument("--library")
    p.add_argument("--to", required=True)
    p.set_defaults(do=make_baseline)
    p = sub.add_parser("score", help="score up to three runs of one program and write the card")
    p.add_argument("outputs", nargs="+")
    p.add_argument("--answers", required=True)
    p.add_argument("--info", help="what the author states, as JSON; see docs/scoring.md")
    p.add_argument("--count-drafts", action="store_true", help="count items that are not validated too; the card then says PROVISIONAL")
    p.add_argument("--output-edition", metavar="EDITION", help="the output was made with this earlier edition, refused if the PDF of a paper is another file today; the card then says so")
    p.add_argument("--to", required=True)
    p.set_defaults(do=make_score)
    p = sub.add_parser("compare", help="name what one program had right before and has wrong now; exit code 1 if there is any")
    p.add_argument("--answers", required=True)
    p.add_argument("--before", required=True)
    p.add_argument("--after", required=True)
    p.add_argument("--to", help="write the result as JSON too")
    p.set_defaults(do=make_compare)
    p = sub.add_parser("take-in", help="take in files saved by the reading page: votes, corrections, differences; see docs/reading-page.md")
    p.add_argument("readings", nargs="+")
    p.add_argument("--answers", required=True)
    p.add_argument("--votes", help="the votes so far, if there are any")
    p.add_argument("--who", help="the number of this contributor, in place of the one in the file")
    p.add_argument("--issue", type=int, help="number of the issue in which the file came")
    p.add_argument("--account", help="GitHub account that wrote the issue; with --tools it says whether this person works on a listed tool")
    p.add_argument("--tools", help="the list of tools, data/tools.json")
    p.add_argument("--planted", help="the key of the planted mistakes, written when the pages were built")
    p.add_argument("--to", required=True, help="folder for the new files; nothing is overwritten outside it")
    p.set_defaults(do=take_in)

    p = sub.add_parser("changes", help="which answers differ between two versions of the data; exit code 1 if one changed without a new revision")
    p.add_argument("--before", required=True)
    p.add_argument("--after", required=True)
    p.set_defaults(do=list_changes)
    p = sub.add_parser("credits", help="the list of people who gave cases, with what they gave; no result of any program")
    p.add_argument("--answers", required=True)
    p.add_argument("--contributors", required=True)
    p.add_argument("--to", help="write the list as JSON too")
    p.set_defaults(do=make_credits)
    p = sub.add_parser("convert", help="turn files of the second draft (December 2026) into this format; see docs/convert.md")
    p.add_argument("outputs", nargs="*", help="outputs of a program for those answers")
    p.add_argument("--answers", required=True)
    p.add_argument("--date", default=time.strftime("%Y-%m-%d"), help="date of the edition; today if left out")
    p.add_argument("--to", required=True, help="folder for the new files")
    p.set_defaults(do=make_convert)
    args = parser.parse_args()
    return args.do(args)


def safely():
    """Any failure ends with 2: a crash must not look like something lost."""
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        return main()
    except Exception as e:
        stop([f"stopped, nothing was judged: {type(e).__name__}: {e}"])


if __name__ == "__main__":
    sys.exit(safely())
