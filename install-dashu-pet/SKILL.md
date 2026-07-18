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

## Optional Animation-Runtime Patch

Codex normally multiplies the idle row's uneven frame durations by `6`, which makes Dashu's dance idle slow and visibly jerky. Non-idle states also play three times and then fall back to idle, so Dashu stops showing the working animation even while a task remains active. This patch is optional and must never run as part of ordinary pet installation.

Only after the user explicitly asks to speed up idle playback and accepts that the change affects every pet, modifies the signed Codex application, and may be overwritten by an app update, run:

```bash
python3 <skill-dir>/scripts/patch_idle_speed.py --apply
python3 <skill-dir>/scripts/patch_idle_speed.py --verify
```

The patch makes idle use the same cadence as the working row (`120ms` for the first five frames and `220ms` for the last), changes the multiplier to `1`, and loops `running`, `running-left`, and `running-right` for as long as their state remains active. The app maps an active thinking notification to `running`, so this keeps the work row visible until the task leaves that state. It uses equal-length replacements inside the macOS `app.asar`, preserves the archive header and offsets, and creates a timestamped backup under `~/.codex/backups/chatgpt-app/`. Report that backup path. Tell the user to restart Codex to load the new runtime behavior.

To restore the previous runtime behavior, use the exact backup reported by the apply command:

```bash
python3 <skill-dir>/scripts/patch_idle_speed.py --restore /absolute/path/to/backup/app.asar
```

Do not attempt the patch when verification reports an unsupported Codex build. Do not remove quarantine metadata, bypass Gatekeeper, or silently re-sign the application.

## Safety and Fidelity

- Treat `assets/dashu/pet.json` and `assets/dashu/spritesheet.webp` as immutable release assets.
- Never install from the original MP4 files or rebuild the atlas when the user only asks to obtain Dashu.
- Never overwrite a different existing package without explicit approval.
- Keep backups beside the pets directory and report their paths.
- Treat the idle-speed patch as an explicit, separate app modification; never apply it merely because Dashu was installed.
- Do not claim that the bundled character art is licensed for redistribution. Before publishing or sharing this skill outside the user's own devices, remind the publisher to confirm permission for every source image and video.

## Output

Report the status, installed path, backup path when applicable, and verification result. The installed package contains the nine approved standard animation rows in the bundled spritesheet.
