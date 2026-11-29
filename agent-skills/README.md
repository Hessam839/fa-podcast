# Agent skills for fa-podcast

Two skills, in the common `SKILL.md` format (YAML front-matter + markdown):

| skill | use |
|---|---|
| `persian-audio-podcast/` | Persian text → harakat → TTS → mixed episode, pronunciation QA by ear |
| `original-serial-writing/` | writing a long original Persian audio serial in the format the pipeline expects |

They assume this repository is checked out; paths in the skills are relative to the repo root.

## Install

**Claude Code**
```bash
mkdir -p ~/.claude/skills && cp -r agent-skills/persian-audio-podcast agent-skills/original-serial-writing ~/.claude/skills/
```
(or per project: `.claude/skills/` inside your project)

**Hermes Agent**
```bash
cp -r agent-skills/persian-audio-podcast agent-skills/original-serial-writing "$HERMES_HOME/skills/creative/"
```

**Codex / other agents**: put the folders where the agent loads skills, or reference the
`SKILL.md` files from `AGENTS.md`:
```md
- Persian podcast work: follow agent-skills/persian-audio-podcast/SKILL.md
- Writing the serial: follow agent-skills/original-serial-writing/SKILL.md
```

## Secrets
Skills and code never contain keys. Export the env vars named by `key_env` in your config
(e.g. `LLM_API_KEY`, `TTS_API_KEY`) before running the pipeline.
