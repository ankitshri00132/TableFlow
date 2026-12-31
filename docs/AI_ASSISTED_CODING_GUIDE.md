# Your first AI-assisted coding project — quick beginner guide

You are still the engineer. Codex and Claude Code are helpers that can read a repository, plan work, edit files and run commands/tests when their environment allows. Your job is to specify the outcome, approve the design, understand the code, verify it runs, and decide what is ready. Using an AI coding assistant is different from adding AI to TableFlow; the app itself will have no AI until later.

## 1. What are these Markdown documents?

| File | What it does |
| --- | --- |
| README.md | Navigation and later real setup/run instructions |
| AGENTS.md | Durable repository rules for Codex and other agents |
| CLAUDE.md | Claude Code project context; points to same rules |
| docs/PRODUCT.md | What the restaurant needs and business rules |
| docs/ARCHITECTURE.md | How data/modules/API/payment should work |
| docs/DESIGN.md | What guests and staff screens should look/do |
| docs/PLAN.md | Milestones and tasks in order |
| docs/ACCEPTANCE.md | How we prove the software works |
| STATUS.md | Actual progress and what remains |
| Optional SKILL.md | Reusable reservation/payment review checklist, not needed to begin |

A Markdown file is just plain text with headings, lists and code blocks. AGENTS.md is a repository convention recognized by Codex; CLAUDE.md is project context for Claude Code. Other files are documentation; tell the agent to read them. A skill packages a reusable workflow, and MCP is a way to expose external tools/data. Neither is mandatory on day one. Resist installing many plugins or complex skills before you have a reason.

Official reading: [Codex prompting guide](https://developers.openai.com/cookbook/examples/codex/prompting/readme), [Codex iterative workflows](https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex), [Claude Code overview](https://code.claude.com/docs/en/overview), [OpenAI skills concepts](https://developers.openai.com/plugins/concepts/skills).

## 2. Set up your repo when you're ready

1. Download the starter ZIP and extract its contents into a new empty folder, for example TableFlow. Make sure README.md and AGENTS.md are at the project root. Leave other projects alone.
2. Install or have available Git, an editor, Docker/Compose, a supported Python version and Node.js LTS. Check the relevant official setup instructions on your OS, and let the agent propose compatible versions for the actual scaffold.
3. Open a terminal in the project folder. Check the directory, initialize version control and make a baseline commit of the documentation.

```bash
git init
git add README.md AGENTS.md CLAUDE.md STATUS.md docs
git commit -m "docs: add TableFlow product and engineering specification"
```

If Git asks to configure your identity, configure your own chosen name/email; don't paste credentials into prompts. Create a private remote repository later if you'd like to sync, not required for local work. Use git status before edits; git diff to inspect changes; small commits you review. Don't ask for git reset --hard or database deletion just to fix a bug.

4. Open that repository in your chosen coding assistant (Codex app, IDE/CLI or Claude Code). Confirm it can read the actual project directory. Attach individual files only if the agent cannot read the repo; use explicit references.
5. Review permission prompts. Allow relevant local reads/writes within the repo and routine local tests when appropriate. Stop and review installations, secret access, network use, destructive commands, payments, or deployment. Default to local fake data and never share live credentials.

## 3. Your first message — plan only

Paste this into your coding assistant after your own review:

```text
I am building TableFlow and this is my first AI-assisted coding project.
Read AGENTS.md, docs/PRODUCT.md, docs/ARCHITECTURE.md, docs/DESIGN.md,
docs/PLAN.md, docs/ACCEPTANCE.md and STATUS.md.

First, summarize the project and propose only milestone M1. Explain
the architecture, folder structure, dependency versions and why you chose
them, authentication and database setup, migrations, local development
commands, CI and tests. List the open decisions and acceptance criteria.
Do not edit or install anything yet. I will review the plan and explicitly
tell you when to start.
```

Then ask follow-up questions until you understand. When satisfied, say “Implement only the approved M1; run the tests and show the changed files and results.” Don't paste ten unrelated feature requests at once.

## 4. Repeat the learning loop

Plan one feature -> approve -> let agent implement -> review git diff -> run the app and tests -> reproduce success/failure in browser -> ask agent to explain key design -> update docs/STATUS -> commit reviewed changes -> repeat.

Good prompt example: “Implement the single-location table hold endpoint and its host/customer UI in M3. Use real PostgreSQL concurrent tests to show two overlapping bookings cannot both succeed. Do not implement payment capture or AI yet. Explain locks and constraints and show the test results.”

Bad prompt example: “Build the complete restaurant SaaS with all features and make sure it works.” This tends to create too much unreviewed code.

When debugging, provide the exact command, error text, expected vs actual behavior and reproduce steps. Ask for root cause and a regression test before broad rewrites. If agent reports tests passed, ask for command output and run them yourself. A generated file isn't proof the product works.

## 5. How to learn while AI writes code

At each milestone, explain the main flow yourself: browser -> API request -> authorization -> service transaction -> database -> response. Ask the assistant to walk through one route, one model and one test; draw the state changes. Try modifying a small safe feature manually and run the checks. Keep short architecture decision records when choosing between alternatives. Review migrations, how the app handles race/retry/failure, and how permissions are enforced. Don't just accept "industry standard" without an explanation.

## 6. Safety checklist

- Store secrets in ignored local environment files or a secret store; commit only .env.example placeholders.
- Use fake payment then sandbox keys; no real card data, customer PII, live charge/refund, or external deployment while learning.
- Back up work and commit incrementally. Review dependency updates, permission requests and schema changes.
- Do not approve destructive Git/DB actions unless you understand the impact and have a recovery plan.
- Keep AI integration for later; use normal software engineering to build TableFlow's core.

**Your first goal isn't to finish the app. It's to make one new project directory work from a clean clone, understand the foundation and verify a green test.** Then build the reservation and payment slice with the plan.
