from pathlib import Path

p = (
    Path("template.html")
    .read_text("utf-8-sig")
    .replace("__POSTER__", Path("poster.js").read_text("utf-8-sig"))
    .replace("__BOARD__", Path("viewer.json").read_text("utf8"))
)
Path("Orbit.html").write_text(p, "utf8")
Path("temp.js").write_text(p.split("<script>")[1].split("</script>")[0], "utf8")
