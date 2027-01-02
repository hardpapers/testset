/* ---------- the public page: one list of cards for each tab (cards.js); the answering is that of the page ---------- */
/* A button confirms only what one has in view: no cells of a table, no mention that is still folded. */
const DESK = !!PUBLIC && !PACK.only_given && PACK.papers.length === 1 && PACK.papers.every(p => !p.practice && p.kinds.every(k => k.way === "draft"));
let TAB = "paper", things = [], fresh1 = null, lead = "list"; const openedAll = new Set(), sieve = { on: new Map(), find: "", page: null };
const idOf = (r, k = K) => r.item ? r.item.id : `own:${k.type}:${r.i + 1}`, kindOf = type => P.kinds.find(k => k.type === type);
const within = (k, f) => { const was = K; K = k; try { return f(); } finally { K = was; } };
function gather() {
  things = CARDS.things(P.kinds.map(k => ({ type: k.type, items: within(k, () => rowsOf(P, k).map(r => ({ id: idOf(r, k), content: k.type === "caption" && r.item && r.item.texts && r.state !== "fixed" ? { ...r.content, texts: r.item.texts } : r.content, marks: r.marks, names: r.item && r.item.names, optional: !!(r.item && r.item.optional), row: r, kind: k }))) })));
  return things;
}
const rank = t => t.lost ? 3 : t.group === "Notes" ? 1 : t.group ? 2 : 0, inTab = (tab = TAB) => things.filter(t => t.part === tab).sort((a, b) => rank(a) - rank(b)), // as drawn
  pieces = t => [...t.parts, ...t.mentions.filter(m => m.first)], find1 = id => { for (const t of things) for (const x of pieces(t)) if (x.id === id) return { t, x, r: x.item.row, k: x.item.kind }; return null; };
const stateOf = id => { const f = find1(id); return f ? f.r.state === "open" ? "" : f.r.state : ""; }, isOpen = x => x.item.row.state === "open";
/* The place of a table and its cells are one answer of the data: it is checked when both are. */
const tally = tab => { const l = things.filter(t => t.part === tab).flatMap(pieces), one = l.filter(x => !x.id.endsWith(PLACE) || !l.some(y => y.id + PLACE === x.id)), whole = x => !isOpen(x) && !l.some(y => y.id === x.id + PLACE && isOpen(y)); return { done: one.filter(whole).length, all: one.length, again: l.filter(x => isOpen(x) && S.before[x.id]).length }; };
/* "None missing" is asked once for a tab, when nothing is open in it any more. A kind that two tabs share (captions, mentions) is closed with the later one. */
const typesIn = tab => new Set([...things.filter(t => t.part === tab).flatMap(pieces).map(x => x.item.kind.type), ...TABS.GROUPS.find(g => g.key === tab).types.filter(kindOf)]);
const unclosed = (tab, sure = new Set()) => [...typesIn(tab)].map(kindOf).filter(k => listed(P, k) && !S.lists[listKey(P, k)] && things.flatMap(pieces).every(x => x.item.kind !== k || !isOpen(x) || sure.has(x.id)));
const tabDone = tab => things.filter(t => t.part === tab).flatMap(pieces).every(x => !isOpen(x)) && !unclosed(tab).length, tabKeys = () => TABS.GROUPS.map(g => g.key), filled = tab => things.some(t => t.part === tab);
const unseenPages = tab => [...new Set(things.filter(t => t.part === tab).flatMap(pieces).flatMap(x => (listed(P, x.item.kind) ? x.item.marks || [] : []).map(m => m[0]).filter(n => !(S.seen[listKey(P, x.item.kind)] || []).includes(n))))].sort((a, b) => a - b);
const allOver = () => tabKeys().every(t => !filled(t) || tabDone(t)), firstOpen = () => tabKeys().find(t => filled(t) && !tabDone(t)) || tabKeys().find(filled) || "paper";

/* ---------- filters ---------- */
const WAYS = { todo: [T("To check"), x => isOpen(x)], done: [T("Done"), x => !isOpen(x)], fixed: [T("Corrected"), x => ["fixed", "none", "mine"].includes(x.item.row.state)] };
const ROLES = { figures: [["caption", T("Captions")], ["mention", T("Mentions")]], tables: [["caption", T("Captions")], ["mention", T("Mentions")]], equations: [["mention", T("Mentions")]], references: [["citation", T("Citations")]] };
const roleShown = r => { const l = [...sieve.on].filter(([k]) => k.startsWith("role:")); if (!l.length) return true; const plus = l.filter(x => x[1] === "on").map(x => x[0].slice(5)); return l.some(x => x[1] === "hid" && x[0] === "role:" + r) ? false : plus.length ? plus.includes(r) || r === "picture" && plus.includes("caption") : true; };
/* The list of one page only (pages.js). sieve.page: null, a number, or "here", the page at the left. A thing stands on the page where it begins. */
let pageHere = 1, pageBox = null, pageSays = null;
const pageShown = () => PAGES.number(sieve.page, pageHere), onPage = n => inTab().filter(t => t.page === n);
function pageNow() { const f = hot && hotId && find1(hotId), m = f && f.t.page < 1e5 && f.r.marks[0], e = m && document.querySelector("#sheets .mk.lit"), b = $("sheets").getBoundingClientRect(), r = e && e.getBoundingClientRect(); return r && r.bottom > b.top && r.top < b.bottom ? f.t.page : PAGES.at($("sheets"), document.querySelectorAll("#sheets .sheet")) || 1; }
const tellPages = () => pageSays && pageSays.say({ pages: P.pictures.length, of: n => CARDS.count(onPage(n)), only: sieve.page, here: pageHere });
function pageMenu() {
  if (!pageBox) { pageBox = el("span", { class: "pagepick" }); pageSays = PAGES.menu(pageBox, { pick: v => {
    if (card) { if (card.changed()) { said(T("Save or discard your change first.")); return tellPages(); } shut(); }
    sieve.page = v; pageHere = pageNow(); if (hot && hotId) { const f = find1(hotId); if (!f || pageShown() != null && f.t.page !== pageShown()) { hot = null; hotId = null; } } drawDesk(); document.querySelector(".clist").scrollTop = 0; lead = "";
    if (typeof v === "number") { const t = inTab().find(passes); if (t) showPage(t); else goTo(null, v); } pageBox.querySelector("select").focus({ preventScroll: true }); } }); }
  tellPages(); return pageBox;
}
/* A thing that the menu hides is wanted: its page is shown, or all. */
function unhide(t) { if (pageShown() == null || t.page === pageShown()) return; if (sieve.page === "here" && t.page < 1e5) pageHere = t.page; else sieve.page = null; drawDesk(); }
const sifted = () => sieve.on.size > 0 || !!sieve.find || sieve.page != null;
function passes(t) {
  if (pageShown() != null && t.page !== pageShown()) return false;
  const ways = [...sieve.on].filter(([k]) => WAYS[k]), on = ways.filter(x => x[1] === "on"), all = pieces(t);
  if (on.length && !all.some(x => on.some(([k]) => WAYS[k][1](x)))) return false; if (ways.some(([k, v]) => v === "hid" && all.every(WAYS[k][1]))) return false;
  if (sieve.find) { const q = letters(sieve.find), text = letters([t.name, t.label, ...all.map(x => JSON.stringify(x.item.content))].join(" ")); if (q && !text.includes(q)) return false; }
  return true;
}
/* Click: only this. Ctrl: this as well. Alt: hide it. A second click takes it back. */
function sift(key, e) { const was = sieve.on.get(key), to = e.altKey ? "hid" : "on", group = k => k.startsWith("role:"); if (!(e.ctrlKey || e.metaKey || e.altKey)) for (const k of [...sieve.on.keys()]) if (group(k) === group(key)) sieve.on.delete(k); if (was === to) sieve.on.delete(key); else sieve.on.set(key, to); drawDesk(); }
function showAll() { sieve.on.clear(); sieve.find = ""; sieve.page = null; drawDesk(); }

/* ---------- taking back: the work as it stood before the last step ---------- */
let undo = null, step = -1e4, before1 = null;
const photo = () => JSON.stringify({ done: S.done, own: S.own, lists: S.lists }), twice = () => { const now = performance.now(), soon = now - step < 450; step = now; return soon; }; // a double click is one click
function undoLast() { if (!undo) return; const { was, tab } = undo; undo = null; if (card) shut(); Object.assign(S, JSON.parse(was)); keep(true); hot = null; if (TAB !== tab || $("work").hidden) openTab(tab); else drawDesk(); }
function takeBack(id) { if (twice()) return; if (card) { if (card.changed()) return said(T("Finish the open one first.")); shut(); } const was = photo(); delete S.done[id]; keep(true); undo = { was, tab: TAB, text: T("1 taken back.") }; hot = null; drawDesk(id); }
const undoLine = () => { const to = undo && undo.back || !card && back0; return undo || to ? el("div", { class: "undo", role: "status" }, undo ? undo.text : T("Nothing was changed."), undo ? el("button", { type: "button", class: "link", title: "Ctrl+Z", onclick: undoLast }, T("Undo")) : null, to ? el("a", { class: "toread", href: PACK.look + to }, T("Back to reading")) : null) : null; };

/* ---------- what a button confirms ---------- */
const rowsShown = t => { const s = new Set(CARDS.seen(t, openedAll).map(m => m.id)); return [...t.parts.filter(p => p.role !== "cells" && roleShown(p.role)), ...t.mentions.filter(m => m.first && s.has(m.id) && roleShown(m.role))]; };
const sureOf = list => list.flatMap(rowsShown).filter(x => isOpen(x) && x.item.row.item), restOf = list => list.flatMap(pieces).filter(isOpen).length - sureOf(list).length;
function confirm1(list, close) { back0 = null;
  if (card) { if (card.changed()) return said(T("Finish the open one first.")); shut(); }
  if (twice()) return; const was = photo(), tab = TAB, sure = sureOf(list), s = lap(), n = sure.length, next = nextAfter(list);
  sure.forEach((x, i) => { S.done[x.id] = { vote: "same", at: day(), seconds: Math.floor(s / n) + (i < s % n ? 1 : 0), ...(n > 1 ? { together: n } : {}) }; });
  for (const k of new Set(sure.map(x => x.item.kind))) within(k, settle);
  gather(); if (close) closeTab(); keep(true); undo = { was, tab, text: !n ? T("None missing.") : close ? T("{1} marked right, none missing.", n) : T("{1} marked right.", n) }; forward(next);
}
function closeTab() { for (const k of unclosed(TAB)) within(k, noneMissingLine); }
/* The next group with something open, in the order of the list. */
function nextAfter(list) { const l = pageShown() != null ? inTab().filter(t => t.page === pageShown()) : inTab(), i = Math.max(...list.map(t => l.findIndex(x => CARDS.key(x) === CARDS.key(t)))), todo = t => pieces(t).some(isOpen) && !list.includes(t), t = l.slice(i + 1).find(todo) || l.find(todo); return t ? CARDS.key(t) : null; }
function forward(next) {
  hot = null; if (tabDone(TAB)) return onwardDesk(); drawDesk(); if (next) bring(next); else { const f = document.querySelector(".need1"); if (f) f.scrollIntoView({ block: "nearest" }); }
}
function recorded(r, how) { const d = r.item && S.done[r.item.id]; if (before1) undo = { was: before1, tab: TAB, text: how === "none" ? T("1 taken away.") : d && d.vote === "same" ? T("{1} marked right.", 1) : d && d.vote === "cannot tell" ? T("1 kept as “I cannot tell”.") : d && d.content && d.content.printed === false ? (PACK.fields || {})[d.content.field] ? T("{1}: not in the PDF.", T(PACK.fields[d.content.field])) : T("This is not in the PDF.") : r.item ? T("1 corrected.") : T("1 added.") }; before1 = null; const came = back0; back0 = null; if (undo && came) undo.back = came; hot = null; gather(); if (!came && tabDone(TAB)) return onwardDesk(); drawDesk(r.item && r.item.id); const f = r.item && find1(r.item.id); if (f) { hot = f.r; hotId = r.item.id; paint(); litList(); } } // it stays the chosen one
function onwardDesk() { const l = tabKeys(), i = l.indexOf(TAB), to = [...l.slice(i + 1), ...l.slice(0, i)].find(t => filled(t) && !tabDone(t)); if (to) openTab(to); else home(P); }
const lastOne = (list, tab = TAB) => { const sure = new Set(sureOf(list).map(x => x.id)); return inTab(tab).flatMap(pieces).every(x => !isOpen(x) || sure.has(x.id)) && unclosed(tab, sure).length > 0; };
/* A table is one answer, said in two steps: what is still to do stands in its card. */
const half = t => { const c = t.parts.find(p => p.role === "cells"), p = t.parts.find(p => p.role === "picture"); return c && p && isOpen(c) !== isOpen(p) ? el("span", { class: "left" }, isOpen(c) ? { ok: T("Its place is right, its cells are not checked yet: open them"), fixed: T("Its place is corrected, its cells are not checked yet: open them") }[p.item.row.state] || T("Its place is done, its cells are not checked yet: open them") : T("Its cells are done, its place is not checked yet")) : null; };
function footOf(t, alone) {
  if (alone || fresh1) return null; const n = sureOf([t]).length, rest = restOf([t]); if (!n && !rest) return null;
  return el("div", { class: "cfoot" }, half(t), n ? el("button", { type: "button", class: "allof", onclick: () => confirm1([t], false) }, CARDS.svg(CARDS.icons.tick), n > 1 ? T("All {1} right", n) : T("button|Right")) : null);
}
function groupFootOf(page, list) {
  const n = sureOf(list).length, rest = restOf(list), whole1 = n > 0 && lastOne(list) && !unseenPages(TAB).length; if (!n && !rest) return null;
  const go = n ? el("button", { type: "button", class: "pgall", onclick: () => confirm1(list, whole1) }, CARDS.svg(CARDS.icons.tick), whole1 ? n > 1 ? T("All {1} right, none missing", n) : T("Right, none missing") : n > 1 ? T("All {1} right", n) : T("button|Right")) : null;
  const foot1 = el("div", { class: "pgfoot" }, list.length === 1 ? half(list[0]) : null, go, rest && list.length > 1 ? el("span", { class: "left" }, T("{1} more to see", rest)) : null, whole1 && bareLine()); foot1.again = () => groupFootOf(page, list); return foot1;
}
/* Nothing is open in the tab any more: the last question is whether anything is missing. It is about the whole paper, so every page with something of the kind must have been in view. */
function endFoot() {
  if (card || inTab().flatMap(pieces).some(isOpen) || !unclosed(TAB).length) return null; const away = unseenPages(TAB);
  return el("div", { class: "pgfoot need1" }, away.length ? el("span", { class: "left" }, T("Is anything missing? Not looked at yet:"), " ", ...away.flatMap((a, i) => [i ? ", " : "", el("button", { type: "button", class: "link", onclick: () => { lead = "page"; goTo(null, a); setTimeout(() => { lead = "list"; }, 400); } }, T("page {1}", a))]), ".") : el("button", { type: "button", class: "pgall", onclick: () => confirm1([], true) }, CARDS.svg(CARDS.icons.tick), T("None missing")), bareLine());
}
/* A page has just been in view: the buttons that wait for it may have changed. */
function endAgain() { if (card) return; for (const old of document.querySelectorAll(".clist .pgfoot")) { const now = old.again ? old.again() : endFoot(); if (now && now.textContent !== old.textContent) old.replaceWith(now); } nameKey(); }
/* A button or line in a folded group is not in sight: no key may reach it. */
const inSight = e => !!e.offsetParent && !e.closest("details:not([open]) > :not(summary)");
function nameKey() { const list = document.querySelector(".clist"), old = $("all"); if (old) old.removeAttribute("id"); const top = list.getBoundingClientRect().top, b = [...list.querySelectorAll(".pgall")].find(b => inSight(b) && b.getBoundingClientRect().bottom > top); if (b) { b.id = "all"; b.title = T("Key A"); } }
function bareLine() { const has = new Set(inTab().flatMap(pieces).flatMap(x => (x.item.marks || []).map(m => m[0]))), bare = P.pictures.map(x => x.page).filter(n => !has.has(n)), many = bare.length > 1, on = spans(bare), name = { figures: many ? T("No figure was found on pages {1}.", on) : T("No figure was found on page {1}.", on), tables: many ? T("No table was found on pages {1}.", on) : T("No table was found on page {1}.", on), equations: many ? T("No equation was found on pages {1}.", on) : T("No equation was found on page {1}.", on), references: many ? T("No reference was found on pages {1}.", on) : T("No reference was found on page {1}.", on) }[TAB]; return name && bare.length && bare.length < 12 ? el("span", { class: "left" }, name) : null; }

/* ---------- drawing ---------- */
const asPicture = n => { const p = P.pictures.find(x => x.page === n), s = $("pic-" + P.id + "-" + n); return p ? { w: p.w, h: p.h, words: p.words, src: s ? (p.src ||= s.textContent.trim()) : "" } : null; };
function drawDesk(focus) {
  gather(); $("where").textContent = short(P.title, 200); tabs(); thumbsDesk(); helpLine();
  const right = $("right"), old = right.querySelector(".clist"), top = old && old.dataset.tab === TAB ? old.scrollTop : 0, shown = sifted() ? things.filter(t => t.part !== TAB || passes(t)) : things, all = inTab().filter(t => !t.lost && !t.group), here1 = shown.filter(t => t.part === TAB && !t.lost && !t.group);
  const chip = (key, name) => el("button", { type: "button", class: "fl" + (sieve.on.get(key) ? " " + sieve.on.get(key) : ""), "aria-pressed": sieve.on.get(key) === "on" ? "true" : "false", title: T("Click: only these. Ctrl: these as well. Alt: hide them."), onclick: e => sift(key, e) }, name);
  const n = all.length, plain = all.every(t => ["figure", undefined].includes((t.parts[0] || { item: { content: {} } }).item.content.kind)),
    many = n === 1 ? { figures: T("{1} figure", n), tables: T("{1} table", n), equations: T("{1} equation", n), references: T("{1} reference", n), structure: T("{1} heading", n) }[TAB] : { figures: plain ? T("{1} figures", n) : T("{1} figures and schemes", n), tables: T("{1} tables", n), equations: T("{1} equations", n), references: T("{1} references", n), structure: T("{1} headings", n) }[TAB];
  const input = el("input", { type: "text", placeholder: T("Find in this list"), "aria-label": T("Find in this list"), value: sieve.find, oninput: e => { sieve.find = e.target.value; clearTimeout(sieve.t); sieve.t = setTimeout(() => { const at = e.target.selectionStart; drawDesk(); const i = right.querySelector(".find input"); i.focus(); i.setSelectionRange(at, at); }, 250); } });
  const bar = TAB === "paper" ? null : el("div", { class: "fbar" }, P.pictures.length > 1 ? pageMenu() : null, el("span", { class: "fset" }, ...Object.entries(WAYS).map(([k, v]) => chip(k, v[0]))), ROLES[TAB] && inTab().some(t => t.mentions.length) ? el("span", { class: "fset" }, ...ROLES[TAB].map(([k, v]) => chip("role:" + k, v))) : null, el("label", { class: "find" }, CARDS.svg(CARDS.icons.find), input),
    el("span", { class: "count", role: "status" }, sifted() ? T("{1} of {2}", here1.length, many) : many, pageShown() != null ? el("span", { class: "onpage" }, " " + T("on page {1}", pageShown())) : null, sieve.on.size || sieve.find ? el("button", { type: "button", class: "link", onclick: showAll }, T("Show all")) : null));
  const list = el("div", { class: "clist", tabIndex: -1 }); list.dataset.tab = TAB;
  const drawn = CARDS.draw(list, shown, { part: TAB, fields: PACK.fields, picture: asPicture, state: stateOf, person: shownPerson, family: v => v && v.family || "", opened: openedAll, roles: roleShown, back: id => { const d = S.done[id]; return d && !d.sent ? () => takeBack(id) : null; }, news: id => !!S.before[id] && !stateOf(id), open: openId, light: (id, key) => { if (key || !still) lightId(id, key ? "key" : null); },
    go: id => { const f = find1(id); if (f && f.r.marks.length) { lead = "page"; hot = f.r; hotId = id; goTo(f.r.marks); paint(); litList(); setTimeout(() => { lead = "list"; }, 400); } },
    more: id => card && card.row.how !== "new" && idOf(card.row) === id ? card.node : null, foot: footOf, groupFoot: groupFootOf, unfold: key => { openedAll.add(key); drawDesk(); }, fold: (name, on) => { if (openedAll.has(name) === on) return; if (on) openedAll.add(name); else openedAll.delete(name); },
    empty: pageShown() != null && !sieve.on.size && !sieve.find ? T("Nothing of this part on page {1}.", pageShown()) : sifted() ? T("Nothing fits the filter.") : { figures: T("No figure was found in this paper."), tables: T("No table was found in this paper."), equations: T("No equation was found in this paper."), references: T("No reference was found in this paper."), structure: T("No heading was found in this paper.") }[TAB] || T("No answer was found in this paper.") });
  const own1 = card && (card.row.how === "new" || !drawn.has(idOf(card.row))) ? el("div", { class: "newone" }, kindSwitch(), card.node) : null;
  right.className = "cardpane desk"; const end = endFoot(); if (end) list.append(end); list.append(el("p", { class: "hintline" }, missingHint())); right.replaceChildren(...[bar, own1, list, undoLine()].filter(Boolean)); list.scrollTop = top; list.addEventListener("scroll", followList, { passive: true });
  nameKey(); follow();
  const need = el("span", { class: "soft", id: "said", role: "status" }); if (!card) (bar || list).append(need);
  paint(); litList(); if (card) card.node.scrollIntoView({ block: "nearest" }); else if (focus && focus !== "head") { const e = list.querySelector(`[data-id="${CSS.escape(focus)}"]`); if (e) e.focus({ preventScroll: true }); }
}
/* The list moves under a mouse that stands still: that is no pointing. */
let still = false; addEventListener("pointerdown", () => { still = true; }, true); { let x = 0, y = 0; addEventListener("pointermove", e => { if (Math.abs(e.screenX - x) + Math.abs(e.screenY - y) > 2) { x = e.screenX; y = e.screenY; still = false; } }, true); }
const missingHint = () => ({ figures: T("A figure, a caption or a mention is missing? Draw a frame round it on the page, or click its first and its last word."), tables: T("A table, a caption or a mention is missing? Draw a frame round it on the page, or click its first and its last word."), equations: T("An equation or a mention is missing? Draw a frame round it on the page, or click its first and its last word."), references: T("A reference or a citation is missing? Click its first and its last word on the page."), structure: T("A heading or a note is missing? Click its first and its last word on the page.") })[TAB] || T("An author or an address is missing? Click its first and its last word on the page.");
let hotId = null;
function lightId(id, from) { if (card) return; const f = find1(id); if (!f || hotId === id && hot) return; hot = f.r; hotId = id; paint(); litList(); if (from === "key") seePlace(f.r.marks); if (from === "page") { const e = document.querySelector(`.clist [data-id="${CSS.escape(id)}"]`); if (e) e.scrollIntoView({ block: "nearest" }); } }
const litList = () => { for (const e of document.querySelectorAll(".clist .piece")) e.classList.toggle("lit", !!hot && e.dataset.id === hotId); for (const e of document.querySelectorAll(".clist [data-also]")) e.classList.toggle("lit", !!hot && e.dataset.also === hotId); };
function bring(key) { const e = document.querySelector(`.clist [data-thing="${CSS.escape(key)}"]`) || document.querySelector(`.clist [data-id="${CSS.escape(key)}"]`), g = e && (e.closest(".pg") || e), list = document.querySelector(".clist"); if (!g) return; const first = inTab()[0]; if (first && CARDS.key(first) === key) { list.scrollTop = 0; return showPage(first); } const d = e.closest("details"); if (d) { openedAll.add(d.querySelector("summary").firstChild.data); d.open = true; } list.scrollTop += (g.matches(".tree") ? e : g).getBoundingClientRect().top - list.getBoundingClientRect().top; showPage(things.find(t => CARDS.key(t) === key)); }
function showPage(t) { const m = t && pieces(t).map(x => x.item.marks || []).find(m => m.length); if (m) goTo(m); else if (t && t.page < 1e5) goTo(null, t.page); }
function openId(id) { const f = find1(id); if (!f || performance.now() - step < 450) return; if (card && card.changed()) return said(T("Save or discard your change first.")); unhide(f.t); K = f.k; hotId = id; openCard(find1(id).r); }

/* ---------- list and page go together: the one under the hand leads ---------- */
for (const e of ["pointerenter", "wheel", "touchstart", "pointerdown"]) for (const [box, who] of [["left", "page"], ["right", "list"]]) $(box).addEventListener(e, () => { lead = who; }, { passive: true, capture: true });
$("right").addEventListener("keydown", () => { lead = "list"; }, true);
let waits = 0, seenAt = 0;
function topGroup() { const l = document.querySelector(".clist"); if (!l) return null; const y = l.getBoundingClientRect().top + 60; return [...l.querySelectorAll("[data-page]")].find(g => g.getBoundingClientRect().bottom > y) || null; }
function followList() { if (lead !== "list" || card || TAB === "structure" || TAB === "paper") return; cancelAnimationFrame(waits); waits = requestAnimationFrame(() => { const g = topGroup(), n = g && Number(g.dataset.page); if (!n || n === pageSeen()) return; const t = inTab().find(t => t.page === n); showPage(t); markThumb(); nameKey(); follow(); }); }
const pageSeen = () => { const b = $("sheets").getBoundingClientRect(), y = b.top + b.height * .4, s = [...document.querySelectorAll(".sheet")].find(s => s.getBoundingClientRect().bottom > y); return s ? Number(s.dataset.page) : 0; };
$("sheets").addEventListener("scroll", () => { if (!DESK || !P) return; cancelAnimationFrame(seenAt); seenAt = requestAnimationFrame(() => { markThumb(); const now = pageNow(); if (now !== pageHere && !card) { pageHere = now; if (sieve.page === "here") { if (hot && hotId && (find1(hotId) || { t: {} }).t.page !== now) { hot = null; hotId = null; } lead = "page"; drawDesk(); document.querySelector(".clist").scrollTop = 0; return; } tellPages(); } if (lead !== "page" || card) return; const n = pageSeen(), g = document.querySelector(`.clist [data-page="${n}"]`), l = document.querySelector(".clist"); if (g && TAB !== "structure" && topGroup() !== g) l.scrollTop += g.getBoundingClientRect().top - l.getBoundingClientRect().top; }); }, { passive: true });
const markThumb = () => { const n = pageSeen(), box = $("thumbs"); for (const b of box.children) { const on = Number(b.dataset.page) === n; if (on === b.hasAttribute("aria-current")) continue; if (on) { b.setAttribute("aria-current", "true"); const y = b.offsetTop - box.offsetTop; if (y < box.scrollTop || y + b.offsetHeight > box.scrollTop + box.clientHeight) box.scrollTop = y - 60; } else b.removeAttribute("aria-current"); } };
function thumbsDesk() {
  thumbs();
  const list = inTab(), all = list.flatMap(pieces);
  for (const b of $("thumbs").children) {
    const n = Number(b.dataset.page), mine = all.flatMap(x => (x.item.marks || []).filter(m => m[0] === n).map(m => [m, isOpen(x)])), count = list.filter(t => t.page === n && !t.group).length, done = all.filter(x => (x.item.marks || []).some(m => m[0] === n)), over = done.length && !done.some(isOpen);
    b.querySelector("svg").replaceChildren(...mine.map(([m, open]) => svgEl("rect", { class: `k-${TAB}${open ? "" : " done"}`, x: m[1], y: m[2], width: m[3] - m[1], height: m[4] - m[2] }))); b.querySelectorAll("i, .cnt").forEach(x => x.remove()); if (over) b.append(el("i", { "aria-hidden": "true" }, "✓"));
    if (count) b.append(el("span", { class: "cnt", "aria-hidden": "true" }, String(count)));
    b.setAttribute("aria-label", !count ? T("Page {1}: nothing of this part", n) : over ? T("Page {1}: {2} here, all checked", n, count) : T("Page {1}: {2} here", n, count));
  }
  markThumb();
}
function toPageDesk(n) { if (card && card.changed()) return said(T("Save or discard your change first.")); lead = "page"; const t = inTab().find(t => t.page === n); if (t && (TAB !== "structure" && TAB !== "paper")) { unhide(t); bring(CARDS.key(t)); } else goTo(null, n); setTimeout(markThumb, 60); }

/* ---------- tabs and the way in ---------- */
function tabsDesk() {
  if (!P) P = PACK.papers[0]; gather(); const at = !$("work").hidden;
  TABS.tabs($("tabs"), TABS.GROUPS.map(g => { const n = tally(g.key), some = filled(g.key); return { key: g.key, name: g.name, count: CARDS.count(things.filter(t => t.part === g.key)), faint: !some, can: TABS.GROUPS.find(x => x.key === g.key).types.some(kindOf), done: n.done, all: n.all, over: some && tabDone(g.key), note: !some ? T("None listed") : n.again ? T("{1} of {2} · {3} to look again", n.done, n.all, n.again) : T("{1} of {2} answers checked", n.done, n.all) }; }), { now: at ? TAB : null, open: openTab });
  $("tabs").hidden = false; $("stop").replaceChildren(T("Send"), el("b", {}, waiting() ? String(waiting()) : ""));
}
function openTab(tab, at = null) {
  const sit = S.sittings.at(-1); if (!sit || sit.end || sit.live !== me) sitDown();
  if (card) { if (card.changed() && !$("work").hidden) return said(T("Save or discard your change first.")); shut(); } const first = P !== PACK.papers[0] || !$("sheets").firstChild; P = PACK.papers[0]; gather(); if (!typesIn(tab).size) tab = firstOpen();
  if (tab !== TAB) { sieve.on.clear(); sieve.find = ""; sieve.page = null; } TAB = tab; hot = null; hotId = null; lead = "list"; K = kindOf([...typesIn(tab)][0]) || P.kinds[0];
  $("home").hidden = true; $("work").hidden = false; $("overview").hidden = true; $("stop").hidden = false; helpLine(); if (first) { zoom = innerWidth < 600 ? 1.9 : 1; drawSheets(); }
  startTimer(); const old = document.querySelector(".clist"); if (old) old.dataset.tab = ""; drawDesk();
  const half = S.open; if (half && half.kind && !at && !(FIELDWISE && /metadata$/.test(half.kind) && !(half.content || {}).field)) { const k = kindOf(half.kind.split("/")[1]), r = k && (half.how === "new" ? null : within(k, () => rowsOf(P, k)).find(x => half.how === "draft" ? x.item && x.item.id === half.id : x.how === "own" && x.i === half.id)), f = r && find1(idOf(r, k)); if (f && f.t.part === TAB) { K = k; return makeCard(r, half); } }
  const t = at || inTab().find(t => pieces(t).some(isOpen)) || inTab()[0]; if (t) bring(CARDS.key(t)); // nothing is chosen yet: all frames in full colour until a click, a key or an address chooses one
}
function openOne(id) { P = PACK.papers[0]; gather(); const f = find1(id); if (!f) return openTab(firstOpen()); if (f.t.mentions.some(m => m.id === id)) openedAll.add(CARDS.key(f.t)); if (f.t.group) openedAll.add(f.t.group); openTab(f.t.part, f.t); const g = find1(id); hot = g.r; hotId = id; openId(id); }
/* From reading to checking and back: the same part, the same thing chosen and in view, the pages at the same height (way.js). fix: its form is open, and after it one line leads back to the very place. */
let cameAs = null, back0 = null;
function arrive(w) {
  P = PACK.papers[0]; gather(); cameAs = w.part; const own1 = w.item && [w.item + "@place", w.item].find(find1), f = own1 && find1(own1), half = S.open, same = half && half.how === "draft" && own1 && half.id === own1, still1 = () => { if (!WAY.go($("sheets"), w.at) && typeof w.only === "number") goTo(null, w.only); if (f && f.r.marks.length) seePlace(f.r.marks); lead = ""; };
  if (w.fix && PACK.look) back0 = WAY.write({ ...w, fix: false });
  if (w.fix && half && half.kind && !same) { const k = half.how === "draft" && find1(half.id); openTab(k ? k.t.part : f ? f.t.part : firstOpen()); if (card) return said(T("This one was begun before. Save or discard it first.")); }
  const one = () => { if (!w.only || f && w.only !== "here" && f.t.page !== w.only || typeof w.only === "number" && !P.pictures.some(x => x.page === w.only)) return; sieve.page = w.only; pageHere = f && f.t.page < 1e5 ? f.t.page : Number((w.at || "1").split(":")[0]); drawDesk(); };
  if (!f) { openTab(TABS.GROUPS.some(g => g.key === w.part) ? w.part : firstOpen()); one(); return still1(); }
  if (f.t.mentions.some(m => m.id === own1)) openedAll.add(CARDS.key(f.t)); if (f.t.group) openedAll.add(f.t.group);
  if (same) { openTab(f.t.part); if (card) return still1(); } else { openTab(f.t.part, f.t); one(); }
  hot = find1(own1).r; hotId = own1; if (w.fix) openId(own1); else { paint(); litList(); }
  const e = document.querySelector(`.clist [data-id="${CSS.escape(own1)}"]`) || document.querySelector(".clist .opened"); if (e) e.scrollIntoView({ block: "nearest" }); still1();
}
function placeNow() { const id = card ? card.row.item && card.row.item.id : hot && hotId, f = id && find1(id); return WAY.write({ part: cameAs === "all" ? "all" : TAB, item: f && !/^own:/.test(id) ? id.replace("@place", "") : null, only: sieve.page, at: WAY.height($("sheets")) }); }
const resumeDesk = () => { P = PACK.papers[0]; gather(); openTab(firstOpen()); };

/* ---------- something is missing: marked on the page, then said what it is ---------- */
const CHOICE = { references: ["ref", "citation"], figures: ["caption", "link", "figure"], tables: ["caption", "link", "table-place"], equations: ["link", "equation"], structure: ["heading", "note"], paper: ["author", "affiliation"] }, CALLED = { ref: T("A reference"), citation: T("A citation in the text"), caption: T("A caption"), link: T("A mention in the text"), figure: T("A figure"), "table-place": T("A table"), equation: T("An equation"), heading: T("A heading"), note: T("A note"), author: T("An author"), affiliation: T("An address") };
const choices = () => CHOICE[TAB].filter(t => kindOf(t));
function kindFor(frame) { const l = choices(); const t = frame ? l.find(t => KINDS[t].frame) : l.find(t => !KINDS[t].frame); return kindOf(t || l[0]); }
function guessKind() { const t = textOf(card.sel.map(wordOf)), l = choices(), n = card.sel.length; const to = TAB === "references" ? n <= 4 && /^[\[(⁠\d]/.test(t) || n <= 6 && /\(?\d{4}[a-z]?\)?$/.test(t) ? "citation" : "ref" : TAB === "figures" || TAB === "tables" ? n > 4 ? "caption" : "link" : TAB === "equations" ? /^[(（]?\s*(eqs?\.?|equations?|式|方程|公式)?\s*[(（]?\s*\d+[a-z]?\s*[)）]?[,.;]?$/i.test(t) ? "link" : "equation" : TAB === "structure" ? /^[*†‡§]|^\d{1,2} [A-Z]/.test(t) && n > 6 ? "note" : "heading" : K.type; return l.includes(to) ? to : K.type; }
function becomes(type) {
  const was = card, sel = was.sel, boxes = was.boxes, area = was.area, k = kindOf(type); if (!k || k === K) return; card = null; K = k; makeCard({ how: "new", i: own().length, content: {}, marks: [], state: "open" }); if (!card) return; card.chosen = true; card.area = area;
  if (area) mark(...area); // drawn as a frame: the words in it, or the frame itself
  else if (KINDS[type].frame) { const b = boxes.filter(x => x[0] === boxes[0][0]); mark(b[0][0], [], [b[0][0], Math.min(...b.map(x => x[1])), Math.min(...b.map(x => x[2])), Math.max(...b.map(x => x[3])), Math.max(...b.map(x => x[4]))]); }
  else { card.sel = sel; card.boxes = selBoxes(sel); card.touched = true; put(readWords(type, sel, card.form.read())); card.refresh(); }
  drawDesk();
}
const kindSwitch = () => card.row.how !== "new" || !(card.sel.length || card.boxes.length) ? null : el("div", { class: "fset what1" }, ...choices().map(t => el("button", { type: "button", class: "fl" + (t === K.type ? " on" : ""), onclick: () => becomes(t) }, CALLED[t])));
function marked1() { if (!DESK || !card || card.row.how !== "new" || card.chosen || !card.boxes.length) return; const to = card.sel.length ? guessKind() : K.type; if (to !== K.type) becomes(to); else { card.chosen = true; drawDesk(); } }
/* All frames of the tab in the colour of its kind. The chosen one is drawn last, on top; done is paler and has a sign, never another colour. */
function paintDesk() {
  for (const r of document.querySelectorAll("#sheets .mk")) r.remove();
  const gone = card ? [idOf(card.row), card.join && idOf(card.join)] : [], rows = inTab().flatMap(t => pieces(t).filter(x => x.item.row.state !== "none" && x.item.marks.length && !gone.includes(x.id) && x.role !== "cells").map(x => ({ x, part: t.part, lit: !card && !!hot && hotId === x.id }))).sort((a, b) => a.lit - b.lit), all = [...rows.flatMap(({ x }) => x.item.marks), ...(card ? card.boxes : [])];
  for (const { x, part, lit } of rows) { const f = KINDS[x.item.kind.type]; shape(x.item.marks, `k-${part}${lit ? " lit" : isOpen(x) ? "" : " done"}${f.pages ? " area" : ""}`, f.pages ? [] : all); }
  for (const { x } of rows) if (!isOpen(x)) seal(x.item.row); $("sheets").classList.toggle("somechosen", !!card || rows.some(r => r.lit));
  if (card) { const k = KINDS[K.type]; shape(card.boxes, `k-${TAB} pick${k.pages ? " area" : ""}`, all); if (k.frame) card.boxes.forEach(grips); if (card.second && !card.second.known) shape(card.second.marks, `k-${TAB} lit`, all); if (card.first && card.first.word) shape([[card.first.page, ...card.first.word.slice(0, 4)]], `k-${TAB} pick`); }
}
const size1 = m => m.reduce((a, b) => a + (b[3] - b[1]) * (b[4] - b[2]), 0);
function hitDesk(page, [x, y]) { return inTab().flatMap(pieces).filter(p => p.role !== "cells" && p.item.row.state !== "none" && p.item.marks.some(m => m[0] === page && inside([x, y, x, y], m))).sort((a, b) => size1(a.item.marks) - size1(b.item.marks))[0] || null; }
