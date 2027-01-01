/* The words of a script in the language of the page. Used by all pages of the site, and by the page that checks a paper when it stands alone.
   T('{1} of {2}', 3, 12)   always a whole sentence, with {1}, {2} for what changes: other languages have another order. Two forms: n === 1 ? T('{1} figure', n) : T('{1} figures', n)
   A page in another language has its lines in SAID, put in by site/lang.py; without a line: the English. "button|Right": the same word with another meaning. */
const TONGUE = typeof document === "undefined" || !document.documentElement ? "en" : document.documentElement.lang.slice(0, 2), UP = typeof document === "undefined" || !document.documentElement ? "" : document.documentElement.dataset.up || "";
const T = (key, ...a) => {
  let said = typeof SAID === 'object' && SAID[key] || key.replace(/^[a-z ]+\|/, '');
  if (Array.isArray(said)) said = said[(TONGUE === 'fr' ? a[0] < 2 : a[0] === 1) ? 0 : 1];
  return said.replace(/\{(\d)\}/g, (_, i) => typeof a[i - 1] === 'number' ? a[i - 1].toLocaleString(TONGUE) : a[i - 1]);
};
if (typeof module !== "undefined") module.exports = T;
