"""Рендер Mermaid-диаграмм в PNG через сервис mermaid.ink."""
import base64
import pathlib
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "diagrams"

DIAGRAMS = {
    "er": (ROOT / "docs" / "diagrams" / "er.mmd", 1800),
    "logical": (ROOT / "docs" / "diagrams" / "logical.mmd", 2400),
    "architecture": (ROOT / "docs" / "diagrams" / "architecture.mmd", 2000),
    "status": (ROOT / "docs" / "diagrams" / "status.mmd", 1600),
}


def render(name: str, source: pathlib.Path, width: int) -> None:
    text = source.read_text(encoding="utf-8")
    payload = base64.urlsafe_b64encode(text.encode("utf-8")).decode("ascii")
    url = f"https://mermaid.ink/img/{payload}?bgColor=white&type=png&width={width}"
    target = OUT / f"{name}.png"
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
    )
    last_error = None
    for attempt in range(1, 5):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                data = response.read()
            if not data.startswith(b"\x89PNG"):
                raise RuntimeError(f"{name}: сервис вернул не PNG: {data[:80]!r}")
            target.write_bytes(data)
            print(f"{target.name}: {len(data) // 1024} КБ")
            return
        except Exception as exc:  # noqa: BLE001 - повторные попытки к внешнему сервису
            last_error = exc
            print(f"{name}: попытка {attempt} не удалась: {exc}")
            time.sleep(4 * attempt)
    raise SystemExit(f"Не удалось отрисовать {name}: {last_error}")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (source, width) in DIAGRAMS.items():
        render(name, source, width)
