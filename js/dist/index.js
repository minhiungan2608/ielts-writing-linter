import { Linter } from "./engine.js";


export { Linter, resolveOverlaps } from "./engine.js";


/** Giải nén file dữ liệu. Nhận cả bản đã được server tự giải nén. */
export async function decodeData(bytes                         )                      {
  const zipped = bytes[0] === 0x1f && bytes[1] === 0x8b;
  const body = new Blob([bytes]).stream();
  return new Response(zipped ? body.pipeThrough(new DecompressionStream("gzip")) : body).json();
}

/** Tải dữ liệu qua HTTP rồi trả về linter đã khởi động xong. */
export async function loadLinter(url              )                  {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`Không tải được dữ liệu linter: HTTP ${r.status}`);
  return new Linter(await decodeData(new Uint8Array(await r.arrayBuffer())));
}
