/* The list of one page only: a small menu at the head of the list. Used by the page that shows a paper and by the page that checks it. It draws and tells; what is shown is the page's own matter.
   PAGES.menu(box, {pick}) gives {say({pages, of, only, here})}
       pages: how many; of(page): how many things of the open part begin there; only: null, "here" or a number; here: the page at the left; pick(only): one was chosen, null = all
   PAGES.at(pane, sheets): the number (from 1) of the sheet of which most is seen in the pane
   PAGES.number(only, here): the page that is shown, or null for all */
const PAGES = (() => {
  const html = (tag, props = {}, ...kids) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(props)) if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else if (v != null && v !== false) e.setAttribute(k, v === true ? "" : v); e.append(...kids); return e; };
  const number = (only, here) => only === "here" ? here : only || null;
  const at = (pane, sheets) => { const b = pane.getBoundingClientRect(), seen = [...sheets].map(s => { const r = s.getBoundingClientRect(); return Math.min(r.bottom, b.bottom) - Math.max(r.top, b.top); }), most = Math.max(...seen); return seen.findIndex(x => x > most - 1) + 1; };
  function menu(box, { pick }) {
    const choice = html("select", { class: "pagechoice", "aria-label": "Which pages the list shows", onchange: () => pick(choice.value === "" ? null : choice.value === "here" ? "here" : Number(choice.value)) });
    const back = html("button", { type: "button", class: "pageall", hidden: true, onclick: () => { pick(null); choice.focus(); } }, "All pages");
    box.replaceChildren(choice, back);
    function say({ pages, of, only, here }) {
      const many = n => of(n) ? ` (${of(n)})` : "", words = [["", "All pages"], ["here", `This page: ${here}${many(here)}`], ...Array.from({ length: pages }, (_, i) => [String(i + 1), `Page ${i + 1}${many(i + 1)}`])];
      if (choice.options.length !== words.length) choice.replaceChildren(...words.map(([value]) => html("option", { value })));
      words.forEach(([, text], i) => { const o = choice.options[i]; if (o.textContent !== text) o.textContent = text; o.disabled = i > 1 && !of(i - 1); });
      choice.value = only == null ? "" : String(only); back.hidden = only == null; box.classList.toggle("some", only != null);
    }
    return { say };
  }
  return { menu, at, number };
})();
if (typeof module !== "undefined") module.exports = PAGES;
