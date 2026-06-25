#!/usr/bin/env python3
"""Run Claude Code CLI in print mode with safe defaults."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Wrapper for low-waste Claude Code CLI print-mode calls."
    )
    parser.add_argument("--prompt", required=True, help="Prompt to send to Claude.")
    parser.add_argument("--model", default="haiku", help="Model alias or full model name.")
    parser.add_argument(
        "--effort",
        choices=["low", "medium", "high", "xhigh", "max"],
        default="low",
        help="Claude Code effort level. Ultracode is set with --ultracode, not here.",
    )
    parser.add_argument("--turns", type=int, default=1, help="Value for --max-turns.")
    parser.add_argument(
        "--budget",
        type=float,
        default=0.05,
        help="Value for --max-budget-usd. Too-low caps can fail after startup overhead.",
    )
    parser.add_argument(
        "--tools",
        default="",
        help='Value for --tools. Empty string disables built-in tools; use "default" or a comma list to allow tools.',
    )
    parser.add_argument(
        "--allow-mcp",
        action="store_true",
        help="Do not block MCP tools. By default MCP is blocked for pure consult calls.",
    )
    parser.add_argument("--resume", help="Resume a session by ID or name.")
    parser.add_argument(
        "--continue-session",
        action="store_true",
        help="Continue the most recent session in the current directory.",
    )
    parser.add_argument(
        "--fork-session",
        action="store_true",
        help="Fork the session when used with --resume or --continue-session.",
    )
    parser.add_argument("--name", help="Name this Claude Code session.")
    parser.add_argument("--system-prompt", help="Replace Claude Code system prompt.")
    parser.add_argument(
        "--append-system-prompt",
        help="Append to Claude Code's default system prompt.",
    )
    parser.add_argument(
        "--disable-slash-commands",
        action="store_true",
        help="Disable slash commands and skills for a lower-noise call.",
    )
    parser.add_argument(
        "--no-session-persistence",
        action="store_true",
        help="Disable transcript persistence. Do not use if you may resume later.",
    )
    parser.add_argument(
        "--safe-mode",
        action="store_true",
        help="Start Claude Code with customizations disabled while preserving auth.",
    )
    parser.add_argument(
        "--ultrathink",
        action="store_true",
        help="Prefix prompt with the ultrathink keyword for one-turn deeper reasoning.",
    )
    parser.add_argument(
        "--ultracode",
        action="store_true",
        help="Enable Claude Code ultracode via --settings and prefix prompt if needed.",
    )
    parser.add_argument(
        "--settings",
        help="Path or JSON string for --settings. Cannot be combined with --ultracode.",
    )
    parser.add_argument(
        "--json-schema",
        help="JSON schema string for Claude Code structured output validation.",
    )
    parser.add_argument(
        "--result-only",
        action="store_true",
        help="Print only the result field to stdout.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the command JSON and exit without calling Claude.",
    )
    parser.add_argument(
        "--cwd",
        default=".",
        help="Working directory for the Claude call. Resume lookup is directory-scoped.",
    )
    return parser


def build_command(args: argparse.Namespace) -> list[str]:
    if args.resume and args.continue_session:
        raise SystemExit("Use either --resume or --continue-session, not both.")
    if args.ultracode and args.settings:
        raise SystemExit("Use either --ultracode or --settings, not both.")

    prompt = args.prompt
    if args.ultrathink and "ultrathink" not in prompt.lower():
        prompt = f"ultrathink: {prompt}"
    if args.ultracode and "ultracode" not in prompt.lower():
        prompt = f"ultracode: {prompt}"

    cmd = ["claude", "-p", "--output-format", "json"]

    if args.resume:
        cmd.extend(["--resume", args.resume])
    if args.continue_session:
        cmd.append("--continue")
    if args.fork_session:
        cmd.append("--fork-session")
    if args.name:
        cmd.extend(["--name", args.name])
    if args.safe_mode:
        cmd.append("--safe-mode")

    cmd.extend(["--model", args.model])
    cmd.extend(["--effort", args.effort])
    cmd.extend(["--max-turns", str(args.turns)])
    cmd.extend(["--max-budget-usd", f"{args.budget:.4f}"])
    cmd.extend(["--tools", args.tools])

    if not args.allow_mcp:
        cmd.extend(["--disallowedTools", "mcp__*", "--strict-mcp-config"])
    if args.system_prompt:
        cmd.extend(["--system-prompt", args.system_prompt])
    if args.append_system_prompt:
        cmd.extend(["--append-system-prompt", args.append_system_prompt])
    if args.disable_slash_commands:
        cmd.append("--disable-slash-commands")
    if args.no_session_persistence:
        cmd.append("--no-session-persistence")
    if args.ultracode:
        cmd.extend(["--settings", '{"ultracode":true}'])
    elif args.settings:
        cmd.extend(["--settings", args.settings])
    if args.json_schema:
        cmd.extend(["--json-schema", args.json_schema])

    cmd.append(prompt)
    return cmd


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    cmd = build_command(args)
    cwd = Path(args.cwd).resolve()

    if args.dry_run:
        print(json.dumps({"cwd": str(cwd), "command": cmd}, indent=2))
        return 0

    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        text=True,
        encoding="utf-8",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        sys.stderr.write(proc.stderr)
        sys.stderr.write(proc.stdout)
        return proc.returncode or 1

    if args.result_only and not payload.get("is_error"):
        print(payload.get("result", ""))
    else:
        print(json.dumps(payload, indent=2, sort_keys=True))

    if proc.stderr:
        sys.stderr.write(proc.stderr)

    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
