# Lilac Dragon Importer

**Unofficial · local only · bring your own PNG.** Turn a compatible animation sheet into a desktop pet without changing its face, accessories or motion. The repository contains the importer, not a dragon image or a download link for one. It is independent of OpenAI.

## Before you start

- A desktop app with **Settings → Pets** and local custom-pet support. Open the app once so its profile exists.
- Python 3.9 or newer. No pip packages, server, API key or administrator access.
- Your own authorized **sprite atlas**, not a single portrait, GIF, video or screenshot. Use an 8-bit, non-interlaced RGBA PNG up to 20 MiB. Both 1536 × 1872 (9 animation rows) and 1536 × 2288 (9 rows plus 2 look-direction rows) are accepted.

## Install

Download and extract the repository. Open a terminal **inside the extracted folder**. Run the command for your system and choose the PNG in the local file picker.

**macOS · Terminal**

```sh
python3 -I -B lilac.py install
```

**Windows · PowerShell**

```powershell
py -3 -I -B .\lilac.py install
```

If your Python has no file picker, append a space and the quoted local path, for example `python3 -I -B lilac.py install "/path/to/my-atlas.png"` or `py -3 -I -B .\lilac.py install "C:\Art\my-atlas.png"`. You can drag a file into the terminal to insert the path. Use `verify` instead of `install` for a read-only check.

Restart the desktop app if needed. In **Settings → Pets** choose **Lilac Dragon**, then **Show pet** if the overlay is hidden. The installer never changes the active pet. The displayed name is a fixed local slot; the appearance comes only from your PNG.

## What happens to the image?

The desktop format has 8 columns of 192 × 208 cells. In order, the rows are idle, run right, run left, wave, jump, failure, waiting, working and review. The tool checks the frame counts (6, 8, 8, 4, 5, 8, 6, 6, 6) and transparent padding. It keeps the original nine rows pixel for pixel, drops optional gaze rows **only in the installed copy**, and strips metadata. The source file stays unchanged. The host controls timing and playback. There is no image generation, remote lookup or upload.

The only installation target is `pets/lilac-dragon` in your existing Codex home. The default home is `~/.codex` on macOS or `%USERPROFILE%\.codex` on Windows. A configured absolute `CODEX_HOME` takes precedence. The installer creates `pets` if needed and writes just `pet.json`, `spritesheet.png` and a local checksum receipt `.lilac-receipt`. It refuses existing destinations and linked targets.

## Remove

Choose a different pet first. From the same folder, run **one** of these commands:

| macOS | Windows |
|---|---|
| `python3 -I -B lilac.py remove` | `py -3 -I -B .\lilac.py remove` |

Only this installation can be removed. Unexpected, changed, linked or missing files stop removal. No other pet or preference is affected. To change atlases, keep your original, remove the old installation, then import the new one.

## Optional Codex plugin

This setup guide is a local plugin, **not an official listing**. Installing the guide does not import an image or select a pet. Using it is optional; the commands above work independently.

From the extracted folder with a compatible Codex CLI:

```sh
codex plugin marketplace add .
codex plugin add lilac-dragon-pet@lilac-pets
```

Keep the local folder while registered. In a new chat explicitly select **Lilac Dragon Importer** to ask for help. The skill has no automatic invocation, install hook, account integration or external server. Do not upload your image in chat; choose it locally.

To remove the guide and its marketplace, without affecting the installed pet:

```sh
codex plugin remove lilac-dragon-pet@lilac-pets
codex plugin marketplace remove lilac-pets
```

## 中文入门

**这是非官方的本地导入工具，不附带小龙图集。** 原配饰和动作完全来自你自己的 PNG。请使用有权使用的图集，不要把图片发到聊天或上传网站。

1. 解压下载的文件，进入包含 `lilac.py` 的目录，打开终端。
2. Mac 输入 `python3 -I -B lilac.py install`；Windows 输入 `py -3 -I -B .\lilac.py install`。选择本机图集。没有弹窗时，在命令末尾加一个空格，再把文件拖进终端，按回车。
3. 按需重启，在「设置 → 宠物」中手动选择 **Lilac Dragon**。这个导入工具不自动启用宠物。

将 `install` 换成 `verify` 可只做检查。移除前先换回其他宠物，再将命令中的 `install` 换成 `remove`，无需附文件。扩展版的最后两行视线不写入九动作桌面副本，原文件保持不变。

## Checks and references

`python3 -I -B tests/test_import.py` (Windows: `py -3 -I -B tests\test_import.py`) uses isolated temporary profiles and synthetic data, not your pet or account.

[Local pet format](https://github.com/openai/skills/blob/main/skills/.curated/hatch-pet/references/codex-pet-contract.md) · [Animation rows](https://github.com/openai/skills/blob/main/skills/.curated/hatch-pet/references/animation-rows.md) · [Desktop settings](https://learn.chatgpt.com/docs/reference/settings) · [Plugin packaging](https://developers.openai.com/plugins/build/plugins)

The [software license](LICENSE) applies to the code and documentation only. [Rights and trademarks](RIGHTS.md) are separate.
