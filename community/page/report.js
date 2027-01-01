/* "Report a problem": a flag at each item and a small box. For somebody who sees a mistake and does not want to correct it, or does not know the right answer.
   It makes a public issue on GitHub, filled in; the person sends it there. A report changes no answer and is not a check.
   REPORT.flag(item)     a button; item = {paper, id, part, what: "Reference 7", page, says: what we list today, text, place, to (which of the questions fit), look, check: addresses}
   REPORT.missing(item)  the button at the foot of a list: {paper, part, name, page, look, check}
   REPORT.set({repository, data})   once, before the first click */
if (typeof T === "undefined" && typeof require !== "undefined") globalThis.T = require("./say.js");
const REPORT = (() => {
  const html = (tag, props, ...kids) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(props)) if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else if (v != null && v !== false) e.setAttribute(k, v === true ? "" : v); e.append(...kids.filter(x => x != null)); return e; };
  const sign = () => { const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), p = document.createElementNS("http://www.w3.org/2000/svg", "path"); s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("class", "ci"); s.setAttribute("aria-hidden", "true"); p.setAttribute("d", "M5.500 21V4M5.500 4.500h12l-2.500 4 2.500 4h-12"); s.append(p); return s; };
  const conf = { repository: "", data: "" }, drafts = new Map(); let box = null, from = null;
  const set = o => Object.assign(conf, o);
  const choices = t => [t.text && "Wrong text", t.place && "Wrong place on the page", t.to && "Points to the wrong thing", "Should not be listed", "Other"].filter(Boolean); // kept and sent in English, shown in the language of the page
  const shown = c => ({ "Wrong text": T("Wrong text"), "Wrong place on the page": T("Wrong place on the page"), "Points to the wrong thing": T("Points to the wrong thing"), "Should not be listed": T("Should not be listed"), "Other": T("wrong|Other") })[c];
  const where = t => t.page ? T("{1}, page {2}", t.what, t.page) : t.what, plain = t => (t.english || t.what) + (t.page ? `, page ${t.page}` : ""), cut = (s, n) => s.length > n ? s.slice(0, n - 1).trimEnd() + "…" : s;
  const MAIL = /[^\s@]+@[^\s@]+\.[a-z]{2,}/i;
  /* The same title for the same item, so that two reports of one thing are seen side by side. */
  const title = t => t.id ? `Problem: ${t.id} (${plain(t)})` : `Problem: ${t.paper}, something is missing in ${t.plainName || t.name}`;
  const body = (t, d) => [
    t.id ? `**${plain(t)}** of ${t.paper}, answer \`${t.id}\`` : `**Something is missing** in ${t.plainName || t.name} of ${t.paper}${t.page ? `, seen at page ${t.page}` : ""}`,
    t.id ? `**What is wrong:** ${d.choice}` : null, d.words.trim() ? `**In my words:** ${d.words.trim()}` : null,
    t.id && t.says ? `**What is listed today:** ${cut(t.says.replace(/\s+/g, " ").replace(/[`<>]/g, ""), 600)}` : null,
    `[See it on the site](${t.look}) · Data ${conf.data}`, "_A report changes no answer and does not count as a check._"].filter(Boolean).join("\n\n");
  const address = (t, d) => `${conf.repository}/issues/new?template=problem.md&title=${encodeURIComponent(title(t))}&body=${encodeURIComponent(body(t, d))}`;

  function close(back) { if (!box) return; const b = box, f = from; box = from = null; b.remove(); removeEventListener("scroll", put, true); removeEventListener("resize", put); removeEventListener("pointerdown", out, true); if (f) { f.setAttribute("aria-expanded", "false"); if (back) f.focus(); } }
  const out = e => { if (box && !box.contains(e.target) && !from.contains(e.target)) close(false); };
  function put() { // at the flag, always wholly in the window; on a phone at the bottom
    if (!box) return; if (!from.isConnected) return close(false); if (innerWidth < 600) { box.style.cssText = ""; return; }
    const f = from.getBoundingClientRect(), w = box.offsetWidth, h = box.offsetHeight; if (f.bottom < 0 || f.top > innerHeight) return close(false);
    // below the flag, else above it, else beside the card: the item itself stays in sight
    const card = (from.closest(".thing, .about1, .tree, .foldg") || from).getBoundingClientRect(), own = (from.closest(".piece") || from).getBoundingClientRect(), row = own.height < 220 ? own : f, below = row.bottom + 6 + h < innerHeight - 8, above = row.top - h - 6 > 8, beside = !below && !above && card.left - w - 10 > 8;
    box.style.left = (beside ? card.left - w - 10 : Math.max(8, Math.min(innerWidth - w - 8, f.right - w))) + "px"; box.style.top = (below ? row.bottom + 6 : above ? row.top - h - 6 : Math.max(8, Math.min(innerHeight - h - 8, f.top - 40))) + "px"; box.style.bottom = "auto";
  }
  function open(t, button) {
    if (box && from === button) return close(true); close(false); from = button; button.setAttribute("aria-expanded", "true");
    const key = t.id || `${t.paper}/${t.part}`, d = drafts.get(key) || { choice: "", words: "" }, told = html("p", { class: "rtold", role: "status" }); drafts.set(key, d); // what was written stays if the box is closed by mistake
    const ready = () => t.id ? d.choice && (d.choice !== "Other" || d.words.trim()) : d.words.trim(), need = () => !t.id ? T("Say in a few words what is missing.") : !d.choice ? T("Choose what is wrong.") : T("Say in a few words what is wrong.");
    const good = e => { const say = MAIL.test(d.words) ? T("Write [e-mail] in place of the e-mail address: a report is public.") : ready() ? "" : need(); told.textContent = say; if (say) e.preventDefault(); return !say; };
    const words = html("input", { type: "text", maxlength: 300, autocomplete: "off", "aria-label": t.id ? T("In your own words, not required") : T("What is missing?"), placeholder: t.id ? T("In your own words, not required") : T("For example: reference 12 at the foot of page 8"), oninput: () => { d.words = words.value; go.href = address(t, d); told.textContent = ""; } }); words.value = d.words;
    const go = html("a", { class: "rgo", target: "_blank", rel: "noopener noreferrer", href: address(t, d), onclick: e => { if (good(e)) told.textContent = T("GitHub opens in a new tab. Press Create there to send it."); } }, T("Report on GitHub"));
    const copy = html("button", { type: "button", class: "rlink", onclick: async e => { if (!good(e)) return; const text = title(t) + "\n\n" + body(t, d); try { await navigator.clipboard.writeText(text); told.textContent = T("Copied. You can paste it anywhere."); } catch { const a = html("textarea", { readonly: true, rows: 4, "aria-label": T("The report") }); a.value = text; told.replaceChildren(T("This browser did not copy. Copy it yourself:"), a); a.select(); put(); } } }, T("Copy the report"));
    box = html("div", { class: "report", role: "dialog", "aria-label": T("Report a problem"), onkeydown: e => { e.stopPropagation(); if (e.key === "Escape") close(true); }, onclick: e => e.stopPropagation() },
      html("div", { class: "rhead" }, html("b", {}, t.id ? where(t) : T("Something is missing in {1}", t.name))),
      t.id ? html("fieldset", {}, html("legend", {}, T("What is wrong?")), ...choices(t).map(c => { const i = html("input", { type: "radio", name: "rwhat", value: c, onchange: () => { d.choice = c; go.href = address(t, d); told.textContent = ""; } }); i.checked = d.choice === c; return html("label", {}, i, shown(c)); })) : html("p", { class: "rsoft" }, T("What is missing?")),
      words, html("div", { class: "rrow" }, go, t.check ? html("a", { class: "rlink", href: t.check, onclick: e => { if (t.go) t.go(e.currentTarget); } }, t.id ? T("Correct it myself") : T("Add it myself")) : null, html("button", { type: "button", class: "rx", title: T("Nothing is sent (Esc)"), onclick: () => close(true) }, T("Close"))), told,
      html("p", { class: "rsoft" }, T("Opens GitHub with this text filled in. Nothing is public until you press Create there. You need a GitHub account."), " ", copy));
    document.body.append(box); put(); addEventListener("scroll", put, true); addEventListener("resize", put); addEventListener("pointerdown", out, true);
    (t.id ? box.querySelector("input:checked") || box.querySelector("input") : words).focus({ preventScroll: true });
  }
  const press = (t, b) => e => { e.stopPropagation(); e.preventDefault(); open(t, b); };
  function flag(t) { const b = html("button", { type: "button", class: "flag", title: T("Report a problem"), "aria-label": T("Report a problem: {1}", where(t)), "aria-haspopup": "dialog", "aria-expanded": "false" }, sign()); b.addEventListener("click", press(t, b)); return b; }
  function missing(t) { const b = html("button", { type: "button", class: "rmissing", "aria-haspopup": "dialog", "aria-expanded": "false" }, sign(), T("Something is missing here")); b.addEventListener("click", press(t, b)); return b; }
  return { set, flag, missing, title, body, address, choices };
})();
if (typeof module !== "undefined") module.exports = REPORT;
