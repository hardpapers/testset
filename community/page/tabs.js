/* The tabs of a paper, one for each group of parts, and the chips of the parts in a group. Used by the page that shows a paper and by the page that checks it.
   Nothing here knows the state of a page: the page hands over what to show. The colours of the groups are --g-<key> in the style of the site; without them the signs take the colour of the words.
   TABS.tabs(box, [{key, name, done, all, over, note, faint, sign, tip}], {now, open})   box: a <nav>; open(key); note: words in place of "3 of 10"; faint: nothing of it in this paper (can: it opens all the same); sign: an element beside the name; count: how many cards it holds
   TABS.chips([{key, name, done, all, over, note}], {now, open, label})                    gives a <nav>
   TABS.address({part, page})  "part=figures&page=7"      TABS.place("#part=figures&page=7")  {part, page}, or null if it is another address */
const TABS = (() => {
  const GROUPS = [
    { key: "paper", name: "About the paper", types: ["metadata", "author", "affiliation"], icon: "M7 3h10a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM8.500 7h7M12 10.700a1.700 1.700 0 1 0 0 3.400 1.700 1.700 0 0 0 0-3.400M8.700 18c.6-2.200 6-2.200 6.600 0" },
    { key: "structure", name: "Structure", types: ["heading", "note", "pagelabel"], icon: "M3 5h11M7 10h12M7 15h12M3 20h11" },
    { key: "figures", name: "Figures", types: ["figure", "caption", "link"], icon: "M5 4h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM3.500 17.500l5-6.500 4 4 3-3 5 5.500M15.500 8.500h1" },
    { key: "tables", name: "Tables", types: ["table-place", "table"], icon: "M5 4h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM3 9.500h18M3 15h18M9.500 4v16" },
    { key: "equations", name: "Equations", types: ["equation"], icon: "M17.500 5H6l6.500 7L6 19h11.500" },
    { key: "references", name: "References", types: ["ref", "fields", "citation"], icon: "M9 5h12M9 12h12M9 19h12M3.5 5h1M3.5 12h1M3.5 19h1" }];
  const ALL = { key: "all", name: "All", types: [], icon: "M4 4h6.500v6.500H4zM13.500 4H20v6.500h-6.500zM4 13.500h6.500V20H4zM13.500 13.500H20V20h-6.500z" };
  const icons = Object.fromEntries([ALL, ...GROUPS].map(g => [g.key, g.icon]));
  const svg = (tag, props, ...kids) => { const e = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const [k, v] of Object.entries(props)) e.setAttribute(k, v); e.append(...kids); return e; };
  const html = (tag, props, ...kids) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(props)) if (v != null && v !== false) e.setAttribute(k, v === true ? "" : v); e.append(...kids.filter(x => x != null && x !== "")); return e; };
  const words = g => g.note != null ? g.note : `${g.done} of ${g.all}`;
  const icon = key => { const s = svg("svg", { class: "icon", viewBox: "0 0 24 24", "aria-hidden": "true" }, svg("path", { d: icons[key] || "" })); s.style.color = `var(--g-${key}, currentColor)`; return s; };
  const tick = () => svg("svg", { class: "icon tick", viewBox: "0 0 24 24", role: "img", "aria-label": "All done" }, svg("path", { d: "M4.500 12.500l5 5L19.500 7" }));
  /* How much is done: words, a line that fills under the name, and a tick when all of it is. */
  function tabs(box, list, { now, open }) {
    const at = box.contains(document.activeElement) ? [...box.children].indexOf(document.activeElement) : -1, x = box.scrollLeft;
    box.classList.add("parttabs");
    box.replaceChildren(...list.map(g => {
      const b = html("button", { type: "button", "data-part": g.key, "aria-current": g.key === now ? "true" : null, class: g.faint ? "faint" : null, disabled: !!g.faint && !g.can, title: g.tip },
        icon(g.key), html("span", {}, g.name, g.count ? html("b", { class: "n" }, String(g.count)) : null, g.sign, g.over ? tick() : null, html("small", {}, g.faint && g.note == null ? "None printed" : words(g))), g.faint || g.all == null ? null : html("i", { class: "fill", style: `width:${g.over ? 100 : g.done ? Math.max(2, Math.min(97, 100 * g.done / g.all)) : 0}%` }));
      b.addEventListener("click", () => open(g.key)); return b;
    }));
    box.scrollLeft = x; if (at >= 0 && box.children[at]) box.children[at].focus({ preventScroll: true });
    const on = box.querySelector("[aria-current]"); if (on && (on.offsetLeft < box.scrollLeft || on.offsetLeft + on.offsetWidth > box.scrollLeft + box.clientWidth)) box.scrollLeft = on.offsetLeft - 8;
  }
  function chips(list, { now, open, label }) {
    return html("nav", { class: "kinds", "aria-label": label }, ...list.map(g => { const b = html("button", { type: "button", "data-part": g.key, "aria-current": g.key === now ? "true" : null }, g.name, html("small", {}, g.over ? "✓" : words(g))); b.addEventListener("click", () => open(g.key)); return b; }));
  }
  const address = ({ part, page }) => `part=${part}` + (page ? `&page=${page}` : "");
  const place = hash => { const m = /^#?part=([a-z]{2,12})(?:&page=(\d{1,4}))?$/.exec(hash || ""); return m && icons[m[1]] ? { part: m[1], page: m[2] ? Number(m[2]) : null } : null; };
  return { GROUPS, ALL, icon, tabs, chips, address, place };
})();
