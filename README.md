# MiniPOS — AI Agent Prompts

> This folder contains structured prompts for AI coding agents to help build the MiniPOS system.

## Files

| File                   | Purpose                                          |
| ---------------------- | ------------------------------------------------ |
| `SYSTEM_PROMPT.md`     | Project context, tech stack, conventions, rules   |
| `CODE_GENERATION.md`   | Per-module prompts to generate backend/frontend code |
| `TASK_BREAKDOWN.md`    | Planning prompts for sprints, tasks, bug fixes    |
| `TESTING.md`           | Prompts to generate unit and integration tests    |

## Quick Start

### Step 1 — Always load context first

Every AI agent session should start with `SYSTEM_PROMPT.md` loaded as context. This gives the agent your project structure, conventions, and tech stack.

**Claude Code:**
```bash
# Add as project instructions
cat prompts/SYSTEM_PROMPT.md
# Then paste your task prompt
```

**Cursor:**
- Add `SYSTEM_PROMPT.md` to your `.cursorrules` or reference it in chat
- Then paste the specific module prompt

**Other agents:**
- Paste `SYSTEM_PROMPT.md` content first, then your specific prompt

### Step 2 — Generate code module by module

Follow this order:
1. Project scaffolding (backend → frontend → mobile)
2. Auth module
3. Product module
4. Supplier module
5. Customer module
6. Inventory module
7. Payment & Receipt module
8. Dashboard

### Step 3 — Test each module

After generating code for a module, use `TESTING.md` prompts to generate tests.

### Step 4 — Plan your weeks

Use `TASK_BREAKDOWN.md` sprint planning prompt at the start of each week.

## Tips

- **Don't generate everything at once** — one module at a time
- **Review all generated code** — AI makes mistakes, especially with async Python
- **Commit after each working module** — use conventional commits
- **Update SYSTEM_PROMPT.md** as the project evolves — add new conventions, patterns