"""Kiểm toán các file sẽ commit. Không in câu nào từ corpus; không mở corpus/external."""
import ast, json, re, subprocess, sys, tempfile
from fnmatch import fnmatch
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
IGNORE = (ROOT / ".gitignore").read_text(encoding="utf-8").split()
def ignored(p):
    r = p.relative_to(ROOT)
    return any(x.endswith("/") and any(fnmatch(d, x[:-1]) for d in r.parts[:-1]) or fnmatch(r.as_posix(), x) for x in IGNORE)
def walk(d):  # không đi vào thư mục bị chặn
    for p in sorted(d.iterdir()):
        if p.is_dir() and p.name != ".git" and not ignored(p / "x"): yield from walk(p)
        elif p.is_file() and not ignored(p) and p.name != ".DS_Store": yield p
FILES = list(walk(ROOT))
TEXT = {p: p.read_text(encoding="utf-8") for p in FILES if p.suffix not in (".gz", ".png", ".jpg", ".jpeg", ".webp", ".ico") and "uv.lock" != p.name}
rel = lambda p: p.relative_to(ROOT).as_posix()
bad = []

# 1. dấu vết máy cá nhân, bí mật
PRIVATE = re.compile("/" + r"Users/\w+|/home/\w+/|[A-Z]:\\Users|/private/" + r"tmp|[\w.+-]+@[\w-]+\.(?:com|org|net|vn)\b|(?:api[_-]?key|secret|token)\s*=\s*['\"]\w{12,}", re.I)
for p, s in TEXT.items():
    bad += [f"{rel(p)}:{s[:m.start()].count(chr(10)) + 1} đường dẫn riêng/bí mật" for m in PRIVATE.finditer(s)
            if not (p.name == "THIRD_PARTY_NOTICES.md" and "@" in m[0])]  # email tác giả trong thông báo bản quyền, phải giữ nguyên văn

# 2. import thừa
for p, s in TEXT.items():
    if p.suffix != ".py" or p.name == "__init__.py":
        continue
    tree = ast.parse(s)
    names = {(a.asname or a.name).split(".")[0]: n.lineno for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names if a.name != "*"}
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    bad += [f"{rel(p)}:{line} import thừa: {n}" for n, line in names.items() if n not in used]

# 3. trùng 8 từ liên tiếp với bài trong corpus của dự án
norm = lambda s: re.findall(r"[a-z0-9']+", s.lower().replace("’", "'"))
grams = lambda w, n=8: {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}
mine = {p: set().union(*(grams(norm(x)) for x in re.split(r"[\"\n]", s))) for p, s in TEXT.items()}
want = set().union(*mine.values()); leaked = set()
with open(ROOT / "corpus/annotated_edits_v1.jsonl", encoding="utf-8") as f:
    for r in map(json.loads, f):
        for k in ("essay_text", "upgraded_text"):
            leaked |= grams(norm(r[k] or "")) & want
for p, g in mine.items():
    if g & leaked:
        bad.append(f"{rel(p)} trùng corpus: {len(g & leaked)} cụm 8 từ")
        if "--show-own" in sys.argv: print(p.name, [x for x in sorted(g & leaked)][:6])

# 4. CLI
with tempfile.TemporaryDirectory() as d:
    e = Path(d) / "e.txt"; e.write_text("The goverment acts. " + "People value clean cities. " * 70, encoding="utf-8")
    for fmt in ("json", "text"):
        r = subprocess.run([sys.executable, "-W", "error::SyntaxWarning", "-m", "linter", str(e), "--format", fmt], cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 1 or r.stderr: bad.append(f"CLI --format {fmt}: exit {r.returncode}, stderr {r.stderr[:200]!r}")
        if fmt == "json": json.loads(r.stdout)

bad += [f".gitignore thiếu {x}" for x in ("corpus/", "work/", ".venv/") if x not in IGNORE]
print(f"{len(FILES)} file đã quét, {len(bad)} vấn đề"); print("\n".join(bad))
sys.exit(bool(bad))
