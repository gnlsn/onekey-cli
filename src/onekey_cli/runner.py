"""Safe subprocess runner with dry-run mode, output truncation, and history."""

from dataclasses import dataclass, field
import subprocess
from typing import List, Optional, Tuple


@dataclass
class RunResult:
    command: str
    exit_code: int
    output: str
    truncated: bool = False
    omitted_lines: int = 0
    dry_run: bool = False


def truncate_lines(text: str, max_lines: Optional[int]) -> Tuple[str, bool, int]:
    """Keep output concise so mouth-stick and switch users avoid long scroll walls."""
    if max_lines is None or max_lines <= 0:
        return text, False, 0
    lines = text.splitlines()
    if len(lines) <= max_lines:
        return text, False, 0
    omitted = len(lines) - max_lines
    kept = "\n".join(lines[:max_lines])
    return f"{kept}\n... ({omitted} more lines omitted; pass --max-lines 0 for full output)", True, omitted


@dataclass
class CommandRunner:
    """Executes shell commands safely and records a session history."""

    max_lines: int = 40
    history: List[RunResult] = field(default_factory=list)

    def run(
        self,
        command: str,
        dry_run: bool = False,
        max_lines: Optional[int] = None,
        timeout: int = 60,
    ) -> RunResult:
        effective_max = self.max_lines if max_lines is None else max_lines
        if dry_run:
            res = RunResult(
                command=command,
                exit_code=0,
                output=f"[DRY-RUN] Would execute: {command}",
                dry_run=True,
            )
            self.history.append(res)
            return res

        try:
            proc = subprocess.run(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                check=False,
            )
            raw_out = (proc.stdout or "").rstrip()
            trimmed, truncated, omitted = truncate_lines(raw_out, effective_max)
            res = RunResult(
                command=command,
                exit_code=proc.returncode,
                output=trimmed,
                truncated=truncated,
                omitted_lines=omitted,
            )
        except subprocess.TimeoutExpired:
            res = RunResult(
                command=command,
                exit_code=124,
                output=f"[TIMEOUT] Command exceeded {timeout} seconds: {command}",
            )
        except OSError as exc:
            res = RunResult(
                command=command,
                exit_code=1,
                output=f"[ERROR] Failed to execute command: {exc}",
            )
        self.history.append(res)
        return res
