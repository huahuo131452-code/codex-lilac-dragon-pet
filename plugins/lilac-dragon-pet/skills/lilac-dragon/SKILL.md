---
name: lilac-dragon
description: "On explicit request, show how to verify or install a user-supplied local PNG pet atlas, or remove this importer’s own local installation."
---

# Lilac Dragon Importer

Unofficial, code only. No dragon, artwork, or trademark license is bundled. Do not search for a missing image, fetch files, upload an atlas, edit settings, or run commands just because this skill is present.

Ask for explicit intent before making a change. Ask the user to run the command locally when they want to keep their path private. Never request that they send you an image. With the skill directory as the working directory, the local commands are:

- macOS: `python3 -I -B scripts/pet.py verify`
- Windows: `py -3 -I -B scripts/pet.py verify`

The picker accepts only a local 1536 × 1872 or 1536 × 2288 non-interlaced 8-bit RGBA PNG with the standard desktop states. If there is no picker, append the quoted local file path. The first nine rows are preserved, without extended gaze rows. Verification does not write files.

For an explicit install request, replace `verify` with `install`. It refuses to overwrite a folder. For removal, ask the user to switch away from Lilac Dragon first, then use `remove` without a path. Never force or broaden the operation. Stop on a conflict.

Explain that installation is local only. If necessary, restart the desktop app and let the user select **Lilac Dragon** under **Settings → Pets**. Do not change the user's active pet.
