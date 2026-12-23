# CS2 聊天翻译助手

[![Build](https://github.com/hl243163-rgb/cs2-chat-translator/actions/workflows/release.yml/badge.svg)](https://github.com/hl243163-rgb/cs2-chat-translator/actions/workflows/release.yml)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11%20x64-lightgrey.svg)](#)

在 CS2 里遇到外国玩家，看不懂、也说不出口？这个工具把游戏内聊天**实时翻译成中文**，也能把你要说的话**翻译成外语**，粘贴进游戏发出去。

> 纯本地读取游戏日志，不注入进程、不改内存、不碰游戏文件。

![主界面](docs/screenshot-main.png)

---

## 目录

- [它解决什么问题](#它解决什么问题)
- [功能](#功能)
- [工作原理](#工作原理)
- [快速开始](#快速开始)
- [配置详解](#配置详解)
- [从源码运行](#从源码运行)
- [自己打包 EXE](#自己打包-exe)
- [自动构建与发布（GitHub Actions）](#自动构建与发布github-actions)
- [常见问题](#常见问题)
- [技术细节](#技术细节)
- [版本历史](#版本历史)
- [目录结构](#目录结构)
- [免责声明](#免责声明)
- [许可](#许可)

---

## 它解决什么问题

CS2 的国际服经常有俄语、英语、葡语玩家。游戏内输入法切换麻烦、翻译软件悬浮窗挡视线、切出去翻译又错过战况——这个工具把「看」和「说」两件事都放在一个置顶小窗里：

- **看**：别人说完，你屏幕上立刻出现中文
- **说**：你打中文，点一下复制，游戏里 `Ctrl+V` 发出去

窗口可以设成半透明、置顶、任意大小，也可以换成动态壁纸当背景，和游戏画面共存不碍事。

## 功能

### 聊天翻译

- 监听 CS2 的 `console.log`（需要启动项 `-condebug`）
- 自动识别五类消息，可分别开关：
  - 玩家聊天（含队伍 / 全体，兼容 `[ALL]`/`(ALL)`/`[TEAM]`/`(TEAM)` 与点位后缀 `@`/`﹫`）
  - 服务器公告（默认关闭，不会把带 `★`/`.gg`/`admin` 的真实玩家误判为服务器）
  - 系统消息
  - Bot 发言
  - 我自己的消息（`own_name` 填你的游戏名，气泡模式下右对齐显示）
- 保留原文对照显示（`显示原文` 开关实时生效）
- 解析时处理了 CS2 日志里的**全角冒号**、**零宽字符**，并完整支持日/韩/俄/阿拉伯/泰/欧文等多语种消息

### 反向翻译（说外语）

- 底部输入中文 → 选目标语言 → 「翻译并复制」
- 复制后直接进游戏 `Ctrl+V` 发送（翻译中自动防抖，仅在输入框未被继续编辑时清空）
- 目标语言内置英/日/韩/俄/波/葡/德/西/法 9 种语言

### 窗口与显示

- 置顶、透明度、尺寸与位置记忆（多屏/DPI 切换自动钳位在可见屏幕内）
- 三种布局：**列表（`list`） / 悬浮字幕（`subtitle`） / 紧凑单行（`compact`）**
- 10 套配色皮肤（A–J），一键切换（设置窗口实时预览，点「取消」无损回滚）
- 字号、字体、文字颜色（正文 / 译文 / 名字 / 时间戳）可单独设置
- 高 DPI 适配：文字层按 `devicePixelRatioF()` 1:1 物理像素绘制，不发虚

### 动态背景

- 静态图片：实时运镜（Ken Burns 缓慢缩放平移，自动模式下默认 30 fps 节能）
- GIF / 动态 WebP：逐帧播放，**按文件里的真实帧时长**播放（WebP 直接解析 `ANMF` 块，避免加载卡顿）
- 无背景且无字幕淡出动画时自动暂停渲染定时器，不占用游戏帧率
- 背景暗化滑块（`bg_dim`），保证文字对比度
- GPU 渲染（OpenGL 3.3），右下角显示实时 FPS

### 安全与稳定性

- **防 Prompt 注入与额度保护**：玩家聊天经 `<chat>...</chat>` XML 分隔隔离、按输入长度动态限制 `max_tokens`、翻译队列上限（80 条，超出丢弃最旧）、单玩家刷屏限流，以及 HTTP `401`/`402`/`403` 自动熔断告警
- **网络与隐私保护**：AI 接口强制 `https://`（仅本地回环 `localhost`/`127.0.0.1`/`[::1]` 允许 `http://`）；配置代理后严格走代理绝不静默直连；配置 AI Key 后默认**不**向第三方 MyMemory 降级外泄聊天（可在设置中手动勾选 `fallback_mymemory` 开启）
- **密钥与日志保护**：配置文件存放在 `%LOCALAPPDATA%\CS2ChatTranslator\config.json`（首次运行自动迁移旧版同目录配置），Windows 下使用 DPAPI 加密保护 `api_key`；调试日志 `debug_raw.log` 自动脱敏 `password`/`rcon_password`/`connect` 并按 10 MB 轮转
- 所有 Qt 信号/定时器/按钮槽函数包了异常保护，崩溃时写 `crash.log`
- 日志文件被游戏占用 / 截断 / 重启替换时自动检测重连（基于 inode/ctime/size）
- 接口限流（429）单独处理并限制总重试超时预算

### 其它

- 系统托盘：显示/隐藏窗口、开始/停止监听、设置、退出（打包已内嵌图标资源）
- 开机自启（写注册表 Run 项，源码运行自动选用 `pythonw.exe`）
- 调试模式：把脱敏后的原始日志行与解析结果写到 `debug_raw.log`

## 工作原理

```
console.log (CS2 持续写入)
      │
      ├─ LogWatcher       每 0.2s 分块增量读取，检测截断/替换后自动重置
      │
      ├─ parse_chat()     正则解析聊天行，分离 [名字] [类型] [内容]（支持多语种与点位后缀）
      │
      ├─ classify()       归类：玩家 / 服务器 / 系统 / Bot / 自己
      │
      ├─ TranslateWorker  有界队列 + 单人限流 + 熔断保护 + 后台线程
      │       │
      │       ├─ DeepSeek / OpenAI 兼容（配置了 api_key，防注入 XML 隔离）
      │       └─ MyMemory 免费接口（无 Key 时使用，或手动开启 fallback_mymemory）
      │
      └─ LogView (OpenGL + QPainter)  GPU 背景 + 高 DPI 描边文字层
```

要点：

1. **只读日志**，不 hook 游戏进程，反作弊不涉及
2. 翻译请求在后台线程，UI 线程只负责绘制，不卡界面
3. 背景由 `QOpenGLWidget` 渲染，文字用 `QPainter` 画在 GL 图层之上，兼顾帧率和清晰度
4. 文字带 1px 描边 + 半透明底板，亮背景也能看清

## 快速开始

### 1. 下载

到 [Releases](https://github.com/hl243163-rgb/cs2-chat-translator/releases) 下载最新的
`CS2-Chat-Translator-v*-win-x64.exe`（约 47 MB，单文件，免安装）。

### 2. 开日志

1. 完全退出游戏
2. Steam → 库 → 右键 **Counter-Strike 2** → 属性 → 通用 → 启动选项，加入：

   ```
   -condebug
   ```

3. 进一次游戏，确认生成了：

   ```
   ...\Counter-Strike Global Offensive\game\csgo\console.log
   ```

### 3. 运行

1. 双击程序（首次运行会生成 `config.json`）
2. 确认「CS2 日志」路径（程序会自动搜索常见 Steam 库位置，找不到就点「浏览」）
3. 点「开始监听」
4. 进游戏，聊天会自动出现在窗口里

> 只翻译**从点击监听之后**开始的新消息，历史日志不会刷屏。

### 4. 配置翻译接口（可选）

不配置也能用：默认走 MyMemory 免费接口，速度一般、有频率限制。

想要稳定和更好的质量，建议在软件「⚙ 设置」中填写 DeepSeek Key（或任何 OpenAI 兼容接口，保存后立即生效，无需重启；Windows 下 `api_key` 会自动使用 DPAPI 加密落盘）。

如果手动编辑配置文件（`%LOCALAPPDATA%\CS2ChatTranslator\config.json`）：

```json
{
  "api_base": "https://api.deepseek.com/v1",
  "api_key": "sk-你的key",
  "api_model": "deepseek-chat"
}
```

首次读取明文 `api_key` 时会自动迁移为加密存储。**不要把 `config.json` 提交到任何公开仓库。**

## 配置详解

`config.json` 存放在 `%LOCALAPPDATA%\CS2ChatTranslator\config.json`（若旧版程序同目录已有 `config.json`，首次运行会自动迁移）：

| 字段 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `log_path` | string | 自动探测 | CS2 `console.log` 路径 |
| `api_base` | string | `https://api.deepseek.com/v1` | 翻译接口地址（须 `https://`，本地回环允许 `http://`） |
| `api_key` | string | 空 | 接口密钥（落盘自动 DPAPI 加密），留空走 MyMemory |
| `api_model` | string | `deepseek-chat` | 模型名 |
| `fallback_mymemory` | bool | false | AI 失败时是否降级到 MyMemory（默认关闭防泄露） |
| `target_lang` | string | `英语（en）` | 反向翻译目标语言（支持英/日/韩/俄/波/葡/德/西/法） |
| `own_name` | string | 空 | 你的游戏名，用于识别自己的消息（自动剥离 `@` 点位后缀） |
| `mm_email` | string | 空 | MyMemory 可选邮箱，提高免费额度 |
| `proxy` | string | 空 | HTTP 代理，如 `http://127.0.0.1:7890`（启用后绝不静默直连） |
| `tr_player` | bool | true | 翻译玩家聊天 |
| `tr_server` | bool | false | 翻译服务器公告 |
| `tr_system` | bool | true | 翻译系统消息 |
| `tr_bot` | bool | true | 翻译 Bot 发言 |
| `tr_self` | bool | true | 是否翻译/显示自己的消息 |
| `show_orig` | bool | true | 显示原文（实时切换） |
| `topmost` | bool | true | 窗口置顶 |
| `alpha` | float | 1.0 | 窗口透明度 0.3–1.0 |
| `width` / `height` / `x` / `y` | int | — | 窗口尺寸与位置（逻辑坐标记忆，启动自动屏幕钳位） |
| `layout_mode` | string | `list` | `list` / `subtitle` / `compact` |
| `ui_theme` | string | `B` | 皮肤 A–J |
| `font_family` | string | `Microsoft YaHei UI` | 字体 |
| `font_size` | int | 11 | 字号 |
| `color_fg` / `color_trans` / `color_name` / `color_ts` | string | 空 | 自定义颜色，空则用皮肤默认 |
| `bg_image` | string | 空 | 背景图 / GIF / 动态 WebP 路径 |
| `bg_dim` | float | 0.55 | 背景暗化 0–0.9 |
| `bg_fit` | string | `cover` | `cover` / `contain` / `stretch` |
| `bg_fps` | int | 0 | 0 = 自动节能（无背景停止刷新；静图 30fps；动图按帧时长）；>0 指定上限 |
| `close_to_tray` | bool | false | 关闭时最小化到托盘 |
| `autostart` | bool | false | 开机自启 |
| `debug` | bool | false | 写脱敏调试日志 `debug_raw.log`（10 MB 自动轮转） |

## 从源码运行

```bash
git clone https://github.com/hl243163-rgb/cs2-chat-translator.git
cd cs2-chat-translator
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python src/cs2_chat_translator_qt.py
```

要求 Python 3.10+、PySide6 6.5+、PyOpenGL 3.1+、Pillow 10.0+。

## 自己打包 EXE

**Windows 双击** `build.bat`，会依次安装依赖、打包、输出到 `dist\`。

**命令行**：

```bash
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean --windowed --onefile ^
  --name CS2-Chat-Translator ^
  --icon app_icon.ico ^
  --add-data "app_icon.ico;." ^
  src/cs2_chat_translator_qt.py
```

## 自动构建与发布（GitHub Actions）

仓库内置 `.github/workflows/release.yml`：

- **推 tag**（`v4.6` 这种）→ 自动在 `windows-latest` 上打包，创建 GitHub Release 并上传
  `CS2-Chat-Translator-v4.6-win-x64.exe` 与 `SHA256SUMS.txt`
- **手动触发**：Actions 页面 → *Build & Release* → *Run workflow*（只产出 artifact，不发 release）

发布新版本：

```bash
git tag v4.6
git push origin v4.6
```

## 常见问题

**Q：提示找不到 console.log？**
确认三步：启动项有 `-condebug`、**进过一次游戏**、Steam 库不在自定义位置。自定义位置就手动点「浏览」选文件。

**Q：游戏里聊天有，但程序里没反应？**
看窗口下方状态是否「监听中」；确认 `log_path` 指向的确实是当前游戏的 `console.log`；打开「调试」看 `debug_raw.log` 里有没有原始行。

**Q：翻译很慢 / 提示限流？**
MyMemory 免费接口有频率限制，连续刷屏会 429。建议配置 DeepSeek Key，并可按需填写 `mm_email` 提高免费额度。

**Q：翻译结果为空？**
检查 `api_base` 是否以 `/v1` 结尾且使用 `https://`（DeepSeek 是 `https://api.deepseek.com/v1`，本地 Ollama 等允许 `http://127.0.0.1:...`），Key 是否有效，网络是否需要 `proxy`。

**Q：窗口在游戏里显示不出来？**
CS2 用独占全屏时任何窗口都无法覆盖，请把游戏改成「无边框窗口」；程序本身保持置顶即可。

**Q：安全吗？会被 VAC 封吗？**
只读本地文本日志，不注入、不读游戏内存、不写游戏文件——和反作弊没有交集。但任何第三方工具都无法给出绝对保证，介意的话不要用。

**Q：支持俄语/其它语言吗？**
支持中英日韩俄波葡德西法以及阿拉伯、泰语等多语种聊天识别，反向翻译目标语言在底部 `target_lang` 下拉里选。

## 技术细节

| 模块 | 实现 |
|---|---|
| 日志读取 | `LogWatcher` 分块增量读取（64 KB 上限），按 `(st_ino, st_ctime, st_size)` 检测截断/替换后自动重置 |
| 聊天解析 | `parse_chat()` 处理全角冒号、零宽字符、`[ALL]`/`(ALL)`/`[TEAM]`/`(TEAM)`、`@`/`﹫` 点位后缀与全 Unicode 语种；`classify()` 归类来源 |
| 翻译 | `TranslateWorker` 有界队列（80）+ 单人限流 + 401/402/403 熔断；`Translator` XML `<chat>` 防注入隔离、LRU 缓存、严格代理不 Fail-Open、可选 MyMemory 降级 |
| 限流 | `RateLimited` 异常识别 429，总超时预算内退避重试 |
| 配置与安全 | 存 `%LOCALAPPDATA%\CS2ChatTranslator\`，Windows DPAPI 加密 `api_key`，调试日志敏感词脱敏与 10 MB 轮转 |
| 渲染 | `QOpenGLWidget` 仅在 `paintGL`/`initializeGL` 内安全上传纹理与清理资源；无背景时停用定时器；`QPainter` 按 `devicePixelRatioF()` 绘制高 DPI 文字层 |
| 动图 | `webp_durations()` 优先直接解析 WebP `ANMF` 块拿每帧时长，跳过全帧 seek 卡顿 |
| 预取 | 背景帧后台预取，`_decode_lock` 保证线程安全，`MAX_BUFFER` 限制内存，停止时释放 PIL 句柄 |
| 崩溃防护 | `safe()` 装饰所有槽函数，`install_crash_guard()` 捕获未处理异常写 `crash.log` |
| 自启 | `set_autostart()` 写 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`（源码模式自动选用 `pythonw.exe`） |

## 版本历史

| 版本 | 日期 | 内容 |
|---|---|---|
| 4.6 | 2026-12 | 全面安全与稳定性加固：Prompt 注入 XML 隔离/队列上限/单人限流/401-403 熔断；`api_base` HTTPS 校验/代理不 Fail-Open/MyMemory 默认不外泄；`%LOCALAPPDATA%` + DPAPI 密钥加密 + 调试日志脱敏轮转；补齐 Pillow 依赖与托盘图标打包；修复 OpenGL 上下文/Mipmap/空转节能、线程泄漏、字幕模式/设置取消回滚、日韩等多语种解析 |
| 4.5 | 2026-12 | 崩溃兜底与 `crash.log`；背景预取线程安全；拖动透明度滑块不再重复解码 |
| 4.4 | 2026-12 | WebP 逐帧解码 + 真实帧时长；高 DPI 文字清晰度修复 |
| 4.3 | 2026-12 | 多语言目标、翻译接口超时与降级 |
| 4.2 | 2026-12 | 悬浮字幕 / 紧凑布局 |
| 4.1 | 2026-12 | 皮肤系统与字体、颜色自定义 |
| 4.0 | 2026-12 | 多皮肤、多布局、设置面板重构 |
| 3.1 | 2026-12 | 动态背景运镜（Ken Burns） |
| 3.0 | 2026-12 | 视频/GIF/WebP 背景 |
| 2.2 | 2026-12 | 日志解析修复（全角冒号、零宽字符） |
| 2.0 | 2026-12 | Tk 重写为 Qt6 + OpenGL，GPU 渲染 |
| 1.x | 2026-10 | 雏形：日志监听 + 基础翻译 |

## 目录结构

```
cs2-chat-translator/
├── src/
│   └── cs2_chat_translator_qt.py   # 主程序源码（单文件）
├── tests/
│   └── test_core.py                # 核心逻辑单元测试
├── docs/
│   └── screenshot-main.png         # 界面截图
├── .github/workflows/release.yml   # 自动测试 + 打包 + 发布
├── build.bat                        # 本地一键打包
├── config.example.json              # 脱敏配置模板
├── requirements.txt
├── app_icon.ico
├── LICENSE                          # MIT
└── README.md
```

程序运行时会在 `%LOCALAPPDATA%\CS2ChatTranslator\` 生成用户数据：

```
config.json       你的设置（api_key 在 Windows 下以 DPAPI 加密，不要上传）
debug_raw.log     脱敏调试日志（开启「调试」后，满 10 MB 轮转至 debug_raw.log.1）
crash.log         崩溃记录
```

## 免责声明

本项目仅读取 CS2 客户端写出的本地文本日志，不注入游戏进程、不修改内存、不提供任何游戏内优势。使用第三方翻译服务时请遵守对应平台的服务条款。因使用本工具导致的账号或数据问题，作者不承担责任。

## 许可

[MIT](LICENSE) © 2026 hl243163-rgb