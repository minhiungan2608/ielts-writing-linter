// Bỏ kiểu TypeScript bằng công cụ có sẵn trong Node (>= 22.13): không cần cài gói nào.
import { copyFileSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { stripTypeScriptTypes } from "node:module";

const src = new URL("./src/", import.meta.url);
const dist = new URL("./dist/", import.meta.url);
mkdirSync(dist, { recursive: true });
for (const f of readdirSync(src).filter((x) => x.endsWith(".ts"))) {
  const js = stripTypeScriptTypes(readFileSync(new URL(f, src), "utf8")).replace(/(from\s+"\.\/[\w-]+)\.ts"/g, '$1.js"').replace(/[ \t]+$/gm, "");
  writeFileSync(new URL(f.replace(/\.ts$/, ".js"), dist), js);
}
// gói js/ phát hành riêng nên mang theo giấy phép từ gốc repo
for (const f of ["LICENSE", "THIRD_PARTY_NOTICES.md"]) copyFileSync(new URL(`../${f}`, import.meta.url), new URL(f, dist));
console.log("js/dist đã dựng xong");
