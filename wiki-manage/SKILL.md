---
name: wiki-manage
description: Maintenance tools for the AI4S/Materials Science Wiki. Use this skill to check for broken links, identify orphan notes, rebuild the index, or detect redundant concepts/entities.
---

# Wiki Management Skill

This skill provides a suite of tools to maintain the integrity and organization of the Obsidian-based Wiki.

## Core Workflows

### 1. Health Check (Linting)
Use this when you want to ensure the Wiki is consistent and free of errors.
- **Run**: `uv run scripts/lint_wiki.py`
- **What it does**: Checks for broken `[[Wiki Links]]`, identifies orphan pages, and flags potential redundancies.

### 2. Index & Log Synchronization
Use this after adding new content or making structural changes to ensure the navigation is up to date.
- **Run**: `uv run scripts/rebuild_index_and_log.py`
- **What it does**: Synchronizes `index.md` with the current notes and updates the change log.

### 3. Link Healing
Use this when `lint_wiki.py` reports broken links and you want automated suggestions for fixes.
- **Run**: `uv run scripts/match_broken.py`
- **What it does**: Fuzzy-matches broken targets against existing notes and aliases.

### 4. Redundancy & Orphan Analysis
For deeper architectural cleaning:
- **Redundancy**: `uv run scripts/check_redundant.py` (finds similarly named concepts).
- **Orphans**: `uv run scripts/test_orphans.py` (finds isolated notes).
- **Index Gaps**: `uv run scripts/test_orphans_index.py` (finds notes missing from the main index).

## Execution Guidelines
- Always execute these scripts from the **Wiki Root Directory**.
- All scripts require `uv` to be installed.
- Follow the "Source Immutability" mandate: never modify files in `raw/`.
