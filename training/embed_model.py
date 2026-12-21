"""Вставляет training/model.json в index.html (тег <script id="modelData">)."""
import pathlib, re
root = pathlib.Path(__file__).resolve().parent.parent
html = (root / "index.html").read_text(encoding="utf-8")
model = (root / "training" / "model.json").read_text(encoding="utf-8")
new, n = re.subn(r'(<script type="application/json" id="modelData">).*?(</script>)',
                 lambda m: m.group(1) + model + m.group(2), html, count=1, flags=re.S)
assert n == 1, "не нашёл <script id=modelData> в index.html"
(root / "index.html").write_text(new, encoding="utf-8")
print("model embedded:", len(model), "bytes")
