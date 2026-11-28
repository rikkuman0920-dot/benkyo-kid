// 分析に使う一覧（単元・基礎・まちがいの種類）を index.html から出す：node parent-task/dump_meta.js
const fs = require("fs"), path = require("path"), vm = require("vm");
const html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8");
const js = html.match(/<script>([\s\S]*)<\/script>/)[1];
const body = js.slice(0, js.indexOf("/* ---------- 起動"));
const el = () => ({ lastChild: {}, append() {}, prepend() {}, replaceChildren() {}, setAttribute() {}, addEventListener() {}, classList: { toggle() {} }, querySelectorAll: () => [], querySelector: () => null, style: {}, dataset: {} });
const ctx = { console, localStorage: { getItem: () => null, setItem() {} }, document: { createElement: el, createTextNode: () => ({}), getElementById: () => el(), querySelectorAll: () => [], documentElement: {} }, window: { addEventListener() {}, scrollTo() {} }, navigator: { onLine: true }, getComputedStyle: () => ({ getPropertyValue: () => "" }) };
vm.createContext(ctx);
vm.runInContext(body + ";globalThis.__M = { UNITS, SKILLS, PATHS, KINDS, KIND_TIP };", ctx);
const M = ctx.__M;
const out = {
  kinds: M.KINDS,
  units: Object.fromEntries(Object.keys(M.UNITS).map(u => [u, { name: M.UNITS[u].name, subject: M.UNITS[u].subject, skills: M.PATHS[u] || [] }])),
  skills: Object.fromEntries(Object.keys(M.SKILLS).map(k => [k, { name: M.SKILLS[k].name, when: M.SKILLS[k].when }]))
};
console.log(JSON.stringify(out, null, 1));
