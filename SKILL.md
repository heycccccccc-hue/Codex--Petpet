---
name: install-dashu-pet
description: Install the bundled animated “大鼠” (Dashu) pet into Codex. Use when a user asks to obtain, install, reinstall, restore, or verify the 大鼠 Codex desktop pet, including requests such as “安装大鼠桌宠”, “给我大鼠宠物”, or “使用这个 Skill 获得大鼠”.
---

# Install Dashu Pet

Install the exact approved Dashu pet package bundled with this skill. Do not regenerate, redraw, resample, recolor, remove props, or otherwise modify its animations.

## Workflow

1. Resolve this skill directory from the loaded `SKILL.md` path. Never assume the skill is under a particular user's home directory.
2. Run the deterministic installer:

   ```bash
   python3 <skill-dir>/scripts/install_dashu_pet.py
   ```

3. Interpret the result:
   - `installed`: report the installed pet directory.
   - `already_installed`: report success without rewriting files.
   - exit code `2`: a different `dashu` package already exists. Show the conflict and ask before replacement.
4. Only after explicit user approval to replace a conflicting package, run:

   ```bash
   python3 <skill-dir>/scripts/install_dashu_pet.py --force
   ```

   The installer moves the existing package to a timestamped backup before installing Dashu.
5. Run verification after installation:

   ```bash
   python3 <skill-dir>/scripts/install_dashu_pet.py --verify-installed
   ```

6. Tell the user to refresh or restart Codex if Dashu does not immediately appear in the pet picker.

## Safety and Fidelity

- Treat `assets/dashu/pet.json` and `assets/dashu/spritesheet.webp` as immutable release assets.
- Never install from the original MP4 files or rebuild the atlas when the user only asks to obtain Dashu.
- Never overwrite a different existing package without explicit approval.
- Keep backups beside the pets directory and report their paths.
- Do not claim that the bundled character art is licensed for redistribution. Before publishing or sharing this skill outside the user's own devices, remind the publisher to confirm permission for every source image and video.

## Output

Report the status, installed path, backup path when applicable, and verification result. The installed package contains the nine approved standard animation rows in the bundled spritesheet.
