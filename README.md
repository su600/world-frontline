# 🌍 全球战线 · ATLAS

**一款基于世界地图的单机回合制领土征服游戏。**

十几年前，作者曾在 Windows Phone 平台玩过一款类似的地图征服游戏，至今仍记得选择领土、调动兵力、一步步占领世界的乐趣。本项目以那段游戏记忆为灵感，由 **Su600** 发起，借助 **Pi Agent** 重新制作；游戏的视觉设计由 **GPT6.3 astra** 完成。

本项目是根据记忆重新设计的独立作品；原游戏名称和具体规则未能确认，并非原游戏的官方版本。

![全球战线首页](docs/images/home.png)

## 下载与运行

### Android

从 [Releases](https://github.com/su600/world-frontline/releases/latest) 下载最新 APK，复制到手机后安装。应用支持 **Android 8.0（API 26）及以上**，为横屏操作设计；游戏资源包含在安装包内，运行时无需联网。

安装非应用商店下载的 APK 时，系统可能要求允许相应应用安装未知来源的软件。更新时建议直接覆盖安装，不要卸载或清除应用数据，以免丢失本地存档。不同设备的实际兼容性以安装运行结果为准。

### 浏览器

下载本仓库后，使用现代浏览器打开根目录的 `index.html` 即可开始。游戏页面不依赖在线资源；浏览器中的存档与 Android 应用存档互不共享。

## 游戏特色

- **世界地图**：按地理区域划分为 64 块领土，以不同颜色表示势力，数字表示兵力。
- **随机均衡开局**：领土和兵力随机分配，各方起始总兵力相同。
- **三档 AI**：开局选择简单、标准或困难，也可选择 AI 观战。
- **大陆奖励**：可开关；完整控制亚洲或非洲各增加 2 兵，其他大陆各增加 1 兵，奖励合计每回合最多 3 兵。
- **调兵配置**：每回合可设置调动 1、2 或 3 次，默认 1 次。
- **触控操作**：轻点部署、长按快速部署，双指缩放、拖动地图；也支持一键自动部署。
- **战场反馈**：实时势力排名、大陆占领提示、战报和可关闭的战斗硝烟。
- **本地存档与计时**：战局自动保存在设备上，可继续上次游戏。

![全球战线对战界面](docs/images/battle.png)

## 玩法简介

1. 每回合开始获得增援：**领土数 ÷ 3，向下取整，至少 3 兵**。若开启大陆奖励，再加上符合条件的奖励。
2. 点击自己的领土部署增援；也可以长按快速部署，或点击「自动部署」。
3. 选中至少有 2 兵的己方领土，点击相邻敌方领土进攻。双方掷骰对决，点数相同时守方获胜。
4. 选中己方领土后点击相邻友方领土，可以调动兵力；次数受本局设置限制。
5. 占领全部领土，赢得战役。

在「兵源」面板中可以查看增援计算、大陆归属和各势力占领情况。大陆奖励开关修改后，从**之后开始的回合**生效。

## 项目结构

```text
.
├── index.html                   # 游戏主体：界面、地图、规则、AI 和存档
├── classic.html                 # 早期版本备份，不参与 Android 打包
├── android-app/                 # Android WebView 应用工程
│   └── app/src/main/
│       ├── AndroidManifest.xml
│       └── java/cn/worldwar/game/MainActivity.java
├── tools/sync-codegraph.py      # 同步代码索引用的只读镜像
├── codegraph-source/            # 自动生成的 JavaScript 索引镜像
├── docs/images/                 # 项目截图
└── TO-AGENT.MD                  # 代码索引与维护指引
```

Android 工程在构建时通过 Gradle 将根目录的 `index.html` 复制为应用资源。原生层使用 WebView 加载本地资源，并启用本地存储。`codegraph-source/index-script.js` 是从 HTML 提取的只读索引镜像；修改游戏时请编辑 `index.html`，再运行 `python3 tools/sync-codegraph.py` 更新镜像和索引（需预先安装并初始化 CodeGraph）。

## 从源码构建 Android 应用

需要 JDK 17、Android SDK 35 和可用的 Gradle 依赖。使用 Android Studio 打开 `android-app`，或在终端运行：

```bash
cd android-app
./gradlew assembleDebug
```

调试 APK 位于 `app/build/outputs/apk/debug/`。构建过程中可能需要联网下载 Gradle 和 Android SDK 依赖；**已安装的游戏运行时不需要联网**。

发布版需要另行配置签名。签名密钥、密码、本机 SDK 配置和构建产物不会提交到仓库。使用自己的签名构建的 APK 不能覆盖安装使用其他签名的版本。

## 地图与说明

地图以 [Natural Earth](https://www.naturalearthdata.com/) 的公开地理数据为基础，经过简化和游戏化分区；区域、海路与大洲归属用于游戏平衡，不代表精确地图或现实政治立场。

项目代码目前未指定开源许可证；如需复用或再分发代码，请先联系作者。Natural Earth 数据的版权与使用说明请参考其官方网站。

---

作者：**Su600** · 视觉设计：**GPT6.3 astra** · 重制：**Pi Agent**

> 由 **Pi Agent** 使用 **deepseek/deepseek-v4.1-flash-1214（openrouter）** 生成 · 2026-12-26 11 CST
