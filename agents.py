from __future__ import annotations

from dataclasses import dataclass
import shutil
import subprocess


class AgentError(RuntimeError):
    """Raised when an agent cannot complete a diagram edit."""


@dataclass(frozen=True)
class AgentResult:
    source: str
    raw_output: str


class DiagramAgent:
    name = "Base agent"

    def edit_diagram(self, source: str, instruction: str) -> AgentResult:
        raise NotImplementedError


class CodexCliAgent(DiagramAgent):
    name = "OpenAI Codex CLI"

    def __init__(self, command: str = "codex", timeout_seconds: int = 120) -> None:
        self.command = command
        self.timeout_seconds = timeout_seconds

    @property
    def available(self) -> bool:
        return shutil.which(self.command) is not None

    def edit_diagram(self, source: str, instruction: str) -> AgentResult:
        if not self.available:
            raise AgentError(
                f"`{self.command}` was not found on PATH. Install or configure Codex CLI first."
            )

        prompt = self._build_prompt(source, instruction)
        try:
            completed = subprocess.run(
                [self.command, "exec", prompt],
                check=False,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
            )
        except subprocess.TimeoutExpired as exc:
            raise AgentError("Codex CLI timed out while editing the diagram.") from exc
        except OSError as exc:
            raise AgentError(f"Could not start Codex CLI: {exc}") from exc

        raw_output = (completed.stdout or "").strip()
        if completed.returncode != 0:
            detail = (completed.stderr or raw_output or "No error details returned.").strip()
            raise AgentError(f"Codex CLI failed: {detail}")

        edited_source = _extract_d2(raw_output)
        if not edited_source:
            raise AgentError("Codex CLI did not return D2 source.")

        return AgentResult(source=edited_source, raw_output=raw_output)

    @staticmethod
    def _build_prompt(source: str, instruction: str) -> str:
        return f"""You are editing a D2 diagram.

Return only complete D2 source. Do not include Markdown fences, commentary, or explanations.

User request:
{instruction.strip()}

Current D2 source:
{source.strip()}
"""


def _extract_d2(raw_output: str) -> str:
    output = raw_output.strip()
    if output.startswith("```"):
        lines = output.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        output = "\n".join(lines).strip()
    return output


AGENTS: dict[str, DiagramAgent] = {
    CodexCliAgent.name: CodexCliAgent(),
}
