from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import subprocess
import tempfile


DIAGRAMS_DIR = Path("diagrams")
DEFAULT_DIAGRAM = """direction: right

user: User
app: Vibeogram
agent: Codex CLI
d2: D2 renderer

user -> app: describes change
app -> agent: codex exec
agent -> app: revised D2 source
app -> d2: render SVG
d2 -> user: preview
"""
NEW_DIAGRAM_TEMPLATE = """hello: Hello
world: World

hello -> world: vibes
"""


@dataclass(frozen=True)
class RenderResult:
    svg: str | None = None
    error: str | None = None


@dataclass(frozen=True)
class ExportResult:
    data: bytes | None = None
    error: str | None = None


def ensure_diagrams_dir() -> None:
    DIAGRAMS_DIR.mkdir(exist_ok=True)
    if not list_diagrams():
        save_diagram("getting-started", DEFAULT_DIAGRAM)


def list_diagrams() -> list[str]:
    if not DIAGRAMS_DIR.exists():
        return []
    return sorted(path.stem for path in DIAGRAMS_DIR.glob("*.d2"))


def diagram_path(name: str) -> Path:
    safe_name = sanitize_diagram_name(name)
    if not safe_name:
        raise ValueError("Diagram name cannot be empty.")
    return DIAGRAMS_DIR / f"{safe_name}.d2"


def load_diagram(name: str) -> str:
    return diagram_path(name).read_text(encoding="utf-8")


def save_diagram(name: str, source: str) -> Path:
    ensure_target_dir()
    path = diagram_path(name)
    path.write_text(source.rstrip() + "\n", encoding="utf-8")
    return path


def create_diagram(name: str) -> Path:
    path = diagram_path(name)
    if path.exists():
        raise ValueError(f"`{path.stem}` already exists.")
    return save_diagram(path.stem, NEW_DIAGRAM_TEMPLATE)


def delete_diagram(name: str) -> None:
    path = diagram_path(name)
    if not path.exists():
        raise ValueError(f"`{path.stem}` does not exist.")
    path.unlink()


def sanitize_diagram_name(name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_.-]+", "-", name.strip().lower())
    return slug.strip(".-")


def render_d2(source: str) -> RenderResult:
    exported = export_d2(source, "svg")
    if exported.error:
        return RenderResult(error=exported.error)
    if not exported.data:
        return RenderResult(error="D2 did not produce an SVG.")
    return RenderResult(svg=exported.data.decode("utf-8"))


def export_d2(source: str, file_format: str) -> ExportResult:
    if file_format not in {"svg", "png"}:
        return ExportResult(error=f"Unsupported export format: {file_format}")

    with tempfile.TemporaryDirectory() as tmpdir:
        source_path = Path(tmpdir) / "diagram.d2"
        output_path = Path(tmpdir) / f"diagram.{file_format}"
        source_path.write_text(source, encoding="utf-8")

        try:
            completed = subprocess.run(
                ["d2", "--layout=dagre", str(source_path), str(output_path)],
                check=False,
                capture_output=True,
                env=d2_env(),
                text=True,
                timeout=30,
            )
        except FileNotFoundError:
            return ExportResult(error="The `d2` CLI was not found on PATH.")
        except subprocess.TimeoutExpired:
            return ExportResult(error="D2 rendering timed out.")
        except OSError as exc:
            return ExportResult(error=f"Could not run D2: {exc}")

        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout or "Unknown D2 error.").strip()
            return ExportResult(error=detail)
        if not output_path.exists():
            return ExportResult(error=f"D2 did not produce a {file_format.upper()} file.")

        return ExportResult(data=output_path.read_bytes())


def ensure_target_dir() -> None:
    DIAGRAMS_DIR.mkdir(exist_ok=True)


def d2_env() -> dict[str, str]:
    env = os.environ.copy()
    if env.get("DEBUG", "").lower() not in {"", "0", "1", "false", "true"}:
        env["DEBUG"] = "false"
    return env
