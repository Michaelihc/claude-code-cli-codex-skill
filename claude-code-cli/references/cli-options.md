# Claude Code CLI Options Reference

Updated as of June 25, 2026.

This reference is for Codex agents delegating work to the local `claude` command. It summarizes current Claude Code behavior that is easy to misremember and links to official sources.

## Source Of Truth

- CLI reference: https://code.claude.com/docs/en/cli-reference
- Sessions: https://code.claude.com/docs/en/sessions
- Model configuration: https://code.claude.com/docs/en/model-config
- Dynamic workflows and ultracode: https://code.claude.com/docs/en/workflows
- Skills reference: https://code.claude.com/docs/en/skills

Also run:

```powershell
claude --version
claude --help
claude auth status --text
```

The docs note that `claude --help` may not list every flag. When local help and docs differ, prefer a small dry run with `--max-budget-usd` and JSON output before relying on the flag.

## Print Mode Defaults

Use print mode for deterministic agent-to-agent calls:

```powershell
claude -p --output-format json --model haiku --effort low --max-turns 1 --max-budget-usd 0.05 --tools "" --disallowedTools "mcp__*" --strict-mcp-config "Reply with exactly: ok"
```

Important flags:

- `-p`, `--print`: run a non-interactive query and exit.
- `--output-format json`: return one JSON result object.
- `--output-format stream-json --verbose`: stream events for long-running calls.
- `--input-format stream-json`: accept streamed input.
- `--json-schema`: validate the final output against a JSON schema in print mode.
- `--max-turns`: cap agentic turns in print mode. Hitting the cap is an error, not success.
- `--max-budget-usd`: cap API spend in print mode. Claude Code startup/cache overhead can exceed tiny caps.
- `--no-session-persistence`: prevent transcripts and resume. Use only when the call will never need follow-up.

## Model And Effort

Current model aliases include:

- `haiku`: fast and efficient for small tasks.
- `sonnet`: daily coding tasks.
- `opus`: complex reasoning tasks.
- `fable`: hardest and longest-running tasks when available.
- `best`: Fable 5 when available, otherwise latest Opus.
- `opusplan`: Opus during plan mode, then Sonnet for execution.
- `sonnet[1m]` and `opus[1m]`: request 1M context when available.

Use `--model <alias-or-name>` for one session. Read `modelUsage` from JSON output to see what actually ran.

Effort levels for `--effort` are `low`, `medium`, `high`, `xhigh`, and `max`. Available levels depend on the model. The environment variable `CLAUDE_CODE_EFFORT_LEVEL` can override other settings.

`ultracode` is not an `--effort` value. It is a Claude Code setting that uses `xhigh` plus dynamic workflow orchestration. Enable it with `/effort ultracode` in an interactive session or with inline settings in print mode:

```powershell
claude -p --settings '{"ultracode":true}' --output-format json "ultracode: ..."
```

`ultrathink` is a one-turn keyword. Include it anywhere in the prompt to request deeper reasoning for that turn without changing the API effort level. Other phrases like "think hard" are ordinary prompt text.

## Sessions

Use persistence for multi-turn delegation:

```powershell
$json = claude -p --output-format json --model sonnet --effort high --max-turns 5 --max-budget-usd 0.30 "Start."
$sid = ($json | ConvertFrom-Json).session_id
claude -p --resume $sid --output-format json --max-turns 5 --max-budget-usd 0.30 "Continue."
```

Rules:

- Run resume commands from the same project directory where the session started.
- Print-mode and Agent SDK sessions do not appear in the session picker, but can be resumed by ID.
- `--continue` resumes the most recent conversation in the current directory.
- `--resume <name-or-id>` resumes a named session or session ID.
- `--fork-session` branches when resuming or continuing.
- `--name <name>` makes interactive sessions easier to find and can be used for direct resume.

## Tools, Permissions, And MCP

`--tools ""` disables built-in tools. It does not remove MCP tools. To block MCP for a pure answer call, add one of:

```powershell
--disallowedTools "mcp__*"
--strict-mcp-config
```

Use `--tools "Bash,Read,Edit"` or narrower allowlists only when Claude must inspect or edit files. Use `--allowedTools` for commands that can run without permission prompts. Use `--disallowedTools` for hard denials inside the CLI context.

Avoid `--dangerously-skip-permissions` in delegated calls unless the user explicitly requested that risk. Prefer `--permission-mode plan`, `auto`, `acceptEdits`, or explicit tool limits.

## Bare, Safe Mode, And Slash Commands

- `--safe-mode`: disables customizations such as CLAUDE.md, skills, plugins, hooks, MCP servers, custom commands, and output styles while preserving auth and built-in behavior. Good for troubleshooting a broken environment.
- `--bare`: minimal mode that skips discovery and startup work. On Claude Code 2.1.191 local help says Anthropic auth is strictly `ANTHROPIC_API_KEY` or `apiKeyHelper`; saved OAuth/keychain auth is not read. Avoid it when the machine only has subscription login.
- `--disable-slash-commands`: disables all skills and commands for the session. Useful for low-noise one-shot consults, but do not use it when invoking Claude Code skills or workflows by slash command.

## Ultracode And Dynamic Workflows

Use dynamic workflows when the task needs many agents, cross-checking, broad audits, migrations, or repeatable orchestration. Trigger options:

```text
ultracode: audit every API endpoint under src/routes for missing auth checks
```

or in an interactive Claude Code session:

```text
/effort ultracode
```

Facts to preserve:

- A prompt containing `ultracode` opts a single task into workflow generation.
- `/effort ultracode` lets Claude decide for every substantive task in that session.
- Ultracode resets when a new session starts.
- In print mode and the Agent SDK, workflow runs start without interactive approval prompts.
- Workflow subagents inherit the session tool allowlist. Shell commands, web fetches, and MCP tools still follow permission rules.
- `/deep-research <question>` is the bundled workflow for cited research when WebSearch is available.

## Background Sessions

Use background sessions when Claude should work while Codex continues:

```powershell
claude --bg "investigate the flaky login test"
claude agents --json
claude logs <id>
claude attach <id>
claude stop <id>
claude respawn <id>
claude rm <id>
```

Use a background session for long coding tasks, broad investigation, or work that benefits from an interactive attach later. Use print mode for bounded Q&A or scripted validation.

## Specialized Commands

- `claude ultrareview [target] --json`: cloud-hosted multi-agent code review for a branch, PR number, or target.
- `claude --advisor opus|sonnet|fable`: enable the server-side advisor tool for the session when available.
- `claude --remote "task"` and `claude --teleport`: bridge local and web sessions when appropriate.

These are higher-friction than print mode. Check current docs and local `--help` before automating them.
