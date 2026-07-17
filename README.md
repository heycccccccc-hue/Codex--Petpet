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
    └── install_dashu_pet.py
```

## 更新

仓库中的 `install-dashu-pet` 是发布源文件。修改动画、配置或安装逻辑后，应重新验证 Skill，再提交到 GitHub。
