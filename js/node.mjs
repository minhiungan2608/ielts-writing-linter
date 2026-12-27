// Tiện ích cho Node. Chạy trực tiếp: đọc JSONL [text, task] từ stdin, in mỗi kết quả một dòng.
import { readFileSync } from "node:fs";
import { createInterface } from "node:readline";
import { decodeData, Linter } from "./dist/index.js";

export const loadLocal = async () => new Linter(await decodeData(new Uint8Array(readFileSync(new URL("./assets/linter-data.json.gz", import.meta.url)))));

if (process.argv[1] === import.meta.filename) {
  const linter = await loadLocal();
  for await (const line of createInterface({ input: process.stdin })) {
    if (line) {
      const [text, task] = JSON.parse(line);
      process.stdout.write(JSON.stringify({ ...linter.lint(text, task), tokens: linter.tokens(text) }) + "\n");
    };
  }
}
