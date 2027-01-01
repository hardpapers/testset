/* One's own work on the public pages: kept by this browser, one record for each paper, for all versions of the site.
   Used by the correction page and by "My work". Nothing here sends anything.
   {by, waiting, state}; state = {done: {answer: record}, own: {"paper/kind": [record]}, lists, before: {answer: record}, sittings, ...}
   A record knows the revision of the answer it speaks of (rev), and whether it was sent (sent: {at, issue}). */
const WORK = (() => {
  const PRE = "hardpapers-work/1/", FORMAT = "testset-reading/1", PLACE = "@place";
  const fresh = () => ({ program: null, sittings: [], done: {}, own: {}, lists: {}, passed: {}, before: {}, seen: {}, open: null, savedAt: null, changed: 0 });
  const paperOf = id => id.split("-")[0], bare = id => id.replace(PLACE, "");
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  const counted = s => [...Object.values(s.done), ...Object.values(s.own).flat()].filter(Boolean);
  /* How many answers: the place of a table and its cells are one answer of the data, said in two steps. */
  const number = (s, ok = () => true) => new Set(Object.entries(s.done).filter(([, r]) => r && ok(r)).map(([id]) => bare(id))).size + Object.values(s.own).flat().filter(r => r && ok(r)).length;
  const unsent = s => number(s, r => !r.sent);
  const load = paper => { try { const x = JSON.parse(localStorage.getItem(PRE + paper)); return x && x.state ? { ...fresh(), ...x.state } : null; } catch { return null; } };
  const save = (paper, state, by = "") => { localStorage.setItem(PRE + paper, JSON.stringify({ by, waiting: unsent(state), state })); dispatchEvent(new Event("mywork")); };  // the number in the bar follows
  const papers = () => { const out = []; try { for (let i = 0; i < localStorage.length; i++) if (localStorage.key(i).startsWith(PRE)) out.push(localStorage.key(i).slice(PRE.length)); } catch { /* this browser keeps nothing */ } return out.sort(); };

  /* The lines of the saved file. only: just what was not sent yet, with the own answers it points to (again: true: they were sent before). timing: how long one read; the public pages leave it out. */
  function lines(s, head, { only = false, practice = () => false, who, tool = {}, timing = true } = {}) {
    const untimed = ({ seconds, ...r }) => timing ? { seconds, ...r } : r, out = [head], about = id => id.endsWith(PLACE) ? { about: "place" } : {}, wanted = r => r && (!only || !r.sent), pr = p => practice(p) ? { practice: true } : {};
    if (timing) for (const { start, end, last, guessed, idle, sent } of s.sittings) if (!idle && !(only && sent)) out.push({ type: "sitting", start, end: end || last || start, ...(guessed || !end ? { guessed: true } : {}) });
    const pointed = new Set(), point = c => { for (const t of [...(c && c.to || []), c && c.caption]) if (/^own:/.test(t || "")) pointed.add(t); };
    if (only) { for (const r of Object.values(s.done)) if (wanted(r)) point(r.content); for (let n = -1; n < pointed.size;) { n = pointed.size; for (const [key, l] of Object.entries(s.own)) l.forEach((a, i) => { if (a && (wanted(a) || pointed.has(`own:${key.split("/")[1]}:${i + 1}`))) point(a.content); }); } }
    for (const [key, l] of Object.entries(s.own)) {
      const [paper, kind] = key.split("/"), base = { paper, of: kind === "table-place" ? "table" : kind, ...(kind === "table-place" ? { about: "place" } : {}), ...pr(paper) };
      l.forEach((a, i) => { if (!a) return; const again = only && a.sent && pointed.has(`own:${kind}:${i + 1}`); if (!wanted(a) && !again) return; const { marks, later, sent, ...rest } = a; out.push({ type: "answer", ...base, n: i + 1, saw: a.saw || (later ? "draft" : "nothing"), ...(later ? { later } : {}), ...untimed(rest), ...(again ? { again: true } : {}), ...(!only && sent ? { sent } : {}) }); });
    }
    for (const [id, d] of Object.entries(s.done)) {
      if (!wanted(d)) continue;
      out.push({ type: "vote", item: bare(id), ...about(id), rev: d.rev, vote: d.vote, who, ...tool, saw: "draft", at: d.at, ...(timing ? { seconds: d.seconds || 0 } : {}), ...(d.together ? { together: d.together } : {}), ...pr(paperOf(id)), ...(d.remark ? { remark: d.remark } : {}), ...(!only && d.sent ? { sent: d.sent } : {}) });
      if (d.vote === "wrong") out.push({ type: "correction", item: bare(id), ...about(id), rev: d.rev + 1, ...(d.verdict ? { verdict: d.verdict } : { content: d.content }), ...(d.regions ? { regions: d.regions } : {}), ...pr(paperOf(id)) });
    }
    for (const [key, l] of Object.entries(s.lists)) { if (!l || only && l.sent) continue; const [paper, kind] = key.split("/"), { sent, ...rest } = l; out.push({ type: "list", paper, of: kind === "table-place" ? "table" : kind, ...(kind === "table-place" ? { about: "place" } : {}), ...pr(paper), ...untimed(rest), ...(!only && sent ? { sent } : {}) }); }
    return out;
  }

  /* Reads a saved file or the text of an issue. Only our own lines are read, field by field; everything else is left where it is. */
  function read(text) {
    const out = { head: null, sittings: [], papers: {} }, str = v => typeof v === "string", num = v => Number.isInteger(v) && v >= 0;
    const ID = /^[a-z]{2,8}\d{2,5}-[a-z]{2,5}-\d{3,5}$/, PAPER = /^[a-z]{2,8}\d{2,5}$/, KIND = /^[a-z-]{2,20}$/, of = p => out.papers[p] ||= { done: {}, own: {}, lists: {} };
    const clean = (r, keys) => Object.fromEntries(keys.filter(k => r[k] !== undefined).map(k => [k, r[k]])), boxes = v => Array.isArray(v) && v.every(b => Array.isArray(b) && b.length === 5 && b.every(Number.isFinite)) ? { regions: v } : {};
    for (const row of text.split("\n")) {
      let r; try { if (row.trim()[0] !== "{") continue; r = JSON.parse(row); } catch { continue; }
      if (r.format === FORMAT) { if (!out.head) out.head = r; continue; }
      if (!out.head || !r || typeof r !== "object") continue;
      const place = r.about === "place" ? PLACE : "", kind = place ? "table-place" : r.of, sent = r.sent && typeof r.sent === "object" ? { sent: clean(r.sent, ["at", "issue"]) } : {};
      if (r.type === "sitting" && str(r.start)) out.sittings.push(clean(r, ["start", "end", "guessed"]));
      else if (r.type === "vote" && ID.test(r.item) && num(r.rev) && ["same", "wrong", "cannot tell"].includes(r.vote)) of(paperOf(r.item)).done[r.item + place] = { ...clean(r, ["vote", "rev", "at", "seconds", "together", "remark"]), ...sent };
      else if (r.type === "correction" && ID.test(r.item)) { const d = of(paperOf(r.item)).done[r.item + place]; if (d && d.vote === "wrong") Object.assign(d, r.verdict === "none" ? { verdict: "none" } : r.content && typeof r.content === "object" ? { content: r.content } : {}, boxes(r.regions)); }
      else if (r.type === "answer" && PAPER.test(r.paper) && KIND.test(kind) && num(r.n) && r.n && r.n < 2000 && r.content && typeof r.content === "object") (of(r.paper).own[r.paper + "/" + kind] ||= [])[r.n - 1] = { ...clean(r, ["content", "verdict", "later", "saw", "ref", "remark", "at", "seconds"]), ...boxes(r.regions), ...sent };
      else if (r.type === "list" && PAPER.test(r.paper) && KIND.test(kind)) of(r.paper).lists[r.paper + "/" + kind] = { ...clean(r, ["vote", "saw", "at", "seconds", "early", "item", "rev", "seen"]), ...sent };
    }
    for (const p of Object.values(out.papers)) for (const [id, d] of Object.entries(p.done)) if (d.vote === "wrong" && !d.verdict && !d.content) delete p.done[id];
    return out;
  }

  /* Adds what was read to what is here. What is here stays, unless it is the same; nothing is ever lost. sent: these lines came from an issue. */
  function merge(s, part, sent = null) {
    const n = { added: 0, kept: 0 }, map = {}, core = r => [r.vote, r.verdict, r.content, r.rev], mark = r => sent && !r.sent ? { ...r, sent } : r, point = c => c && { ...c, ...(c.to ? { to: c.to.map(t => map[t] || t) } : {}), ...(c.caption ? { caption: map[c.caption] || c.caption } : {}) };
    const news = [];
    for (const [key, l] of Object.entries(part.own)) { const kind = key.split("/")[1], mine = s.own[key] ||= [], free = new Set(mine.keys()), twin = new Map();
      // two equal marks on a page are two: one that is here stands for one that comes, the same place first, and never one that came just now
      const pair = fits => l.forEach((a, i) => { if (!a || twin.has(i)) return; for (const at of free) if (mine[at] && same({ ...mine[at].content, to: 0 }, { ...a.content, to: 0 }) && fits(mine[at].regions, a.regions)) { twin.set(i, at); free.delete(at); return; } });
      pair(same); pair((x, y) => !x || !y);
      l.forEach((a, i) => { if (!a) return; const at = twin.get(i) ?? -1; if (at >= 0) { map[`own:${kind}:${i + 1}`] = `own:${kind}:${at + 1}`; if (!mine[at].sent && (sent || a.sent)) mine[at].sent = sent || a.sent; } else { mine.push(mark(a)); news.push(mine.at(-1)); map[`own:${kind}:${i + 1}`] = `own:${kind}:${mine.length}`; n.added++; } }); }
    for (const a of news) a.content = point(a.content);
    for (const [id, d] of Object.entries(part.done)) {
      const r = mark(d.content ? { ...d, content: point(d.content) } : d), here = s.done[id], old = s.before[id];
      if (here) { if (same(core(here), core(r))) { if (r.sent && !here.sent) here.sent = r.sent; } else n.kept++; } else if (!old || (old.rev || 0) < r.rev) { s.done[id] = r; n.added++; }
    }
    for (const [key, l] of Object.entries(part.lists)) if (!s.lists[key]) s.lists[key] = mark(l);
    return n;
  }
  /* After "it is sent": everything here belongs to that issue. */
  function markSent(s, sent) { for (const r of [...counted(s), ...Object.values(s.lists), ...s.sittings]) if (r && !r.sent) r.sent = sent; }
  return { PRE, FORMAT, PLACE, fresh, paperOf, bare, counted, number, unsent, load, save, papers, lines, read, merge, markSent };
})();
if (typeof module !== "undefined") module.exports = WORK;
