# 大鼠 Codex 桌宠

一键安装“大鼠”动画桌宠到 Codex。Skill 内置已经制作完成的桌宠资源，使用者不需要重新提供图片或视频。

## 安装

在 Codex 中输入：

```text
使用 $skill-installer 从下面的 GitHub 地址安装：
https://github.com/heycccccccc-hue/Codex--Petpet/tree/main/install-dashu-pet
```

Skill 安装完成后，新建一个 Codex 任务并输入：

```text
使用 $install-dashu-pet 安装大鼠桌宠
```

安装程序会：

- 将大鼠桌宠安装到 Codex 的 `pets/dashu` 目录
- 校验桌宠配置和动画精灵图
- 避免重复安装相同版本
- 发现同名但不同的桌宠时停止覆盖
- 经用户明确允许后，备份旧版本再安装

如果安装后没有立即显示，请刷新或重新启动 Codex。

## 可选：平滑待机并持续显示工作状态

Codex 默认会把待机动画的帧时长放大 `6` 倍，而且六帧本身使用不均匀的 `280、110、110、140、140、320ms`，因此大鼠的舞动待机会又慢又顿。任务执行动画默认播放三轮后还会回到待机，即使任务仍在运行。

确认愿意修改本机 Codex 应用、并理解该设置会影响所有桌宠后，可运行：

```bash
python3 install-dashu-pet/scripts/patch_idle_speed.py --apply
python3 install-dashu-pet/scripts/patch_idle_speed.py --verify
```

补丁会把待机改成与工作动画相同的节奏（前五帧 `120ms`、收尾帧 `220ms`）、把倍率改成 `1`，并让工作动画在任务运行/思考期间持续循环，不再自动切回待机。执行前会在 `~/.codex/backups/chatgpt-app/` 备份原始 `app.asar`。修改后需要重启 Codex。

恢复时使用应用补丁命令返回的备份路径：

```bash
python3 install-dashu-pet/scripts/patch_idle_speed.py \
  --restore /absolute/path/to/backup/app.asar
```

注意：这是非官方运行时补丁，会影响所有桌宠，可能使应用的代码签名校验显示为已修改，并会在 Codex 更新或重新安装后失效。脚本不会绕过 Gatekeeper，也不会自动重签名应用。

## 仓库结构

```text
install-dashu-pet/
├── SKILL.md
├── agents/
├── assets/
│   └── dashu/
│       ├── pet.json
│       └── spritesheet.webp
└── scripts/
    ├── install_dashu_pet.py
    └── patch_idle_speed.py
```

## 更新

仓库中的 `install-dashu-pet` 是发布源文件。修改动画、配置或安装逻辑后，应重新验证 Skill，再提交到 GitHub。
