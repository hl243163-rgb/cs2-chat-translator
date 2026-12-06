# CS2 聊天翻译助手

监听 CS2 的 `console.log`，把游戏内聊天实时翻译成中文；也能把你要说的话翻成外语，粘贴进游戏发出去。

Windows 10/11 x64 · Python + PySide6 + OpenGL · 支持 DeepSeek / OpenAI 兼容接口 / MyMemory 兜底

---

## 功能

- **实时聊天翻译**：解析 `console.log` 里的玩家 / 服务器 / 系统 / Bot 消息，按开关过滤后翻译
- **动态背景**：静态图自动运镜（Ken Burns），GIF / 动态 WebP 逐帧播放，GPU 渲染（OpenGL 3.3）
- **翻译输入**：输入中文 → 选目标语言 → 翻译并复制，游戏里 `Ctrl+V` 直接发
- **界面自定义**：10 套皮肤（A–J）、3 种布局（列表 / 悬浮字幕 / 紧凑）、字体与颜色可调
- **窗口控制**：置顶、透明度、尺寸记忆、DPI 感知（150% 缩放也清晰）
- **兜底翻译**：未配置 API Key 时走 MyMemory 免费接口
- **系统托盘**：关闭到托盘、开机自启

## 快速开始（免安装）

1. 到 [Releases](../../releases/download/v4.5/CS2-Chat-Translator-v4.5-win-x64.exe) 下载 `CS2-Chat-Translator-v4.5-win-x64.exe`（约 47 MB）
2. 完全退出游戏
3. Steam → 库 → 右键 **Counter-Strike 2** → 属性 → 通用 → 启动选项加入：

   ```
   -condebug
   ```

4. 进一次游戏，生成 `game\csgo\console.log`
5. 双击程序 → 确认日志路径 → 点「开始监听」

> 程序首次运行会在同目录生成 `config.json`，里面有窗口位置、皮肤、翻译配置。

## 配置

`config.json` 关键项：

| 字段 | 说明 |
|---|---|
| `log_path` | CS2 `console.log` 路径 |
| `api_base` | 接口地址，默认 `https://api.deepseek.com/v1` |
| `api_key` | 你的 API Key（**不要提交到仓库**） |
| `api_model` | 模型名，默认 `deepseek-chat` |
| `target_lang` | 目标语言，如 `英语（en）` |
| `tr_player` / `tr_server` / `tr_system` / `tr_bot` / `tr_self` | 翻译哪些来源 |
| `ui_theme` | 皮肤 A–J |
| `layout_mode` | `list` / `float` / `compact` |

`config.example.json` 是脱敏模板，复制为 `config.json` 后填入自己的 Key。

## 从源码运行

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python src/cs2_chat_translator_qt.py
```

要求 Python 3.10+、PySide6、PyOpenGL。

## 自己打包 EXE

```bash
pip install pyinstaller
pyinstaller --noconfirm --windowed --onefile --name CS2聊天翻译助手 --icon app_icon.ico src/cs2_chat_translator_qt.py
```

产物在 `dist/`。

## 已实现过的修复（版本记录）

| 版本 | 内容 |
|---|---|
| 4.5 | 崩溃兜底（槽函数安全包装、`crash.log`）、背景预取线程安全、滑块拖动不再重解码 |
| 4.4 | WebP 逐帧解码与真实帧时长、高 DPI 文字清晰度 |
| 4.0 | 多皮肤、多布局、字体与颜色自定义 |
| 3.0 | 动态背景（视频转 WebP / GIF）、运镜效果 |
| 2.0 | Tk 重写为 Qt6 + OpenGL，GPU 渲染背景 |
| 1.x | 雏形：日志监听 + 翻译 |

## 免责声明

仅读取游戏本地日志，不注入、不修改游戏内存，不提供任何游戏内优势。使用第三方翻译接口请遵守对应服务条款。

## 校验

```
SHA-256  52826055137bad5b08c2f694de4f60c48c757595bb8a28c8d1a4fbc89ebce113
```

## 许可

[MIT](LICENSE)