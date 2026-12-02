# mission-leader

[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
![Agent Skill](https://img.shields.io/badge/agent-skill-red)
![Works with](https://img.shields.io/badge/works%20with-Claude%20Code%20%C2%B7%20opencode%20%C2%B7%20Codex%20%C2%B7%20Cursor%20%C2%B7%2075%2B%20more-yellow)
[![Install](https://img.shields.io/badge/npx-skills%20add%20keyhell%2Fmission--leader-blue)](#install)

A skill that lets an AI agent decide how to run a task and hold the result to a checked standard. For each task it picks one of three modes:

1. **Answer directly.** For short, low-stakes tasks that can be checked at a glance. The agent does the work itself, with no review.
2. **Work and review.** The default for most research and analysis. The agent does the work itself or gives it to a stronger model, and an independent reviewer checks the result.
3. **Mission loop.** For long, multi-stage, or high-stakes work. The agent plans the mission, runs subtasks in order of their impact on the result with a worker for each, has every step reviewed, and reopens earlier results when later work shows they were wrong.

In modes 2 and 3 the result arrives as one report page: the answer first, key numbers with their sources, and collapsible sections for evidence, limitations, reviewer findings, method, and cost. After each mission the agent adds a line to a lessons file, and it reads the latest lines before choosing the mode for the next task.

![The three modes. Mode 1: the leader does the work itself. Mode 2: a doer does the work and an independent reviewer checks it, sending it back for a redo when needed. Mode 3: a planner, executors, reviewers, and a writer run the mission; results go to a shared log, and wrong earlier results are reopened. An animated dot follows one run through each mode.](assets/modes.svg)

## Install

1. Install the skill:

   - **With Node.js** 22.20 or later, run in your project:

     ```
     npx skills add keyhell/mission-leader
     ```

     Add `-g` to install it for all your projects, and `-a <agent>` to choose the tool (for example `-a claude-code`, `-a opencode`, `-a codex`, `-a cursor`). The installer is the open [skills CLI](https://github.com/vercel-labs/skills).

   - **Without Node.js**, copy this repository into your skills folder as `mission-leader`. For Claude Code:

     - one project: `<project>/.claude/skills/mission-leader/`
     - all your projects: `~/.claude/skills/mission-leader/`

     For example: `git clone https://github.com/keyhell/mission-leader ~/.claude/skills/mission-leader`

2. Add one line to your `CLAUDE.md` or `AGENTS.md`, so the skill loads whenever it matters:

   ```
   Use the mission-leader skill for research, simulation, data analysis, or modelling whose result someone will rely on, and whenever such a task looks too long, too risky, or too uncertain for a single answer. Not for routine code changes.
   ```

3. Start a task. The first time the skill runs, it asks a few set-up questions (which models to use, how to reach models from other providers, and where to keep the lessons file) and, with your OK, saves the answers in that same file.

## Credit and contact

You can use mission-leader for anything, commercial or private, under the [MIT license](LICENSE). If you do, please mention this repository and its author, Alexei 'keyhell' Zhurba ([github.com/keyhell/mission-leader](https://github.com/keyhell/mission-leader)).

If you need help, or want to share how you use it, [open an issue](https://github.com/keyhell/mission-leader/issues). I'd like to hear about your case.
