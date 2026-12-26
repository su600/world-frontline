# 全球战线 · 代码索引与维护指引

> 面向后续接手的 AI/开发者。开始修改前先读本文，再按符号名定位实际代码；变更后同步更新本文及 CodeGraph 索引。本文不保证当前运行环境会自动加载。

## 1. 项目入口

项目根目录是包含 `index.html` 与 `android-app/` 的目录。游戏离线、单机、回合制；主要面向手机横屏，也支持浏览器。

| 路径 | 职责 | 修改提示 |
|---|---|---|
| `index.html` | **游戏唯一正式源码**：界面、地图数据、规则、AI、触控、存档与动效均内嵌 | 优先修改这里；Android 构建时自动复制此文件 |
| `android-app/app/src/main/java/cn/worldwar/game/MainActivity.java` | Android 单 Activity、WebView、本地资源、生命周期及诊断 | 涉及原生启动/返回/前后台时修改 |
| `android-app/app/src/main/AndroidManifest.xml` | 横屏 Activity、应用配置与权限 | 当前未声明网络权限，不要无故增加 |
| `android-app/app/build.gradle` | Android SDK/版本/签名配置、`copyGame` 资源任务 | 发 APK 更新时递增 `versionCode`；同步版本文案 |
| `android-app/app/src/main/res/` | App 名称与图标 | `values/strings.xml`、`drawable/ic_app.xml` |
| `android-app/gradlew`、`android-app/gradle/` | Gradle Wrapper | 构建时使用 wrapper |
| `.codegraph/` | 项目的本地 CodeGraph 数据库与运行状态 | 自动生成，不要当作游戏源码 |
| `codegraph-source/index-script.js` | 从 HTML 内联脚本生成的 CodeGraph 镜像 | **只读、不可直接编辑**；行号与 HTML 对齐 |
| `tools/sync-codegraph.py` | 重新生成 JS 镜像并同步 CodeGraph | 编辑 HTML 后或查询前运行 |
| `classic.html` | 旧版备份 | 不是 APK 源码，不要误改成正式版本 |
| `docs/images/` | 项目 README 截图 | 界面改动后按需更新；本地历史截图不入库 |
| GitHub Releases | 已发布 APK | APK 不提交进源码仓库；以 Release 的实际版本为准 |

**安全与数据：**`android-app/release-key.p12` 和 `android-app/signing.properties` 含签名敏感材料，已有 `.gitignore` 排除；勿输出内容、提交、分享或随意更换，须安全保留以便同签名覆盖更新。不要把它们打包给用户。APK 可分发，密钥不可分发。提交前检查 `git status`，不得上传签名材料、本地 SDK 配置或生成的 APK。

## 2. 高效定位方式

`index.html` 约 392 KB、少量长行：首页地球的 base64 图片和 `MAP_DATA` 各占一个超长行。**不要把整个文件、base64 或压缩地图原样放入上下文**；优先按符号检索，再读取目标行区间。行号是 2026-12-26 的参考，可能漂移，以符号为准。

```bash
# 在项目根目录执行；长行截断，避免打印地图和图片数据。
grep -nE 'function (newGame|startTurn|attack|aiStep|draw|tap)\b' index.html | cut -c1-350
grep -nE 'onpointerdown|onpointermove|onpointerup|visibilitychange' index.html | cut -c1-350
grep -nE 'onCreate|startGame|onRenderProcessGone|hideSystemBars|onPause|onResume' \
  android-app/app/src/main/java/cn/worldwar/game/MainActivity.java
```

### CodeGraph 自动索引

原开发环境已安装 `@colbymchenry/codegraph` 1.6.7 和 `@vndv/pi-codegraph` 扩展，遥测已关闭。`.codegraph/` 数据库不随仓库发布；可重建的 JavaScript 镜像随仓库提供，且必须保持不被 `.gitignore` 忽略，否则 CodeGraph 会跳过游戏逻辑。新环境需自行安装和初始化。该版本不会直接提取 `index.html` 的内联 JavaScript，所以索引使用 `codegraph-source/index-script.js` 镜像；它由同步脚本从正式源文件生成，函数行号与 HTML 对齐，但查询结果显示的是镜像路径。**永远修改 `index.html`，不要直接修改镜像。**

每次修改 `index.html` 后、使用 CodeGraph 查游戏逻辑前，先运行：

```bash
# 在项目根目录执行
python3 tools/sync-codegraph.py
codegraph status . --json
codegraph query attack
codegraph callers attack
```

脚本检查 HTML 中恰好有一个内联脚本，原子更新镜像并调用 `codegraph sync`。若 `.codegraph/` 不存在，先在本项目运行 `codegraph init --local-only --yes`。Java 源码可直接索引；不需要、不应索引签名密钥或生成的 APK。**修改 HTML 但未运行同步脚本时，即使 CodeGraph 状态显示最新，游戏镜像仍可能过期。**

调用 `codegraph_search` 等工具时应显式设置 `projectPath` 为当前项目根目录的绝对路径，或先进入游戏目录。索引可能漏掉动态调用，查不到时回到 `grep`/读源码确认；如 CLI 不在 `PATH`，如实报告并使用人工导航。

## 3. 游戏源码导航：`index.html`

| 关注点 | 首查符号/位置 | 调整时联动检查 |
|---|---|---|
| 样式、首页、作者、屏幕适配 | 文件顶部 `<style>`、`#app`、`#home`、`#author`；`setup()`、`enter()` | 作者 `Su600`、横屏、竖屏旋转、短屏弹窗按钮与内容滚动 |
| 地图数据与多地图 | `MAP_DATA`、`SEA_LINKS`、`CONTINENT_DEFS`、`MAP_CATALOG`、`MAP_ORDER`、`mapRegionCount()`、`mapMaxPlayers()`、`decodeWorldMap()`、`BASE_WORLD`、`buildMap(mapId)`、`applyMap(mapId)` | 世界栅格固定 `1200×468`；大洲地图按目录中的裁剪框筛选并重映射为局部 ID，`W/H/T/M/CONTINENTS` 随地图切换。裁剪时切不可遗漏区域像素，保证陆地/海路双向连通；不要硬编码 64 或旧区域编号 |
| 大陆归属与加成 | 动态 `CONTINENTS`、`supplyFor()`、`reinfFor()` | 世界地图六个大陆覆盖 64 个领土；大洲地图为单一大陆且 `bonusSupported:false`，实际 `G.continentBonusEnabled` 被强制关闭。更改编号须同步归属和存档兼容 |
| 随机开局 | `newGame()`、`shuffle()`、`recordSnapshot()` | 领土随机、数量差不超过 1，各势力初始总兵力相同；小地图（如大洋洲 5 块）允许单块初始兵力高于 5 以维持总兵力一致；旧局不会被静默覆盖 |
| 战斗与胜负 | `roll()`、`attack()`、`checkElim()`、`nextTurn()` | 攻守同规则，守方平局胜；占领自动移兵不算普通调兵；`G.stats.attacks/captures` 统计攻防；世界地图完成大陆时写 `G.events`；结束/回合上限时写最终快照与胜利事件 |
| 回合和调度 | `startTurn()`、`nextTurn()`、`schedule()`、`aiStep()`、`recordSnapshot()`、`addCampaignEvent()` | `MAX_ROUNDS=300`；每轮开始记录 `G.history` 快照，同一回合覆盖为最新（含终局）；增援只在回合开始计算；暂停、后台、继续、AI 定时器不能重复执行 |
| AI 策略与难度 | `DIFFICULTY_NAMES`、`aiThreat()`、`aiReserve()`、`aiStrategic()`、`aiDeploy()`、`aiAttack()`、`aiMove()`、`aiStep()` | `easy` / `standard` / `hard`；不改变 AI 的骰子、增援规则或初始总兵力；观察防守、夺洲和调兵上限 |
| 玩家操作 | `tap()`、`deploy()`、`move()`、`transfer()`、`movesLeft()` | 选择己区后点敌区进攻、点相邻己区调兵；确认才消耗次数 |
| 游戏界面和规则面板 | `modal()`、`close()`、`modalPress`、`#veil` 捕获监听、`setup()`、`rules()`、`pause()`、`report()`、`$('supply').onclick` | 窄横屏时固定操作按钮，内容可独立滚动；当前回合快照不能误作下一回合估算；弹框按钮的指针点击必须有弹框打开后落在该按钮上的新 `pointerdown`，防止地图触摸的延迟或重复 `click` 误触取消/确认；新战役设置和暂停内的调兵/大陆偏好会保存 |
| 新战役配置记忆 | `SETTINGS_KEY='atlas-newgame-settings-1'`、`DEFAULT_SETUP`、`loadNewGameSettings()`、`saveNewGameSettings()`、`updateNewGameSettings()`、`setup()` | 上次新战役的地图/模式/势力数/难度/调兵上限/大陆奖励偏好保存在 localStorage；首次默认世界地图；按地图动态限制 2–6 势力；切回世界恢复大陆奖励开关 |
| 战后趋势总结 | `campaignTrendSvg()`、`campaignSummaryHTML()`、`recordSnapshot()`、`addCampaignEvent()`、`G.history/events/stats`、`#panel[data-view="finish"]` | 结算弹框展示领土趋势 SVG、领先更替/最大领先/兵力峰值、关键节点、进攻/占领统计；旧存档缺字段时从当前状态兜底，不伪造历史 |
| 排名、大陆征服反馈 | `renderStandings()`、`conqueredContinent()`、`syncConquests()`、`clearConquests()` | 排名为透明、触控可穿透浮层；仅实际夺取后完整控制才提示，支持队列、重夺及奖励关闭 |
| 硝烟 | `showBattleEffect()`、`positionBattleEffects()`、`clearBattleEffects()`、`#battle-effects` | 不阻挡触控；缩放时位置同步；遵守减少动态效果、后台/弹窗/新局清理 |
| 渲染与点击命中 | `render()`、`draw()`、`hit()`、`local()`、`state()`、`scale()`、`M.ratio` | Canvas 地图坐标、竖屏 CSS 旋转、设备像素比、缩放平移和 `points` 的屏幕坐标须一致；世界地图用展示比例 2.05，大洲地图用裁剪尺寸比例（限幅 1.25–2.05），不再硬编码 2.05 |
| 长按/手势 | `beginHold()`、`cancelHold()`、`cancelPointers()`、`pendingTap`、`cv.onpointer*`、`cv.onclick`，约 333–348 行 | 轻点一次、长按连续；**点击在 `click` 时生效，不能在 `pointerup` 中立即打开弹框**，否则浏览器的后续合成 `click` 会命中新弹框的“取消”按钮；拖动、第二指、取消、后台都须清除待定点击并停止增援；弹框按钮另有 `modalPress` 新鲜按压校验，键盘 `detail===0` 不受影响 |
| 游戏时长 | `elapsed()`、`clockText()`、`syncClock()`、`lifecycle()` | 活跃战局计时；暂停/后台停止；只保存累计毫秒，不保存 `performance.now()` 的锚点 |
| 存档 | `save()`、`normalizeSettings()`、`savedCampaignMap()`、`$('continue').onclick` | `atlas-campaign-3`；`saved` 按 `mapId` 对应地图的领土数校验，继续前先 `applyMap`；兼容旧版无 `mapId/history/events/stats` 的世界存档；`render()` 本身会调用 `save()` |

### 主要规则与流程

1. `setup()` 选择地图、模式、人数、AI 难度、调兵上限、大陆奖励 → 保存配置 → `applyMap(mapId)` → `enter()` → `newGame()` → `startTurn()`。世界地图为首次默认，之后沿用上次选择。
2. 基础增援 `max(5, floor(领土数 / 3))`；若开启且回合开始时完整控制：亚洲、非洲各 +2，北美、南美、欧洲、大洋洲各 +1，**合计最多 +3**。开关变化只影响之后开始的回合。
3. 人类轻点/长按领土或用自动部署；AI 经 `schedule()` → `aiStep()` 决策部署、进攻、调兵和结束回合。普通调兵 1–3 次可配置，`movesUsed` 每势力回合重置。
4. 进攻掷骰后 `attack()` 同步更新兵力/所有权 → 大陆提示/`checkElim()` → `render()`、`save()`；动画不应修改规则或遮挡交互。
5. 大陆控制信息以 `CONTINENTS` 划分为游戏规则分组，不是精确的政治边界；大洲地图是单一大陆战场且不计算大陆奖励；变更地图后必须重算数据和归属，不能只改显示名称。
6. 每轮开始记录 `G.history`（各势力领土、兵力），关键战斗事件记录在 `G.events`；终局 `render()` 调用 `campaignSummaryHTML()` 展示趋势与关键节点，不重建或虚构缺失的历史。

### 存档兼容重点

- `G` 的 `players`、`owner`、`troops`、`turn`、`round`、`difficulty`、`moveLimit`、`movesUsed`、`continentBonusEnabled`、`turnSupply`、`elapsedMs` 等均影响对局；`save()` 把 typed array 转为普通数组。
- `normalizeSettings()` 为缺少难度/地图/趋势统计的旧存档设置标准难度、当前世界地图、空历史/事件与零统计，兼容旧 `fortified` 字段；不要重新发放旧局当前回合的增援。硝烟开关单独使用 `atlas-smoke`。
- 新战役配置单独存于 `atlas-newgame-settings-1`，不与战役存档 `atlas-campaign-3` 混用；旧战役存档可继续，不会因配置记忆丢失。
- Android 应用的 Web Storage 依赖固定的 origin；更改 origin、存档 key、区域编号或序列化结构前，先设计兼容/迁移。应用卸载或清除数据可能删除存档。

## 4. Android 包装层

- `MainActivity.onCreate()` / `startGame()`：创建 WebView、安装 `GameClient` / `GameChromeClient`，加载固定 `https://appassets.androidplatform.net/assets/index.html`。`shouldInterceptRequest()` 从内置 assets 返回 HTML，其他请求被拦截；页面不需联网。启用 JavaScript 和 DOM Storage；未添加 JS bridge。
- **已知启动陷阱**：用户设备曾在 `DecorView` 创建前调用 `getInsetsController()` 崩溃。当前先 `setContentView(view)`，`hideSystemBars()` 用 `peekDecorView()` 与空值保护，非关键沉浸式失败不应导致启动退出；不要退回旧调用顺序。
- `GameClient.onRenderProcessGone()`、主帧错误处理、`showFailure()` / `disposeWebView()`：失败时尽量展示可截图的原生诊断，而非静默退出。
- `onPause()` / `onResume()` 调用页面 `window.setAppForeground(false/true)`，和页面 `visibilitychange` 协作停止/恢复活跃计时与长按；`onBackPressed()` 询问退出。修改一侧时检查另一侧。
- 当前 `compileSdk` / `targetSdk` 为 35，`minSdk` 26、Java 17；`screenOrientation="landscape"`。这些是当前构建配置，不等于已经在每个 Android 版本上真机验证。

## 5. 构建与验证

### 游戏语法与交互

```bash
# 在项目根目录执行
python3 - <<'PY'
import re
from pathlib import Path
html = Path('index.html').read_text(encoding='utf-8')
script = re.search(r'<script>([\s\S]*?)</script>', html)
if not script:
    raise SystemExit('未找到游戏脚本')
Path('/tmp/world-front-check.js').write_text(script.group(1), encoding='utf-8')
PY
node --check /tmp/world-front-check.js
```

浏览器检查建议：横屏 `844×390` 和 `667×300`、桌面、竖屏旋转；确认首页、菜单按钮可见、当前地图各区可点、排名不遮挡触摸、轻点/长按/缩放/拖动、战斗和动效。覆盖 1/2/3 次调兵、大陆加成开关、AI 难度、暂停/后台计时、旧存档和自动保存。涉及 AI 算法时应做有随机种子的多局对战，记录实际样本和结果，不凭主观描述声称胜率。

**回归测试**：`tests/test_touch_dialog.py` 遍历全部 114 组相邻领土，在 844×390 与 390×844（自动旋转竖屏）验证调兵弹框均保持打开，同时覆盖澳大利亚取消、幽灵点击拦截和确认按钮误触；`tests/test_campaign_features.py` 验证新战役配置记忆、大洲地图构建与均衡开局、小地图势力上限、战后趋势总结、关键事件、旧存档兼容和大洲地图触控。运行：

```bash
# 在项目根目录；需要 Python Playwright 和 Chrome（或设置 CHROME_EXECUTABLE）
python3 -m unittest discover -s tests -p 'test_touch_dialog.py' -v
python3 -m unittest discover -s tests -p 'test_campaign_features.py' -v
```

本机可能有 `/tmp/test_atlas_*.py` 历史临时脚本；它们不是项目正式测试，可能过期或不存在，先读并核对预期再用。浏览器测试不能替代 Android WebView/真机测试。

### 本机 APK 构建

```bash
# 从项目根目录进入 Android 工程
cd android-app
./gradlew --no-daemon --offline assembleRelease
# 输出：app/build/outputs/apk/release/app-release.apk
# 与游戏源文件逐字节比较；失败则不要交付。
cmp -s <(unzip -p app/build/outputs/apk/release/app-release.apk assets/index.html) ../index.html \
  && echo '游戏资源一致'
"$ANDROID_HOME/build-tools/35.0.0/apksigner" verify --verbose app/build/outputs/apk/release/app-release.apk
"$ANDROID_HOME/build-tools/35.0.0/aapt" dump badging app/build/outputs/apk/release/app-release.apk
"$ANDROID_HOME/build-tools/35.0.0/aapt" dump permissions app/build/outputs/apk/release/app-release.apk
```

需根据本机实际位置设置 `ANDROID_HOME` 和构建工具版本；`--offline` 需要缓存和 SDK 已就绪。交付前比较**新旧签名证书**、应用 ID、递增的 `versionCode`，并确认 APK 的 HTML 与当前源码一致。使用原签名、同应用 ID 的更新包可尝试覆盖安装；提醒用户**不要先卸载或清除数据**。若没有连接 Android 设备/模拟器，只能如实报告构建与浏览器结果，不声称已在三星真机验证。

## 6. 后续修改的基本约束

- 优先小范围改动，保留离线单文件、无网络权限、作者署名 `Su600`、横屏可操作及原签名更新能力。大洲地图展示必须适配各自裁剪尺寸/比例，不假设固定 64 区或世界坐标。
- 改动趋势/结算/配置记忆时，确保 `history/events/stats` 随存档保存、旧存档能降级继续、`finish` 面板按钮在小屏仍完整且可滚动查看总结。
- 改地图时一起验证 64 区完整覆盖、内部标签点、双向邻接与海路连通、大陆唯一归属、胜利条件及存档迁移；如区域数改变，更新 UI 和相应校验，不要盲目复用旧存档。
- 改计时/手势/AI 时回归 Android 前后台、暂停、短按与长按、AI 定时器、1–3 次调兵与大陆奖励开关。动效要非阻塞、受控清理并遵守减少动态效果。
- UI 与玩法改动后更新本文，并执行 `python3 tools/sync-codegraph.py` 同步 JS 镜像和 CodeGraph；变更 Android APK 时检查版本、诊断版本文案和最终 APK 内嵌资产。不要把聊天截图、生成镜像或历史 APK 当成当前源码。

> 由 **Pi Agent** 使用 **deepseek/deepseek-v4.1-flash-1214（openrouter）** 生成 · 2026-12-26 20 CST
