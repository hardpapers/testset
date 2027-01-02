/* One list for the whole paper, one card for each thing: a figure with its picture, captions and mentions; a reference with its citations; the structure as a tree; the paper itself as one table.
   Used by the page that shows a paper and by the page that checks it. Nothing here knows who looks or what was answered.
   CARDS.things([{type, items: [{id, content, marks}]}])
       no page needed. content: the fields of an answer, with "texts" for a caption printed in two languages; marks: its frames [[page, x0, y0, x1, y1], ...] in the picture's own units; names: of a mention, the kind of thing it names outside the paper; optional: right with or without it.
       gives [{part, page, name, parts: [{id, role, item}], mentions: [{id, role, item, first}], ids}]. Each answer is in "ids" of exactly one thing.
   CARDS.draw(box, things, {part, picture, open, go, state, more, foot, groupFoot, opened, roles, empty, fields})
       picture(page): {w, h, src, words}; open(id): a piece was clicked; go(id): show its place; state(id): "", "ok", "fixed", "mine", "unsure", "none"
       more(id): an element to put in place of that piece, or null; foot(thing), groupFoot(page, things, last): elements below, or null; opened: Set of the groups that stand open ("Notes"); fields: {title: "Title", ...} the names of the fields of the title page, from testset_tools/about.py
       back(id): what a click on the sign of a checked one does, or null
       flat: true: figures, tables and equations of all pages in one grid, no heading for each page
       tools(ids, thing, piece or null): small signs at the right end of a card's first line and of each piece, or null; missing(part): an element at the foot, or null
   Each answer has exactly one element with data-id. */
if (typeof T === "undefined" && typeof require !== "undefined") globalThis.T = require("./say.js"); // for the tests, without a page
const CARDS = (() => {
  const TABLE = /^(table|tab\.|表)/i, EQ = /^(eqs?\b|equations?|式|方程|公式|\(\d+\)$)/i, FREE = many => many ? T("A tool may list these or not: neither counts as a fault.") : T("A tool may list this or not: neither counts as a fault.");
  /* The name of a figure, a table, an equation with its printed number. Another kind than these keeps the word of the answer. */
  const KINDS = { figure: l => l ? T("Figure {1}", l) : T("Figure"), scheme: l => l ? T("Scheme {1}", l) : T("Scheme"), chart: l => l ? T("Chart {1}", l) : T("Chart"), table: l => l ? T("Table {1}", l) : T("Table") }, plateName = (kind, label) => (KINDS[kind || "figure"] || (l => `${cap(kind)} ${l}`.trim()))(label || "");
  const GROUP = { Notes: T("Notes"), "Page numbers": T("Page numbers") }; // the keys stay as they are, in "opened" and "group"
  const cap = t => t ? t[0].toUpperCase() + t.slice(1) : t, tight = t => String(t || "").replace(/\s+/g, "");
  function things(kinds) {
    const of = t => (kinds.find(k => k.type === t) || { items: [] }).items, out = [], at = new Map(), used = new Set();
    const add = (part, page, name, parts, more = {}) => { const t = { part, page: page || 1, name, parts: parts.filter(p => p.item).map(p => ({ id: p.item.id, ...p })), mentions: [], ...more }; for (const p of t.parts) { used.add(p.id); at.set(p.id.replace("@place", ""), t); } out.push(t); return t; };
    const caps = new Map(of("caption").map(c => [c.id, c])), cells = new Map(of("table").map(x => [x.id, x]));
    const pageOf = i => i.content.page || (i.marks && i.marks[0] || [])[0], takeCap = i => { const c = caps.get(i.content.caption); return c && !used.has(c.id) ? c : null; };
    const meta = of("metadata"), people = of("author"), places = of("affiliation");
    if (meta.length + people.length + places.length) add("paper", 1, T("About the paper"), [...meta.map(item => ({ role: "metadata", item })), ...people.map(item => ({ role: "author", item })), ...places.map(item => ({ role: "affiliation", item }))]);
    for (const f of of("figure")) { const c = caps.get(f.content.caption); add("figures", pageOf(f), plateName(f.content.kind, f.content.label || c && c.content.label), [{ role: "picture", item: f }, { role: "caption", item: takeCap(f) }]); }
    for (const f of of("table-place")) { const c = caps.get(f.content.caption); add("tables", pageOf(f), plateName("table", c && c.content.label), [{ role: "picture", item: f }, { role: "caption", item: takeCap(f) }, { role: "cells", item: cells.get(f.id.replace("@place", "")) }]); }
    for (const x of cells.values()) if (!used.has(x.id)) { const c = caps.get(x.content.caption); add("tables", pageOf(x), plateName("table", c && c.content.label), [{ role: "caption", item: takeCap(x) }, { role: "cells", item: x }]); }
    for (const c of caps.values()) if (!used.has(c.id)) add(c.content.kind === "table" ? "tables" : "figures", pageOf(c), plateName(c.content.kind, c.content.label), [{ role: "caption", item: c }]);
    for (const e of of("equation")) add("equations", pageOf(e), e.content.label ? T("Equation ({1})", e.content.label) : T("Equation without number"), [{ role: "picture", item: e }]);
    const first = meta.find(m => m.content.field === "title"), title = first ? first.content.value : (meta[0] || { content: {} }).content.title;
    for (const h of of("heading")) add("structure", pageOf(h), h.content.title, [{ role: "heading", item: h }], { level: Number(h.content.level) || 1, label: h.content.label, title: !!title && tight(h.content.title) === tight(title) });
    for (const n of of("note")) add("structure", pageOf(n), n.content.mark || "", [{ role: "note", item: n }], { group: "Notes" });
    for (const n of of("pagelabel")) add("structure", pageOf(n), n.content.label || T("No number"), [{ role: "pagelabel", item: n }], { group: "Page numbers" });
    for (const r of of("ref")) add("references", pageOf(r), r.content.label || "", [{ role: "text", item: r }]);
    const join = (m, role, lost) => {
      const to = [...new Set((m.content.to || []).map(i => at.get(i)).filter(Boolean))], one = (t, first) => t.mentions.push({ id: m.id, role, item: m, first });
      if (to.length) return to.forEach((t, i) => one(t, !i));
      const part = lost(m); let g = out.find(t => t.part === part && t.lost); if (!g) { g = { part, lost: true, page: 1e6, name: "", parts: [], mentions: [] }; out.push(g); } one(g, true);
    };
    for (const l of of("link")) join(l, "mention", m => m.names ? { table: "tables", equation: "equations", heading: "structure", section: "structure", note: "structure" }[m.names] || "figures" : TABLE.test(m.content.text) ? "tables" : EQ.test(m.content.text) ? "equations" : "figures");
    for (const c of of("citation")) join(c, "citation", () => "references");
    for (const t of out) t.ids = [...t.parts.map(p => p.id), ...t.mentions.filter(m => m.first).map(m => m.id)];
    return out.map((t, i) => [t, i]).sort((a, b) => a[0].page - b[0].page || a[1] - b[1]).map(x => x[0]);
  }
  /* The mentions one sees: all of them. Nothing stands behind a click. */
  const PLATE = ["figures", "tables", "equations"], seen = t => t.mentions;
  const key = t => t.lost ? "lost" : t.parts[0].id;

  const html = (tag, props = {}, ...kids) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(props)) if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else if (v != null && v !== false) e.setAttribute(k, v === true ? "" : v); e.append(...kids.flat().filter(x => x != null && x !== false && x !== "")); return e; };
  const svg = d => { const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), p = document.createElementNS("http://www.w3.org/2000/svg", "path"); s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("class", "ci"); s.setAttribute("aria-hidden", "true"); p.setAttribute("d", d); s.append(p); return s; };
  const D = { tick: "M4.500 12.500l5 5L19.500 7", pen: "M4 20l1-4.500L16 4.500l3.500 3.500-11 11z", doubt: "M8.500 9a3.500 3.500 0 1 1 5 3.200c-1 .6-1.500 1.200-1.500 2.300M12 18.500v.2", cross: "M6 6l12 12M18 6L6 18", fun: "M4 5h16l-6.500 7.500V19l-3 1.500v-8z", find: "M10.500 4a6.500 6.500 0 1 0 0 13 6.500 6.500 0 0 0 0-13M15.300 15.300L21 21" };
  const SIGN = { ok: ["tick", T("Right")], mine: ["tick", T("Added by you")], fixed: ["pen", T("Corrected")], unsure: ["doubt", T("Cannot tell")], none: ["cross", T("Taken away")] };
  /* A piece of a page, cut out of its picture. */
  function crop(o, marks, pad = 3) {
    const m = marks && marks[0], p = m && o.picture(m[0]); if (!p || !p.src) return null; const g = marks.filter(b => b[0] === m[0]);
    const x0 = Math.max(0, Math.min(...g.map(b => b[1])) - pad), y0 = Math.max(0, Math.min(...g.map(b => b[2])) - pad), x1 = Math.min(p.w, Math.max(...g.map(b => b[3])) + pad), y1 = Math.min(p.h, Math.max(...g.map(b => b[4])) + pad), w = x1 - x0, h = y1 - y0;
    return html("span", { class: "crop", style: `aspect-ratio:${w.toFixed(1)}/${h.toFixed(1)};--r:${(w / h).toFixed(4)};--w:${w.toFixed(0)}` }, html("img", { src: p.src, alt: "", draggable: "false", decoding: "sync", style: `width:${100 * p.w / w}%;left:${-100 * x0 / w}%;top:${-100 * y0 / h}%` }));
  }
  /* The words of a mention in their line: a few before, a few after. A Chinese sign is as wide as two letters. */
  const wide = c => /[\u2e80-\uffef]/.test(c) ? 2 : 1, close = (s, n, end) => { const l = [...(end ? [...s].reverse() : s)]; let w = 0, i = 0; while (i < l.length && (w += wide(l[i])) <= n) i++; const k = l.slice(0, i), sp = i < l.length ? k.lastIndexOf(" ") : -1, out = sp > i * .6 ? k.slice(0, sp) : k; return (end ? out.reverse() : out).join("").trim(); };
  function context(o, m, n = 5, left = 20, right = 32) {
    const b = m.item.marks && m.item.marks[0], p = b && o.picture(b[0]), t = m.item.content.text || ""; if (!p || !p.words) return ["", t, ""];
    const inside = w => { const x = (w[0] + w[2]) / 2, y = (w[1] + w[3]) / 2; return m.item.marks.some(q => q[0] === b[0] && x > q[1] - 1 && x < q[3] + 1 && y > q[2] - 2 && y < q[4] + 2); };
    let first = p.words.findIndex(inside), last = first; if (first < 0) { let best = 1e9; p.words.forEach((w, i) => { const d = Math.abs((w[1] + w[3] - b[2] - b[4]) / 2) * 3 + Math.max(0, w[0] - b[3], b[1] - w[2]); if (d < best) { best = d; first = last = i; } }); if (best > 40) return ["", t, ""]; } else while (last + 1 < p.words.length && inside(p.words[last + 1])) last++;
    const some = (a, z) => p.words.slice(Math.max(0, a), z).map(w => w[4]).join(" ");
    if (!some(first, last + 1).includes(t)) for (let k = 1; k < 6; k++) if (some(first, last + 1 + k).includes(t)) { last += k; break; } // the frame ends with the line, the words go on in the next one
    const here = some(first, last + 1), before = some(first - n, first), after = some(last + 1, last + 1 + n);
    /* the same sign may stand twice in a word ("1902.1"): the one at the place of the frame */
    const w0 = p.words[first], w1 = p.words[last], share = first === last ? (b[1] - w0[0]) / (w1[2] - w0[0] || 1) * here.length : 0, all = []; for (let i = here.indexOf(t); t && i >= 0; i = here.indexOf(t, i + 1)) all.push(i);
    const at = all.length ? all.reduce((x, y) => Math.abs(y - share) < Math.abs(x - share) ? y : x) : -1, a = (before + " " + (at < 0 ? "" : here.slice(0, at))).trimStart(), z = ((at < 0 ? "" : here.slice(at + t.length)) + " " + after).trimEnd(), a1 = close(a, left, true), z1 = close(z, right);
    return [a1 ? "… " + a1 + (/\s$/.test(a) ? " " : "") : "", at < 0 && here.length < 90 ? here : t, z1 ? (/^\s/.test(z) ? " " : "") + z1 + " …" : ""];
  }
  /* The words around a place, in a small window under the mentions of the card it was pointed at in; above them where there is no room. */
  let note = null, noteOf = null;
  const hush = () => { if (note) note.hidden = true; if (noteOf) noteOf.removeAttribute("aria-describedby"); noteOf = null; };
  function tell(e, part, [a, b, z], optional) {
    if (!note) { note = html("div", { class: "saying", id: "saying", role: "tooltip", hidden: true }); document.body.append(note); addEventListener("scroll", hush, true); addEventListener("keydown", x => { if (x.key === "Escape") hush(); }); }
    hush(); note.className = "saying k-" + part; note.replaceChildren(a, html("b", {}, b), z, ...(optional ? [html("span", { class: "soft" }, FREE(false))] : [])); note.hidden = false; noteOf = e; e.setAttribute("aria-describedby", "saying");
    const c = e.closest(".says").getBoundingClientRect(), l = e.getBoundingClientRect(), w = note.offsetWidth, h = note.offsetHeight;
    note.style.left = Math.max(8, Math.min(l.left - 11, innerWidth - w - 8)) + "px"; note.style.top = (c.bottom + 7 + h <= innerHeight - 8 ? c.bottom + 7 : Math.max(8, c.top - 7 - h)) + "px";
  }
  function draw(box, list, o) {
    hush();
    const PLATES = PLATE.includes(o.part), whose = new Map(list.flatMap(t => [...t.parts, ...t.mentions.filter(m => m.first)].map(p => [p.id, [t, p]])));
    const tools = (ids, t, p) => { const x = o.tools && o.tools(ids, t, p); return x ? html("span", { class: "tools" }, x) : null; };
    const mine = list.filter(t => t.part === o.part), st = id => o.state ? o.state(id) || "" : "", roles = o.roles || (() => true), drawn = new Set();
    const mark = id => { const s = SIGN[st(id)], back = s && o.back && o.back(id), is = s && (s === SIGN.ok ? T("Checked") : s[1]); return back ? html("button", { type: "button", class: "sig " + st(id), title: T("{1}. Click to take it back", is), "aria-label": T("{1}. Take it back", is), onclick: e => { e.stopPropagation(); back(); } }, svg(D[s[0]])) : s ? html("span", { class: "sig " + st(id), role: "img", "aria-label": s[1], title: s[1] }, svg(D[s[0]])) : null; };
    /* One piece that can be said right or wrong: a click opens it. */
    const piece = (id, cls, ...kids) => {
      drawn.add(id); const own = o.more && o.more(id); if (own) return html("div", { class: "opened", "data-id": id }, own);
      const say = e => { if (e.target.closest("button, a, input, summary") && e.target !== e.currentTarget) return; e.preventDefault(); o.open(id); };
      return html("div", { class: `piece ${cls} ${st(id) && "said " + st(id)}`.trim(), "data-id": id, tabindex: "0", role: "button", onclick: say, onkeydown: e => { if (e.key === "Enter" && e.target === e.currentTarget) { e.stopPropagation(); say(e); } }, onpointerenter: () => o.light && o.light(id), onfocus: e => o.light && o.light(id, e.currentTarget.matches(":focus-visible")) }, ...kids, mark(id), /\b(shot|refline|chip)\b/.test(cls) || !whose.has(id) ? null : tools([id], ...whose.get(id)));
    };
    const goTo = (id, text) => html("button", { type: "button", class: "go", title: T("Show it on the page"), onclick: () => o.go(id) }, text);
    const where = m => m.item.content.page || (m.item.marks && m.item.marks[0] || [])[0] || "?";
    const fresh = id => o.news && o.news(id) ? html("span", { class: "fresh" }, T("Changed since you answered: look again")) : null;
    function mentions(t, what, none) {
      if (!roles(t.parts.length && t.part === "references" ? "citation" : "mention")) return [];
      if (!t.mentions.length) return [html("p", { class: "none" }, none)];
      const show = seen(t);
      return [html("div", { class: "ments", role: "group", "aria-label": what === "Cited" ? T("Cited") : T("Mentioned") }, ...show.map(m => { const [a, b, c] = context(o, m), row = [goTo(m.id, what === "Cited" ? T("Cited on page {1}", where(m)) : T("Page {1}", where(m))), html("span", { class: "ctx" }, a, html("b", {}, b), c), fresh(m.id)]; return m.first ? piece(m.id, "ment", ...row) : html("div", { class: "ment also", "data-also": m.id }, ...row); }))];
    }
    function card(t, alone) {
      const times = t.mentions.length, by = r => t.parts.find(p => p.role === r), p = roles("picture") && by("picture"), c = roles("caption") && by("caption"), x = by("text"), all = t.ids.every(id => st(id)), body = html("div", { class: "cbody" }), out = html("article", { class: "thing k-" + t.part + (all ? " past" : "") + (p ? " pict" : ""), "data-thing": key(t) });
      if (t.lost) {
        const name = { references: T("Not joined to a reference"), equations: T("Not joined to an equation"), tables: T("Not joined to a table"), structure: T("Not joined to a heading or a note") }[o.part] || T("Not joined to a figure");
        body.append(html("h3", {}, name), ...t.mentions.map(m => { const n = (/\d+/.exec(m.item.content.text || "") || [""])[0], [a, b, c] = context(o, m); return piece(m.id, "ment", goTo(m.id, T("Page {1}", where(m))), html("span", { class: "ctx" }, a, html("b", {}, b), c, html("span", { class: "why" }, m.item.names ? T("It points outside this paper") : o.part === "references" && n ? T("No reference {1} is printed", n) : T("What it points to is not known"))), fresh(m.id)); }));
        out.append(body); const f = o.foot && o.foot(t, alone); if (f) body.append(f); return out;
      }
      if (p) { const own = o.more && o.more(p.id), k = own ? null : crop(o, p.item.marks); if (own) body.append(piece(p.id, "")); else out.append(piece(p.id, "shot", k || html("span", { class: "none" }, T("No picture")), fresh(p.id))); }
      if (x) body.append(piece(x.id, "refline" + (t.name ? "" : " bare1"), html("b", { class: "num" }, t.name ? /^\w+$/.test(t.name) ? `[${t.name}]` : t.name : ""), html("span", {}, x.item.content.text || "", o.extra && o.extra(x.id), fresh(x.id)), tools(t.ids, t, null))); else body.append(html("h3", {}, t.name, times && roles("mention") ? html("span", { class: "soft" }, " · " + (times === 1 ? T("mentioned once") : times === 2 ? T("mentioned twice") : T("mentioned {1} times", times))) : null));
      if (c) body.append(piece(c.id, "caps", ...[c.item.content.text, ...(c.item.content.texts || []).filter(v => !tight(c.item.content.text).includes(tight(v)) && !tight(v).includes(tight(c.item.content.text)))].map(v => html("div", {}, v)), fresh(c.id))); else if (!by("caption") && (o.part === "figures" || o.part === "tables")) body.append(html("p", { class: "none" }, T("No caption")));
      const cells = by("cells"); if (cells && roles("cells")) { const r = cells.item.content.rows || []; body.append(piece(cells.id, "cells", html("span", { class: "go" }, T("Its cells: {1} rows, {2} columns", r.length, Math.max(0, ...r.map(l => l.length)))), fresh(cells.id))); }
      const low = p && o.part !== "equations" ? html("div", { class: "low" }) : null, last = low || body; if (low) out.classList.add("tall");
      const end = html("div", { class: "endline" }), said = mentions(t, x ? "Cited" : "Mentioned", x ? T("Not cited in the text") : T("Not mentioned in the text")); last.append(...said, end);
      const f = o.foot && o.foot(t, alone); if (f) end.append(f); out.append(body); if (low) out.append(low); return out;
    }
    /* A figure, a table or an equation, all of it in sight: the picture over the whole width, the name and the page, both captions, then every place that mentions it with its printed words. What is being changed has the whole width, below. */
    function plate(t, only) {
      const by = r => t.parts.find(p => p.role === r), p = roles("picture") && by("picture"), c = roles("caption") && by("caption"), cells = roles("cells") && by("cells"), late = [], words = html("div", { class: "words" }), says = html("div", { class: "says" }), signs = html("span", { class: "signs" }), out = html("article", { class: "thing plate k-" + t.part + (t.ids.every(id => st(id)) ? " past" : ""), "data-thing": key(t) });
      const put = (into, e) => { if (e.matches(".opened")) late.push(e); else into.append(e); }, soft = text => html("span", { class: "soft" }, text), n = t.mentions.length;
      if (p) put(out, piece(p.id, "shot", crop(o, p.item.marks) || html("span", { class: "none" }, T("No picture")), fresh(p.id)));
      const alone = t.part === "equations" && !n && roles("mention");
      words.append(html("div", { class: "cline" }, html("div", { class: "cname" }, html("h3", {}, t.name), alone ? soft(T("Not mentioned in the text")) : null), html("span", { class: "cpage" }, T("p. {1}", t.page)), tools(t.ids, t, null)));
      if (c) { const own = c.item.content.text || "", texts = [own, ...(c.item.content.texts || []).filter(v => !tight(own).includes(tight(v)) && !tight(v).includes(tight(own)))]; put(words, piece(c.id, "caps", ...texts.map((v, i) => html("div", { class: i ? "cap soft" : "cap" }, v)), fresh(c.id))); }
      else if (!by("caption") && t.part !== "equations") words.append(html("p", { class: "none" }, T("No caption")));
      if (cells) { const r = cells.item.content.rows || [], wide = Math.max(0, ...r.map(l => l.length)); put(says, piece(cells.id, "cells", soft(r.length === 1 ? wide === 1 ? T("{1} row, {2} column", 1, 1) : T("{1} row, {2} columns", 1, wide) : wide === 1 ? T("{1} rows, {2} column", r.length, 1) : T("{1} rows, {2} columns", r.length, wide)), fresh(cells.id))); }
      if (roles("mention") && !alone) says.append(html("span", { class: "soft many" }, !n ? T("Not mentioned in the text") : n === 1 ? T("{1} mention", n) : T("{1} mentions", n)));
      if (roles("mention")) for (const m of t.mentions) {
        const near = context(o, m, 7, 60, 80), say = [html("span", { class: "soft" }, T("p. {1}", where(m))), html("span", { class: "pw" }, m.item.content.text || near[1])];
        const e = m.first ? piece(m.id, "ment chip", ...say, fresh(m.id)) : html("div", { class: "ment also", "data-also": m.id, tabindex: "0", role: "button", onclick: () => o.go(m.id), onkeydown: x => { if (x.key === "Enter") o.go(m.id); } }, ...say);
        if (!e.matches(".opened")) { const show = () => tell(e, t.part, near, m.item.optional); e.addEventListener("pointerenter", x => { if (x.pointerType !== "touch") show(); }); e.addEventListener("pointerleave", hush); e.addEventListener("focus", () => { if (e.matches(":focus-visible")) show(); }); e.addEventListener("blur", hush); }
        put(says, e); const own = m.first && tools([m.id], t, m); if (own) { own.dataset.also = m.id; signs.append(own); }
      }
      const end = html("div", { class: "endline" }), f = o.foot && o.foot(t, only); if (f) end.append(f); if (says.childNodes.length) words.append(signs.childNodes.length ? html("div", { class: "withsigns" }, says, signs) : says); words.append(end); out.append(words, ...late); return out;
    }
    const heading = t => piece(t.ids[0], `trow h${Math.min(4, t.level)}${t.parts[0].item.optional ? " faint" : ""}`, html("span", { class: "tt" }, t.label ? html("b", {}, t.label + "  ") : "", t.name, t.title && !t.parts[0].item.optional ? html("span", { class: "why" }, T("The title of the paper")) : null, fresh(t.ids[0])), goTo(t.ids[0], T("Page {1}", t.page)));
    const sections = [];
    if (o.part === "structure") {
      const tree = mine.filter(t => !t.group && !t.lost), till = tree.findIndex(t => !t.parts[0].item.optional), front = tree.slice(0, till < 0 ? tree.length : till), line = t => { const h = heading(t); if (t.parts[0].item.optional) h.title = FREE(false); return [h, ...(t.mentions.length ? [html("div", { class: "under" }, ...mentions(t, "Mentioned", ""))] : [])]; }; if (tree.length) sections.push(html("section", { class: "pg tree k-structure", "data-page": tree[0].page }, ...(front.length ? [html("div", { class: "front", title: FREE(front.length > 1) }, html("span", { class: "soft" }, T("Before the first section: a tool may list these or not")), ...front.flatMap(line))] : []), ...tree.slice(front.length).flatMap(line), o.groupFoot && o.groupFoot("headings", tree)));
      for (const name of ["Notes", "Page numbers"]) {
        const l = mine.filter(t => t.group === name); if (!l.length) continue; const done = l.reduce((n, t) => n + t.ids.filter(st).length, 0), sum = l.reduce((n, t) => n + t.ids.length, 0);
        sections.push(html("details", { class: "foldg k-structure", open: o.opened && o.opened.has(name), ontoggle: e => o.fold && o.fold(name, e.currentTarget.open) }, html("summary", {}, GROUP[name], html("span", { class: "soft" }, ` ${l.length}${o.state ? ", " + T("{1} of {2} checked", done, sum) : ""}`)),
          ...l.flatMap(t => [piece(t.ids[0], "trow note", html("b", { class: "num" }, name === "Notes" ? t.name : ""), html("span", { class: "tt" }, name === "Notes" ? t.parts[0].item.content.text || "" : t.parts[0].item.content.label ? `“${t.parts[0].item.content.label}”` : T("No number"), fresh(t.ids[0])), goTo(t.ids[0], T("Page {1}", t.page))), ...(t.mentions.length ? [html("div", { class: "under" }, ...mentions(t, "Mentioned", ""))] : [])]), o.groupFoot && o.groupFoot(name, l)));
      }
      const lost = mine.filter(t => t.lost); sections.push(...lost.map(t => card(t, true)));
    } else if (o.part === "paper") {
      for (const t of mine) {
        const of = r => t.parts.filter(p => p.role === r), all = of("metadata"), m = all.find(x => !x.item.content.field), c = m ? m.item.content : {}, tr = (n, ...v) => html("tr", {}, html("th", { scope: "row" }, n), html("td", {}, ...v)), rows = [];
        const shown = o.person || (v => v && (v.name || [v.given, v.family].filter(Boolean).join(" ")) || ""), places = of("affiliation");
        if (m) { const open = o.more && o.more(m.id), line = [[T("Title"), c.title], [T("Subtitle"), c.subtitle], [T("Journal or book"), [c.container, c.volume && T("volume {1}", c.volume), c.issue && T("issue {1}", c.issue), c.pages && T("pages {1}", c.pages)].filter(Boolean).join(", ")], [T("Year"), c.year], ["DOI", c.doi]].filter(x => x[1]);
          rows.push(html("tr", {}, html("td", { colspan: "2", class: "metatd" }, piece(m.id, "meta", open ? "" : html("dl", {}, ...line.flatMap(([n, v]) => [html("dt", {}, n), html("dd", {}, v)])), fresh(m.id))))); }
        const isOf = x => x.item.content, nameOf = x => T((o.fields || {})[isOf(x).field] || isOf(x).field), small = s => TONGUE !== "de" && /^\p{Lu}\p{Ll}/u.test(s) ? s[0].toLowerCase() + s.slice(1) : s, told = x => isOf(x).value != null, text = v => Array.isArray(v) ? v.join("; ") : String(v ?? "");
        const one = (x, name = null) => piece(x.id, "field", name ? html("span", { class: "soft" }, name + " ") : null, html("span", {}, ...(told(x) ? isOf(x).field === "open_access" ? [`“${text(isOf(x).value)}”`] : [text(isOf(x).value)] : [])), fresh(x.id));
        const fields = all.filter(x => isOf(x).field), beside = x => ["orcid", "email", "corresponding"].includes(isOf(x).field) && isOf(x).author && people1.has(isOf(x).author), people1 = new Set(of("author").map(a => a.id)), plain = fields.filter(x => told(x) && !beside(x)), pick = (...k) => plain.filter(x => k.includes(isOf(x).field)), row = (name, l, named) => { if (l.length) rows.push(tr(name, named ? html("div", { class: "several" }, ...l.map(x => one(x, nameOf(x)))) : l.map(x => one(x)))); };
        row(T("Title"), pick("title", "title_other")); row(T("Journal"), pick("journal", "journal_short")); row(T("Issue"), pick("year", "volume", "issue", "pages"), true); row("DOI", pick("doi"));
        const nextTo = a => fields.filter(x => beside(x) && isOf(x).author === a.id).map(x => piece(x.id, "field beside", html("span", { class: "soft" }, nameOf(x) + " "), isOf(x).field === "orcid" ? text(isOf(x).value) : isOf(x).field === "email" ? T("printed, not copied here") : T("named as such"), fresh(x.id)));
        /* "Yang Liu" alone does not say which word is the family name: who ticks it confirms that too, so it stands beside it. */
        const familyOf = a => { const f = o.family && o.family(a.item.content.name); return f ? html("span", { class: "soft fam" }, T("family name: {1}", f)) : ""; };
        if (of("author").length) rows.push(tr(T("Authors"), ...of("author").flatMap(a => [piece(a.id, "auth", html("span", {}, html("b", {}, shown(a.item.content.name)), a.item.content.corresponding ? html("span", { class: "soft" }, a.item.content.corresponding === true ? " " + T("(contact)") : " " + T("(contact: not certain)")) : "", familyOf(a)), html("span", { class: "soft" }, (a.item.content.to || []).map(i => places.find(x => x.id === i)).filter(Boolean).map(x => `${x.item.content.mark || ""} ${(x.item.content.institutions || [x.item.content.text])[0] || ""}`.trim()).join("; ") || T("No address")), fresh(a.id)), ...nextTo(a)])));
        if (places.length) rows.push(tr(T("Addresses"), ...places.map(a => piece(a.id, "addr", html("b", { class: "num" }, a.item.content.mark || ""), html("span", {}, a.item.content.text || ""), fresh(a.id)))));
        row(T("Dates"), pick("received", "revised", "accepted", "published"), true); row(T("Kind of article"), pick("article_kind")); row(T("Publisher"), pick("publisher")); row(T("Open access"), pick("open_access")); row(T("Licence"), pick("licence")); row(T("Keywords"), pick("keywords")); row(T("Abstract"), pick("abstract")); row(T("Beside an author"), pick("orcid", "email", "corresponding"), true);
        const none = fields.filter(x => isOf(x).printed === false), unsure = fields.filter(x => !told(x) && isOf(x).printed !== false), names = l => html("div", { class: "several names" }, ...l.map((x, i) => { const e = one(x), s = e.querySelector("span"); if (s && !e.matches(".opened")) s.textContent = small(nameOf(x)) + (i < l.length - 1 ? "," : ""); return e; }));
        if (unsure.length) rows.push(tr(T("Left open"), names(unsure))); if (none.length) rows.push(tr(T("Not in the PDF"), names(none)));
        sections.push(html("section", { class: "pg", "data-page": 1 }, html("table", { class: "about1 k-paper" }, html("tbody", {}, ...rows)), o.groupFoot && o.groupFoot("paper", [t])));
      }
    } else if (o.flat && PLATES) {
      const l = mine.filter(t => !t.lost); if (l.length) sections.push(html("section", { class: "pg flat" }, html("div", { class: "cards plates " + o.part }, ...l.map(t => plate(t, false))))); sections.push(...mine.filter(t => t.lost).map(t => html("section", { class: "pg" }, html("div", { class: "cards " + o.part }, card(t, true)))));
    } else for (const page of [...new Set(mine.map(t => t.page))]) {
      const l = mine.filter(t => t.page === page), alone = l.length === 1;
      const end = o.groupFoot && o.groupFoot(page, l), own = l.map(t => PLATES && !t.lost ? plate(t, alone) : card(t, alone)); if (alone && end) { const at = own[0].querySelector(".endline"); if (at) at.prepend(end); else own[0].querySelector(".cbody").append(end); }
      sections.push(html("section", { class: "pg" + (alone && page < 1e5 ? " one" : ""), "data-page": page > 1e5 ? null : page }, page > 1e5 ? null : html("h2", { class: "pgh" }, T("Page {1}", page), html("span", {}, ` · ${l.length}`)), html("div", { class: `cards ${PLATES && page < 1e5 ? "plates " : ""}${o.part}` }, ...own), alone ? null : end));
    }
    /* Two pages with one card each stand side by side where there is room. */
    for (let i = 0; i + 1 < sections.length; i++) if ([0, 1].every(n => sections[i + n] && sections[i + n].matches(".one"))) sections.splice(i, 2, html("div", { class: "duo" }, sections[i], sections[i + 1]));
    const gone = o.missing && o.missing(o.part); if (gone) sections.push(gone);
    box.replaceChildren(...sections.filter(Boolean)); packAll(box); if (!mine.length && o.empty) box.append(html("p", { class: "none" }, o.empty));
    return drawn;
  }
  /* The cards of a group packed in columns without holes: each next one goes into the column that is shorter at that moment, the left one first. So numbers near each other stand near each other, and the order in the page (keys, arrows, a reader's voice) is that of the numbers. */
  const STEP = 2, packed = new WeakMap(), sizes = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(l => { for (const g of new Set(l.map(e => e.target.parentNode).filter(Boolean))) pack(g); });
  function pack(group) {
    if (!group.isConnected || !group.matches(".cards") || !group.clientWidth) return;
    const items = [...group.children], style = getComputedStyle(group), many = style.gridTemplateColumns.split(" ").length, gap = parseFloat(style.getPropertyValue("--gap")) || 9;
    if (many < 2 || items.length < 2) { if (group.matches(".packed")) { group.classList.remove("packed"); for (const e of items) e.style.gridArea = ""; } packed.delete(group); return; }
    const high = items.map(e => Math.ceil((e.getBoundingClientRect().height + gap) / STEP)), sign = many + ":" + high.join(); if (packed.get(group) === sign) return; packed.set(group, sign);
    const ends = Array(many).fill(0); items.forEach((e, i) => { const least = Math.min(...ends), c = ends.findIndex(x => x <= least + 8 / STEP); e.style.gridArea = `${ends[c] + 1} / ${c + 1} / span ${high[i]} / span 1`; ends[c] += high[i]; }); group.classList.add("packed");
  }
  /* All groups of cards in a box; later each one by itself, when a card becomes higher or the pane wider. */
  const packAll = box => { for (const g of box.querySelectorAll(".cards")) { pack(g); if (sizes) for (const e of g.children) sizes.observe(e); } };
  /* What one sees: one for each card, in the table of the paper one for each line; no mentions, and not the group of those that join nothing. */
  const count = list => list.reduce((n, t) => n + (t.lost ? 0 : t.part === "paper" ? t.parts.length : 1), 0);
  /* One stepped line round an entry on one page: mine, others = marks [[page, x0, y0, x1, y1], ...] of that page. Gives the d of a path for each piece (a column break makes two). Neighbours leave a gap. */
  function outline(mine, others) {
    const rows = [], pieces = [];
    for (const [, x0, y0, x1, y1] of [...mine].sort((a, b) => a[2] - b[2] || a[1] - b[1])) { // boxes of one printed line become one
      const h = y1 - y0, l = rows.find(l => Math.min(l.y1, y1) - Math.max(l.y0, y0) > .5 * Math.min(h, l.y1 - l.y0) && x0 - l.x1 < 3 * h && l.x0 - x1 < 3 * h);
      if (l) { l.x0 = Math.min(l.x0, x0); l.y0 = Math.min(l.y0, y0); l.x1 = Math.max(l.x1, x1); l.y1 = Math.max(l.y1, y1); } else rows.push({ x0, y0, x1, y1 });
    }
    for (const l of rows) {
      l.h = l.y1 - l.y0; l.x0 -= 1.5; l.x1 += 1.5; l.top = l.y0 - 1; l.bottom = l.y1 + 1;
      for (const [, x0, y0, x1, y1] of others) { // the neighbour above or below: both stop half way
        if (x1 < l.x0 || x0 > l.x1 || Math.min(l.y1, y1) - Math.max(l.y0, y0) > .5 * Math.min(l.h, y1 - y0)) continue;
        if (y0 > l.y0 && y0 - l.y1 < 3) l.bottom = Math.min(l.bottom, (y0 + l.y1) / 2 - .5);
        else if (y1 < l.y1 && l.y0 - y1 < 3) l.top = Math.max(l.top, (y1 + l.y0) / 2 + .5);
      }
      const p = pieces.find(p => { const a = p.at(-1); return Math.min(a.x1, l.x1) > Math.max(a.x0, l.x0) && l.y0 > a.y0 && l.y0 - a.y1 < 1.2 * Math.min(a.h, l.h); });
      if (p) p.push(l); else pieces.push([l]);
    }
    return pieces.map(p => {
      const even = (a, b) => { const near = .4 * Math.min(a.h, b.h); if (Math.abs(a.x0 - b.x0) < near) a.x0 = b.x0 = Math.min(a.x0, b.x0); if (Math.abs(a.x1 - b.x1) < near) a.x1 = b.x1 = Math.max(a.x1, b.x1); };
      for (let i = 1; i < p.length; i++) even(p[i - 1], p[i]);
      for (let i = p.length - 1; i; i--) even(p[i - 1], p[i]);
      const y = [p[0].top, ...p.slice(1).map((l, i) => (p[i].y1 + l.y0) / 2), p.at(-1).bottom];
      const right = p.flatMap((l, i) => [[l.x1, y[i]], [l.x1, y[i + 1]]]), left = p.flatMap((l, i) => [[l.x0, y[i]], [l.x0, y[i + 1]]]).reverse();
      return "M" + [...right, ...left].map(q => q.map(v => v.toFixed(1)).join(" ")).join("L") + "Z";
    });
  }
  /* Brings a place into view: whole, in the middle of its pane; higher than the pane, its top at the top. frames: its elements; calm: nothing moves when it is whole in view already. Both pages use it. */
  function bring(pane, frames, calm = false) {
    const r = [...frames].map(x => x.getBoundingClientRect()); if (!r.length) return;
    const b = pane.getBoundingClientRect(), y0 = b.top + pane.clientTop, x0 = b.left + pane.clientLeft, high = pane.clientHeight, wide = pane.clientWidth, top = Math.min(...r.map(x => x.top)), bottom = Math.max(...r.map(x => x.bottom)), left = Math.min(...r.map(x => x.left)), right = Math.max(...r.map(x => x.right)), AIR = 10;
    if (!(calm && top >= y0 && bottom <= y0 + high)) pane.scrollTop += top - y0 - (bottom - top + 2 * AIR <= high ? (high - bottom + top) / 2 : AIR);
    if (left < x0 + 4 || right > x0 + wide - 4) pane.scrollLeft += left - x0 - Math.max(6, (wide - right + left) / 2);
  }
  return { bring, packAll, count, things, draw, outline, seen, key, svg, icons: D, crop, context };
})();
if (typeof module !== "undefined") module.exports = CARDS;
