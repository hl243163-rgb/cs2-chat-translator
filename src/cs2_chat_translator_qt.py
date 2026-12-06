# -*- coding: utf-8 -*-
"""
CS2 聊天翻译助手  v2.0  (Qt6 + OpenGL 渲染)
================================================
从 Tk 版重写：背景用 GPU 渲染（OpenGL 3.3），窗口多大都能跑满显示器刷新率；
聊天文字用 QPainter 叠在 GL 画面上（带描边，亮背景也清楚）。

功能与 v1.9 对齐：
  · 监听 console.log、解析聊天、AI 翻译（DeepSeek，OpenAI 兼容）、免费接口兜底
  · 动态背景：静态图走实时运镜（Ken Burns），GIF/动图 WebP 走逐帧贴图
  · 翻译范围过滤、显示原文、置顶、透明度、窗口尺寸、调试日志、反向翻译
"""
import array
import json
import math
import os
import queue
import re
import sys
import threading
import time

from OpenGL import GL
from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QTimer, Signal, QObject
from PySide6.QtGui import (QAction, QColor, QFont, QFontMetrics, QIcon, QImage,
                           QKeySequence, QPainter, QPen, QSurfaceFormat)
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QFileDialog,
                               QFontComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QLineEdit, QMainWindow, QMenu, QMessageBox, QPushButton,
                               QSlider, QSpinBox, QSystemTrayIcon, QVBoxLayout, QWidget)

APP_TITLE = 'CS2 聊天翻译助手'
APP_VERSION = '4.5'
SETTINGS_NAME = 'config.json'
DEBUG_NAME = 'debug_raw.log'
MYMEMORY = 'https://api.mymemory.translated.net/get'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'

# ---------------------------------------------------------------- 配色
C_BG = '#141518'
C_BAR = '#1e1f22'
C_FIELD = '#2d2f33'
C_FIELD2 = '#3a3d42'
C_FG = '#f0f0f0'
C_DIM = '#9aa0a6'
C_TS = '#8a8f98'
C_NAME = '#7fb3ff'
C_TRANS = '#8ec07c'
C_ERR = '#e5a54b'
C_START = '#2f6f4f'
C_STOP = '#9b2c2c'
C_ACCENT = '#58c4e6'


# ---------------------------------------------------------------- 主题
THEMES = {
    'A': dict(name='A 扁平暗色', style='rows',
              bar='#141518', field='#24262b', field2='#33363c',
              accent='#4cc2ff', accent_fg='#0b1620', fg='#eef1f4',
              ts='#8b95a1', namec='#7fb3ff', trans='#7fd4ff',
              radius=8, sidebar=False),
    'B': dict(name='B 玻璃拟态', style='cards',
              bar='#151821', field='#232733', field2='#313746',
              accent='#8ab4ff', accent_fg='#0d1526', fg='#f4f7fb',
              ts='#a9b6c6', namec='#8ab4ff', trans='#a8d8ff',
              radius=14, sidebar=False),
    'C': dict(name='C 侧栏气泡', style='bubbles',
              bar='#101216', field='#1c2026', field2='#2a3038',
              accent='#37c86b', accent_fg='#08140c', fg='#f2f5f8',
              ts='#6f7883', namec='#8ab4ff', trans='#8fe0a8',
              radius=12, sidebar=True),
    'E': dict(name='E 亮色浅调', style='cards',
              bar='#e9ecf1', field='#ffffff', field2='#d3d8e0',
              accent='#2f6fed', accent_fg='#ffffff', fg='#1b1f24',
              ts='#7b828c', namec='#2f6fed', trans='#1f7a4d',
              radius=12, sidebar=False, shadow=False, light=True,
              halo='#ffffff', sys_fg='#12161c',
              surface='#ffffff', surface_a=238, surface_border='#0b1220', surface_ba=22),
    'F': dict(name='F 樱花粉', style='bubbles',
              bar='#1a1216', field='#2a1d24', field2='#3a2a33',
              accent='#ff8fb1', accent_fg='#2a0d18', fg='#ffeef3',
              ts='#c9a3b2', namec='#ffb3c9', trans='#ffd1e0',
              radius=16, sidebar=False,
              surface='#2a1c23', surface_a=215, surface_border='#ff8fb1', surface_ba=90,
              mine_fill='#7a3550', mine_a=225, mine_fg='#ffe9f0'),
    'G': dict(name='G 霓虹赛博', style='hud',
              bar='#0a0912', field='#141026', field2='#241a44',
              accent='#00e5ff', accent_fg='#001018', fg='#e8f7ff',
              ts='#8f7bff', namec='#ff2fd0', trans='#00e5ff',
              radius=2, sidebar=False),
    'H': dict(name='H 极简黑白', style='rows',
              bar='#0d0d0d', field='#1a1a1a', field2='#262626',
              accent='#ffffff', accent_fg='#000000', fg='#f2f2f2',
              ts='#8a8a8a', namec='#ffffff', trans='#c9c9c9',
              radius=4, sidebar=False),
    'I': dict(name='I 军绿雷达', style='hud',
              bar='#0e120e', field='#161c16', field2='#243024',
              accent='#9acd32', accent_fg='#0e120e', fg='#e6efd8',
              ts='#8a9a6a', namec='#b7d97a', trans='#c6e08a',
              radius=0, sidebar=False),
    'J': dict(name='J 深海蓝', style='cards',
              bar='#0b1220', field='#131c2e', field2='#1e2a42',
              accent='#6fb3ff', accent_fg='#071018', fg='#eaf2ff',
              ts='#8fa3c4', namec='#8cc3ff', trans='#9fe0ff',
              radius=12, sidebar=False,
              surface='#101a2c', surface_a=150,
              surface_border='#6fb3ff', surface_ba=70),
    'D': dict(name='D HUD 终端', style='hud',
              bar='#0a0f0c', field='#101613', field2='#1e2a22',
              accent='#57e389', accent_fg='#08140c', fg='#e8f5ec',
              ts='#7f9187', namec='#c9f2d4', trans='#7fe3a4',
              radius=2, sidebar=False),
}


_ORDER = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J']
THEMES = {k: THEMES[k] for k in _ORDER if k in THEMES}


def theme_of(name):
    return THEMES.get((name or 'A').upper()[:1], THEMES['A'])


# ---------------------------------------------------------------- 配置

def _gllog(msg):
    if not os.environ.get('CS2_QT_DEBUG'):
        return
    try:
        with open(os.path.join(app_dir(), '_gl.log'), 'a', encoding='utf-8') as f:
            f.write('%s %s\n' % (time.strftime('%H:%M:%S'), msg))
    except Exception:
        pass

_CRASH_LOCK = threading.Lock()


def crash_log(text):
    try:
        with _CRASH_LOCK:
            with open(os.path.join(app_dir(), 'crash.log'), 'a', encoding='utf-8') as f:
                f.write('\n==== %s ====\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
                f.write(text if text.endswith('\n') else text + '\n')
    except Exception:
        pass


def safe(fn):
    """包一层：任何异常只写日志，不让 PySide6 杀掉进程"""
    import functools

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception:
            import traceback
            crash_log(traceback.format_exc())
            return None
    return wrapper


def install_crash_guard():
    import traceback

    def hook(exc_type, exc, tb):
        crash_log(''.join(traceback.format_exception(exc_type, exc, tb)))

    sys.excepthook = hook

    def thook(args):
        crash_log(''.join(traceback.format_exception(args.exc_type, args.exc_value,
                                                     args.exc_traceback)))
    threading.excepthook = thook


def app_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


RUN_KEY = r'Software\\Microsoft\\Windows\\CurrentVersion\\Run'
RUN_NAME = 'CS2ChatTranslator'


def get_autostart():
    import winreg
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY)
        winreg.QueryValueEx(k, RUN_NAME)
        return True
    except Exception:
        return False


def set_autostart(on):
    import winreg
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE)
        if on:
            if getattr(sys, 'frozen', False):
                cmd = '"%s"' % os.path.abspath(sys.executable)
            else:
                cmd = '"%s" "%s"' % (sys.executable, os.path.abspath(__file__))
            winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(k, RUN_NAME)
            except FileNotFoundError:
                pass
        winreg.CloseKey(k)
        return True
    except Exception:
        return False


def config_path():
    return os.path.join(app_dir(), SETTINGS_NAME)


def load_config():
    try:
        with open(config_path(), 'r', encoding='utf-8-sig') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def save_config(d):
    try:
        with open(config_path(), 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


# ---------------------------------------------------------------- 语言判断 / 解析
CJK = re.compile('[\u4e00-\u9fff]')
CYRILLIC = re.compile('[\u0400-\u04FF]')
PL_CHARS = re.compile('[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]')
PT_CHARS = re.compile('[ãõçáéíóúâêôÃÕÇÁÉÍÓÚÂÊÔ]')
DE_CHARS = re.compile('[äöüßÄÖÜ]')

LANG_NAMES = {'zh-CN': '简体中文', 'en': '英语', 'pl': '波兰语', 'pt': '葡萄牙语',
              'de': '德语', 'ru': '俄语', 'es': '西班牙语', 'fr': '法语'}
TARGET_LANGS = ['en', 'pl', 'pt', 'de', 'ru', 'es', 'fr']


def guess_source(text):
    if CJK.search(text):
        return 'zh-CN'
    if CYRILLIC.search(text):
        return 'ru'
    if PL_CHARS.search(text):
        return 'pl'
    if PT_CHARS.search(text):
        return 'pt'
    if DE_CHARS.search(text):
        return 'de'
    return 'en'


def source_candidates(text):
    first = guess_source(text)
    ordered = [first]
    for lang in ('en', 'ru', 'pl', 'pt', 'de', 'es', 'fr'):
        if lang not in ordered:
            ordered.append(lang)
    return ordered


def _norm(s):
    return re.sub(r'[\s\W_]+', '', s or '').lower()


def _differs(out, src):
    a = _norm(out)
    b = _norm(src)
    return bool(a) and a != b


PREFIX_TS = re.compile(r'(\d{1,2}:\d{2}:\d{2})')
CHAT_LINE_RE = re.compile(
    r'^\s*(?:\d{1,2}/\d{1,2}\s+\d{1,2}:\d{2}:\d{2}\s*)?'
    r'\[(?P<chan>ALL|TEAM|T|CT|SPEC|SPECTATOR)\][\s\u200e]+(?P<rest>.+)$', re.I)
NAME_MSG_RE = re.compile(r'^(?P<name>.{1,48}?)\s*[:：]\s*(?P<msg>.{1,400})$')
ZERO_WIDTH = dict.fromkeys(map(ord, '\u200b\u200c\u200d\u200e\u200f\ufeff'), None)
INLINE_TAG_RE = re.compile(r'\s*\[(?:DEAD|BOT|SPEC|ALL|TEAM)\]\s*', re.I)
SUBSYSTEM_RE = re.compile(r'^\[\s*([A-Za-z0-9_ ]+?)\s*\]')
SUBSYSTEM_TAGS = ('rendersystem', 'inputsystem', 'materialsystem', 'resourcesystem',
                  'filesystem', 'soundsystem', 'client', 'server', 'engine', 'net',
                  'steam', 'panorama', 'v8', 'scene', 'particles', 'animation',
                  'physics', 'ai', 'audio', 'sound', 'script', 'tier0', 'vstdlib',
                  'gameui', 'host', 'svg', 'cef', 'gpu', 'driver', 'dx11', 'vulkan')
NOISE_NAME_PREFIX = (
    'connecting', 'connection', 'setting', 'unknown', 'error', 'warning', 'host_',
    'cl_', 'sv_', 'exec', 'execing', 'loading', 'loaded', 'signon', 'voice_',
    'sound_', 'net_', 'shader', 'material', 'resources', 'pure', 'console',
    'startup', 'init', 'map ', 'cvar', 'convar', 'server restart', 'pagefile',
    'creating', 'created', 'successfully', 'executing', 'unloading', 'unloaded',
    'changed', 'changing', 'attempting', 'starting', 'shutting', 'precache',
    'spawning', 'spawned', 'unrecognized', 'invalid', 'missing', 'could not',
    "couldn't", 'failed', 'found ', 'using ', 'shutdown', 'downloading',
    'uploading', 'adding ', 'removing ', 'registered', 'estimated', 'restored',
    'saved', 'writing', 'reading', 'opening', 'closed', 'resetting', 'reloading',
    'disconnecting', 'connected')
NOISE_WORDS = ('unknown command', 'unknown cvar', 'failed to load', 'not found',
               'host_writeconfig', "couldn't exec")
DECOR = ('»', '«', '★', '☆', '▶', '◀', '●', '○', '◆', '◇', '■', '□',
         '⭐', '🔥', '⚡')
SERVER_WORDS = ('服务器', '公告', '系统', '提示', '通知', '管理员', 'server',
                'admin', 'notice', 'announce', 'advertisement', '广告')
DOMAIN_RE = re.compile(r'\b[\w-]+\.(?:pl|com|net|gg|cn|ru|de|org|top|xyz|tv|io|uk|br)\b', re.I)
SYSTEM_RE = re.compile(
    r'(加入了游戏|进入了服务器|离开了游戏|退出游戏|已连接|已断开|掉线|'
    r'joined the game|left the game|disconnected|has joined|has left|'
    r'自杀|suicide|killed himself|killed herself)', re.I)
BOT_RE = re.compile(r'(电脑玩家|\(bot\)|\[bot\]|\bbot\b|\bbots\b)', re.I)

SCOPE_ITEMS = [('player', '玩家聊天', True), ('server', '服务器公告', False),
               ('system', '系统提示', True), ('bot', '电脑玩家(BOT)', True),
               ('self', '我自己的消息', True)]
SCOPE_DEFAULTS = {k: d for k, _l, d in SCOPE_ITEMS}


def classify(name, msg, own_name=''):
    n = (name or '').strip()
    if own_name and n.lower() == own_name.strip().lower():
        return 'self'
    if BOT_RE.search(n):
        return 'bot'
    low = n.lower()
    if (any(d in n for d in DECOR) or DOMAIN_RE.search(n)
            or any(w in low for w in SERVER_WORDS)
            or msg.startswith('!') or msg.startswith('/')):
        return 'server'
    if SYSTEM_RE.search(msg):
        return 'system'
    return 'player'


def parse_chat(line, own_name=''):
    s = (line or '').rstrip('\r\n')
    if not s or len(s) > 600:
        return None
    s = s.translate(ZERO_WIDTH)
    m = CHAT_LINE_RE.match(s)
    if not m:
        return None
    rest = INLINE_TAG_RE.sub(' ', m.group('rest').strip()).strip()
    m2 = NAME_MSG_RE.match(rest)
    if not m2:
        return None
    name = INLINE_TAG_RE.sub(' ', m2.group('name').strip()).strip()
    msg = m2.group('msg').strip()
    if not name or not msg:
        return None
    low_name = name.lower()
    if any(low_name.startswith(p) for p in NOISE_NAME_PREFIX):
        return None
    mt = SUBSYSTEM_RE.match(name)
    if mt and mt.group(1).strip().lower().replace(' ', '') in SUBSYSTEM_TAGS:
        return None
    if len(name) > 48 or name.count(' ') > 6:
        return None
    if not re.search(r'[0-9A-Za-z\u4e00-\u9fff\u0400-\u04FF]', msg):
        return None
    cat = classify(name, msg, own_name)
    if cat != 'server':
        low = (name + ' ' + msg).lower()
        if any(w in low for w in NOISE_WORDS):
            return None
    return name, msg, cat


def find_console_log():
    import winreg
    candidates = []
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam')
        steam = winreg.QueryValueEx(k, 'SteamPath')[0]
        if steam:
            candidates.append(steam)
    except Exception:
        pass
    candidates += ['C:\\Program Files (x86)\\Steam', 'C:\\Steam']
    libs = []
    for steam in list(candidates):
        vdf = os.path.join(steam, 'steamapps', 'libraryfolders.vdf')
        if os.path.isfile(vdf):
            try:
                txt = open(vdf, 'r', encoding='utf-8', errors='ignore').read()
                libs += re.findall(r'"path"\s*"([^"]+)"', txt)
            except Exception:
                pass
    libs = list(dict.fromkeys(libs + candidates))
    rel = os.path.join('steamapps', 'common', 'Counter-Strike Global Offensive',
                       'game', 'csgo', 'console.log')
    for lib in libs:
        p = os.path.join(lib.replace('\\\\', '\\'), rel)
        if os.path.isfile(p):
            return p
    return ''


# ---------------------------------------------------------------- 翻译
class RateLimited(Exception):
    pass


class TranslateError(Exception):
    pass


def _net_reason(e):
    s = str(e)
    reason = getattr(e, 'reason', None)
    if reason is not None:
        s = str(reason)
    if '10061' in s:
        return '连接被拒绝（代理没开或端口不对）'
    if '10060' in s or 'timed out' in s.lower():
        return '连接超时（网络不通）'
    if '10054' in s or 'reset' in s.lower():
        return '连接被重置（可能被拦截）'
    if 'getaddrinfo' in s.lower() or 'name or service' in s.lower():
        return '域名解析失败'
    return s


class Translator:
    def __init__(self, proxy='', api_base='', api_key='', api_model='', email=''):
        import urllib.request
        self.urllib = urllib.request
        self.proxy = (proxy or '').strip()
        self.email = (email or '').strip()
        self.api_base = (api_base or '').strip()
        self.api_key = (api_key or '').strip()
        self.api_model = (api_model or '').strip() or 'deepseek-chat'
        self.cache = {}
        self.fail_cache = {}
        self.lock = threading.Lock()

    def _opener(self, use_proxy=True):
        req = self.urllib
        if use_proxy and self.proxy:
            return req.build_opener(req.ProxyHandler({'http': self.proxy, 'https': self.proxy}))
        if not use_proxy:
            return req.build_opener(req.ProxyHandler({}))
        return req.build_opener()

    def _open(self, request, timeout):
        last = None
        for use_proxy in (True, False):
            try:
                return self._opener(use_proxy).open(request, timeout=timeout)
            except self.urllib.HTTPError:
                raise
            except Exception as e:
                last = e
        raise last if last else TranslateError('网络错误')

    def _http(self, url, timeout=15):
        import urllib.error
        last = None
        for attempt in range(3):
            try:
                req = self.urllib.Request(url, headers={'User-Agent': UA})
                with self._open(req, timeout) as r:
                    return r.read().decode('utf-8', 'replace')
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    time.sleep(1.5 * (attempt + 1))
                    last = e
                    continue
                body = ''
                try:
                    body = e.read().decode('utf-8', 'replace')[:160]
                except Exception:
                    pass
                raise TranslateError('HTTP %s %s' % (e.code, body.strip()))
            except Exception as e:
                last = e
                if attempt < 2:
                    time.sleep(0.8 * (attempt + 1))
        if isinstance(last, urllib.error.HTTPError) and last.code == 429:
            raise RateLimited('免费接口限流（HTTP 429）')
        raise TranslateError(_net_reason(last) if last else '网络错误')

    def _llm(self, text, tl):
        import urllib.error
        base = (self.api_base or 'https://api.deepseek.com/v1').rstrip('/')
        url = base + '/chat/completions'
        target = LANG_NAMES.get(tl, tl)
        payload = {
            'model': self.api_model,
            'messages': [
                {'role': 'system',
                 'content': ('你是 CS2 游戏聊天翻译器。把用户发来的聊天内容翻译成%s。'
                             '只输出译文本身，不要解释、不要加引号、不要重复原文。'
                             '遇到 gg/wp/rush b 这类游戏俚语要翻译成对应的目标语言口语。') % target},
                {'role': 'user', 'content': text},
            ],
            'temperature': 0.2,
            'max_tokens': 300,
        }
        data = json.dumps(payload).encode('utf-8')
        req = self.urllib.Request(url, data=data, headers={
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + self.api_key,
        })
        raw = None
        for attempt in range(3):
            try:
                with self._open(req, 20) as r:
                    raw = r.read().decode('utf-8', 'replace')
                break
            except urllib.error.HTTPError as e:
                body = ''
                try:
                    body = e.read().decode('utf-8', 'replace')[:200]
                except Exception:
                    pass
                if e.code in (401, 403):
                    raise TranslateError('API Key 无效或无权限（HTTP %s）' % e.code)
                if e.code == 402:
                    raise TranslateError('账户余额不足（HTTP 402）')
                if e.code == 429:
                    if attempt < 2:
                        time.sleep(2.0 * (attempt + 1))
                        continue
                    raise RateLimited('AI 接口限流（HTTP 429）')
                if 500 <= e.code < 600 and attempt < 2:
                    time.sleep(1.0 * (attempt + 1))
                    continue
                raise TranslateError('AI 接口错误 HTTP %s %s' % (e.code, body.strip()))
            except Exception as e:
                if attempt < 2:
                    time.sleep(0.9 * (attempt + 1))
                    continue
                raise TranslateError('AI 接口连不上：%s' % _net_reason(e))
        if raw is None:
            raise TranslateError('AI 接口失败')
        try:
            j = json.loads(raw)
            out = (j['choices'][0]['message']['content'] or '').strip()
        except Exception:
            raise TranslateError('AI 返回格式异常：%s' % raw[:120])
        if len(out) >= 2 and out[0] == out[-1] and out[0] in '"\'“”':
            out = out[1:-1].strip()
        return out

    def _mymemory(self, text, sl, tl):
        import urllib.parse
        q = text.encode('utf-8')[:480].decode('utf-8', 'ignore')
        url = '%s?q=%s&langpair=%s' % (MYMEMORY, urllib.parse.quote(q),
                                       urllib.parse.quote(sl + '|' + tl))
        if self.email:
            url += '&de=' + urllib.parse.quote(self.email)
        data = json.loads(self._http(url))
        if data.get('responseStatus') != 200:
            raise TranslateError('免费接口返回：%s' % (data.get('responseDetails') or '未知错误'))
        return data['responseData']['translatedText']

    def translate(self, text, tl='zh-CN', sl=None):
        text = (text or '').strip()
        if not text:
            return ''
        if tl == 'zh-CN' and CJK.search(text):
            return text
        now = time.time()
        key = (text, sl, tl)
        with self.lock:
            if key in self.cache:
                return self.cache[key]
            hit = self.fail_cache.get(key)
            if hit and now - hit[0] < 20:
                raise TranslateError(hit[1])
        errors = []
        if self.api_key:
            try:
                out = (self._llm(text, tl) or '').strip()
                if out:
                    with self.lock:
                        self.cache[key] = out
                    return out
                errors.append('AI：返回空内容')
            except RateLimited:
                raise
            except TranslateError as e:
                errors.append('AI：%s' % e)
            except Exception as e:
                errors.append('AI：%s' % e)
        if not self.api_key or errors:
            for src in source_candidates(text)[:3]:
                if src == tl:
                    continue
                try:
                    out = (self._mymemory(text, src, tl) or '').strip()
                    if out and _differs(out, text):
                        with self.lock:
                            self.cache[key] = out
                        return out
                except RateLimited:
                    errors.append('免费接口：限流')
                    break
                except Exception as e:
                    errors.append('免费接口：%s' % e)
                    break
        msg = ' / '.join(dict.fromkeys(errors)) or '未知错误'
        with self.lock:
            self.fail_cache[key] = (now, msg)
        raise TranslateError(msg)


# ---------------------------------------------------------------- GL 常量 / 着色器
VERT_SRC = """
#version 330 core
layout(location=0) in vec2 aPos;
layout(location=1) in vec2 aUV;
out vec2 vUV;
uniform vec2 uQuad;
uniform vec2 uScale;
uniform vec2 uOffset;
void main() {
    vUV = aUV * uScale + uOffset;
    gl_Position = vec4(aPos * uQuad, 0.0, 1.0);
}
"""

FRAG_SRC = """
#version 330 core
in vec2 vUV;
out vec4 fragColor;
uniform sampler2D uTex;
uniform float uDim;
void main() {
    vec4 c = texture(uTex, vUV);
    float d = uDim;
    fragColor = vec4(c.rgb * (1.0 - d), 1.0);
}
"""

TEXT_FRAG = """
#version 330 core
in vec2 vUV;
out vec4 fragColor;
uniform sampler2D uTex;
void main() {
    fragColor = texture(uTex, vUV);
}
"""

QUAD = array.array('f', [
    -1.0, -1.0, 0.0, 1.0,
    1.0, -1.0, 1.0, 1.0,
    1.0, 1.0, 1.0, 0.0,
    -1.0, -1.0, 0.0, 1.0,
    1.0, 1.0, 1.0, 0.0,
    -1.0, 1.0, 0.0, 0.0,
])


def webp_durations(path):
    """从 ANMF 块里读每帧真实时长（PIL 对 webp 不给 duration）"""
    try:
        data = open(path, 'rb').read()
        n = len(data)
        i = 12
        out = []
        while i + 8 <= n:
            tag = data[i:i + 4]
            size = int.from_bytes(data[i + 4:i + 8], 'little')
            if tag == b'ANMF':
                base = i + 8
                out.append(int.from_bytes(data[base + 12:base + 15], 'little'))
            i += 8 + size + (size & 1)
        return out
    except Exception:
        return []


class Backdrop:
    """背景素材：静态图（运镜）或动图（PIL 逐帧解码）"""

    MAX_W = 2560

    def __init__(self, path=''):
        self.path = (path or '').strip()
        self.qimage = None
        self.w = self.h = 0
        self.error = ''
        self.animated = False
        self.n_frames = 1
        self.durations = []
        self._pil = None
        self._pil_size = (0, 0)
        self._cache = {}
        self._buf = {}
        self._buf_lock = threading.Lock()
        self._decode_lock = threading.Lock()
        self._want = 0
        self._worker = None
        self._worker_stop = threading.Event()
        self.MAX_BUFFER = 24
        self._load()

    def ok(self):
        return self.qimage is not None

    def _load(self):
        self.qimage = None
        self.animated = False
        self.n_frames = 1
        self.durations = []
        self._pil = None
        self._cache = {}
        if not self.path or not os.path.isfile(self.path):
            if self.path:
                self.error = '文件不存在'
            return
        # 1) 先用 PIL 判断是不是动图
        try:
            from PIL import Image  # noqa: E402
            im = Image.open(self.path)
            n = int(getattr(im, 'n_frames', 1) or 1)
            if n > 1:
                self._pil = im
                self.n_frames = n
                durs = []
                for i in range(n):
                    try:
                        im.seek(i)
                        d = int(im.info.get('duration') or 80)
                    except Exception:
                        d = 80
                    durs.append(max(20, min(2000, d)))
                try:
                    im.seek(0)
                except Exception:
                    pass
                if self.path.lower().endswith('.webp'):
                    wd = webp_durations(self.path)
                    if wd and len(wd) == n:
                        durs = [max(20, min(2000, int(d) or 80)) for d in wd]
                self.durations = durs
                self.animated = True
                first = self.frame_image(0)
                if first is not None:
                    self.qimage = first
                    self.w, self.h = first.width(), first.height()
                    return
        except Exception as e:
            self.error = str(e)
        # 2) 静态图：QImage 直接读
        try:
            img = QImage(self.path)
            if not img.isNull():
                self.qimage = img.convertToFormat(QImage.Format_RGBA8888)
                self.w, self.h = self.qimage.width(), self.qimage.height()
                return
        except Exception:
            pass
        # 3) PIL 兜底（单帧）
        try:
            from PIL import Image
            im = Image.open(self.path).convert('RGBA')
            data = im.tobytes('raw', 'RGBA')
            qi = QImage(data, im.width, im.height, QImage.Format_RGBA8888).copy()
            self.qimage = qi
            self.w, self.h = qi.width(), qi.height()
        except Exception as e:
            self.error = str(e)
            self.qimage = None

    def start_prefetch(self, start=0):
        """后台线程按顺序预解码，UI 线程只取不解析"""
        if not self.animated or self._worker is not None:
            return
        self._want = start % max(1, self.n_frames)
        self._worker_stop.clear()
        self._worker = threading.Thread(target=self._decode_loop, daemon=True)
        self._worker.start()

    def stop_prefetch(self, join=True):
        self._worker_stop.set()
        w = self._worker
        self._worker = None
        if join and w is not None and w.is_alive():
            try:
                w.join(timeout=1.5)
            except Exception:
                pass
        with self._buf_lock:
            self._buf.clear()

    def _decode_loop(self):
        while not self._worker_stop.is_set():
            try:
                n = max(1, self.n_frames)
                with self._buf_lock:
                    target = self._want
                    missing = [i % n for i in range(target, target + 18)
                               if (i % n) not in self._buf]
                if not missing:
                    time.sleep(0.008)
                    continue
                idx = missing[0]
                img = self._decode_one(idx)
                if img is None:
                    time.sleep(0.02)
                    continue
                with self._buf_lock:
                    self._buf[idx] = img
                    # 只保留目标附近 MAX_BUFFER 帧，避免内存无限涨
                    ahead = [i % n for i in range(target, target + self.MAX_BUFFER)]
                    for k in list(self._buf):
                        if k not in ahead:
                            del self._buf[k]
            except Exception as e:
                crash_log('prefetch: %r' % (e,))
                time.sleep(0.05)

    def _decode_one(self, idx):
        try:
            from PIL import Image
            with self._decode_lock:
                return self._decode_one_locked(idx)
        except Exception:
            return None

    def _decode_one_locked(self, idx):
        try:
            from PIL import Image
            self._pil.seek(idx)
            rgba = self._pil.convert('RGBA')
            if rgba.width > self.MAX_W:
                ratio = self.MAX_W / float(rgba.width)
                rgba = rgba.resize((self.MAX_W, max(1, int(rgba.height * ratio))), Image.LANCZOS)
            data = rgba.tobytes('raw', 'RGBA')
            return QImage(data, rgba.width, rgba.height, QImage.Format_RGBA8888).copy()
        except Exception:
            return None

    def get_frame(self, idx):
        idx = idx % max(1, self.n_frames)
        with self._buf_lock:
            img = self._buf.get(idx)
        self._want = idx
        return img

    def frame_image(self, idx):
        """解码第 idx 帧（带缓存 + 超过宽度上限的缩放）"""
        if not self.animated or self._pil is None:
            return self.qimage
        from PIL import Image
        idx = idx % max(1, self.n_frames)
        hit = self._cache.get(idx)
        if hit is not None:
            return hit
        try:
            with self._decode_lock:
                self._pil.seek(idx)
                rgba = self._pil.convert('RGBA')
            if rgba.width > self.MAX_W:
                ratio = self.MAX_W / float(rgba.width)
                rgba = rgba.resize((self.MAX_W, max(1, int(rgba.height * ratio))), Image.LANCZOS)
            data = rgba.tobytes('raw', 'RGBA')
            qi = QImage(data, rgba.width, rgba.height, QImage.Format_RGBA8888).copy()
            if len(self._cache) > 160:
                self._cache.clear()
            self._cache[idx] = qi
            return qi
        except Exception:
            return self.qimage


class LogView(QOpenGLWidget):
    """聊天区：GPU 背景 + QPainter 文字。"""

    ZOOM = 0.075
    PERIOD = 6.0

    sig_fps = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(320, 200)
        self.entries = []
        self.scroll = 0.0
        self.stick = True
        self.backdrop = None
        self.dim = 0.55
        self.fit = 'cover'
        self.fps = 0            # 0 = 不限（跟显示器刷新率）
        self.show_orig = True

        self._prog = None
        self._prog_text = None
        self._tex_text = None
        self._text_tex_dirty = True
        self._text_tex_size = (0, 0)
        self._vao = None
        self._vbo = None
        self._tex = None
        self._tex_size = (0, 0)
        self._frame_idx = 0
        self._frame_clock = 0.0
        self._t0 = time.time()
        self._last_frame = -1
        self._anim_frame = 0
        self._fps_clock = time.time()
        self._fps_count = 0
        self._text_img = None
        self._text_dirty = True
        self._text_scroll = None
        self._text_entries = -1
        self.theme_name = 'A'
        self.theme = theme_of('A')
        self.colors = {}               # 自定义文字颜色：fg/trans/name/ts
        self.layout_mode = 'list'      # list | subtitle
        self.float_offset = 0          # 0 = 最新
        self._float_ts = 0.0
        self.font_family = 'Microsoft YaHei UI'
        self.font_size = 11
        self._font = QFont(self.font_family, self.font_size)
        self._font_small = QFont('SimSun', 9)
        self._typing = False
        self._total_h = 0.0
        self._view_h = 1.0
        self._scroll_target = 0.0
        self._scroll_timer = QTimer(self)
        self._scroll_timer.setInterval(16)
        self._scroll_timer.timeout.connect(self._animate_scroll)
        self._bar_drag = False
        self._bar_grab = 0.0
        self._sel_a = None
        self._sel_b = None
        self._sel_drag = False
        self.setFocusPolicy(Qt.StrongFocus)

        self._timer = QTimer(self)
        self._timer.timeout.connect(safe(self._on_tick))
        self._timer.setTimerType(Qt.PreciseTimer)
        self._apply_timer()

    # ---------------- 背景 ----------------
    def set_backdrop(self, path='', dim=0.55, fit='cover'):
        self.dim = max(0.0, min(0.95, float(dim)))
        new_fit = fit if fit in ('cover', 'contain', 'stretch') else 'cover'
        # 同一个文件：只改参数，绝不重新解码（拖滑杆时每秒几十次）
        path = (path or '').strip()
        if self.backdrop is not None and self.backdrop.ok() and self.backdrop.path == path:
            if self.fit != new_fit:
                self.fit = new_fit
                self._text_dirty = True
            self.update()
            return
        self.fit = new_fit
        if self.backdrop is not None and hasattr(self.backdrop, 'stop_prefetch'):
            self.backdrop.stop_prefetch()
        new = Backdrop(path) if path else None
        _gllog('set_backdrop path=%r ok=%s err=%r' % (path, bool(new and new.ok()), getattr(new, 'error', '')))
        if new and self.backdrop and new.path == self.backdrop.path and new.ok():
            self.backdrop.dim = self.dim
        else:
            self.backdrop = new if (new and new.ok()) else None
        self._frame_idx = 0
        self._frame_clock = 0.0
        self._t0 = time.time()
        if self.backdrop and self.backdrop.ok() and self._tex:
            self._upload_texture(self.backdrop.qimage)
            if self.backdrop.animated:
                self.backdrop.start_prefetch(self._frame_idx)
        self.update()

    def set_colors(self, colors):
        self.colors = {k: v for k, v in (colors or {}).items() if v}
        self._text_dirty = True
        self.update()

    def _theme_colors(self):
        th = dict(self.theme)
        for key in ('fg', 'trans', 'namec', 'ts'):
            v = self.colors.get({'namec': 'name'}.get(key, key))
            if v:
                th[key] = v
        return th

    def set_layout_mode(self, mode):
        self.layout_mode = mode if mode in ('subtitle', 'compact') else 'list'
        self._text_dirty = True
        self.update()

    def set_theme(self, name):
        self.theme_name = (name or 'A').upper()[:1]
        self.theme = theme_of(self.theme_name)
        for e in self.entries:
            e.pop('_lines', None)
        self._text_dirty = True
        self.update()

    def set_font(self, family, size):
        self.font_family = family or 'SimSun'
        self.font_size = max(7, min(40, int(size)))
        self._font = QFont(self.font_family, self.font_size)
        for e in self.entries:
            e.pop('_lines', None)
        self._text_dirty = True
        self.update()

    def set_show_orig(self, v):
        self.show_orig = bool(v)
        self.update()

    def set_fps(self, fps):
        self.fps = int(fps)
        self._apply_timer()

    def event(self, ev):
        try:
            return super().event(ev)
        except Exception:
            import traceback
            crash_log(traceback.format_exc())
            return False

    def showEvent(self, ev):
        super().showEvent(ev)
        self._apply_timer()

    def hideEvent(self, ev):
        self._timer.stop()
        super().hideEvent(ev)

    def changeEvent(self, ev):
        try:
            if ev.type() == QEvent.WindowStateChange:
                w = self.window()
                if w.isMinimized():
                    self._timer.stop()
                else:
                    self._apply_timer()
        except Exception:
            pass
        super().changeEvent(ev)

    def _apply_timer(self):
        if self.fps and self.fps > 0:
            self._timer.start(max(1, int(round(1000.0 / self.fps))))
        else:
            self._timer.start(0)

    # ---------------- 内容 ----------------
    def add_sys(self, msg):
        self.entries.append({'sys': msg})
        self._after_add()

    def add_chat(self, ts, name, orig, trans=None, err=None, hide_orig=False, mine=False):
        self.entries.append({'ts': ts, 'name': name, 'orig': orig, 'trans': trans,
                             'err': err, 'hide_orig': hide_orig, 'mine': bool(mine),
                             '_t': time.time()})
        self._after_add()

    def _after_add(self):
        self._text_dirty = True
        if len(self.entries) > 4000:
            del self.entries[:-2000]
        self.update()

    def clear(self):
        self.entries = []
        self.scroll = 0.0
        self.update()

    # ---------------- GL ----------------
    def initializeGL(self):
        _gllog('initializeGL')
        GL.glClearColor(0.078, 0.082, 0.094, 1.0)
        prog = GL.glCreateProgram()
        vs = GL.glCreateShader(GL.GL_VERTEX_SHADER)
        GL.glShaderSource(vs, VERT_SRC)
        GL.glCompileShader(vs)
        fs = GL.glCreateShader(GL.GL_FRAGMENT_SHADER)
        GL.glShaderSource(fs, FRAG_SRC)
        GL.glCompileShader(fs)
        for sh, tag in ((vs, 'vert'), (fs, 'frag')):
            if not GL.glGetShaderiv(sh, GL.GL_COMPILE_STATUS):
                _gllog('shader %s fail: %r' % (tag, GL.glGetShaderInfoLog(sh)))
        GL.glAttachShader(prog, vs)
        GL.glAttachShader(prog, fs)
        GL.glLinkProgram(prog)
        if not GL.glGetProgramiv(prog, GL.GL_LINK_STATUS):
            _gllog('link fail: %r' % GL.glGetProgramInfoLog(prog))
        self._prog = prog

        self._vao = GL.glGenVertexArrays(1)
        self._vbo = GL.glGenBuffers(1)
        GL.glBindVertexArray(self._vao)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self._vbo)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, QUAD.tobytes(), GL.GL_STATIC_DRAW)
        GL.glEnableVertexAttribArray(0)
        GL.glVertexAttribPointer(0, 2, GL.GL_FLOAT, GL.GL_FALSE, 16, GL.ctypes.c_void_p(0))
        GL.glEnableVertexAttribArray(1)
        GL.glVertexAttribPointer(1, 2, GL.GL_FLOAT, GL.GL_FALSE, 16, GL.ctypes.c_void_p(8))
        GL.glBindVertexArray(0)

        # 文字层着色器（只采样，保留 alpha，用于混合）
        tp = GL.glCreateProgram()
        tvs = GL.glCreateShader(GL.GL_VERTEX_SHADER)
        GL.glShaderSource(tvs, VERT_SRC)
        GL.glCompileShader(tvs)
        tfs = GL.glCreateShader(GL.GL_FRAGMENT_SHADER)
        GL.glShaderSource(tfs, TEXT_FRAG)
        GL.glCompileShader(tfs)
        GL.glAttachShader(tp, tvs)
        GL.glAttachShader(tp, tfs)
        GL.glLinkProgram(tp)
        self._prog_text = tp

        self._tex = GL.glGenTextures(1)
        GL.glBindTexture(GL.GL_TEXTURE_2D, self._tex)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_LINEAR)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_S, GL.GL_CLAMP_TO_EDGE)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_T, GL.GL_CLAMP_TO_EDGE)
        self._tex_text = GL.glGenTextures(1)
        GL.glBindTexture(GL.GL_TEXTURE_2D, self._tex_text)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_LINEAR)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_S, GL.GL_CLAMP_TO_EDGE)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_T, GL.GL_CLAMP_TO_EDGE)
        if self.backdrop and self.backdrop.ok():
            self._upload_texture(self.backdrop.qimage)
            if self.backdrop.animated:
                self.backdrop.start_prefetch(self._frame_idx)
        self.update()

    def _upload_texture(self, qimg):
        if qimg is None or qimg.isNull() or not self._tex:
            return
        img = qimg.convertToFormat(QImage.Format_RGBA8888)
        w, h = img.width(), img.height()
        ptr = bytes(img.constBits())
        same = (self._tex_size == (w, h))
        GL.glBindTexture(GL.GL_TEXTURE_2D, self._tex)
        GL.glPixelStorei(GL.GL_UNPACK_ALIGNMENT, 1)
        if same:
            GL.glTexSubImage2D(GL.GL_TEXTURE_2D, 0, 0, 0, w, h,
                               GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, ptr)
        else:
            GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA, w, h, 0,
                            GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, ptr)
            # 只有缩小显示时才需要 mipmap；放大时白算而且每帧都很贵
            need_mip = (self.fit == 'cover' and w > self.width() * 1.05)
            if need_mip:
                GL.glGenerateMipmap(GL.GL_TEXTURE_2D)
                GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER,
                                   GL.GL_LINEAR_MIPMAP_LINEAR)
            else:
                GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR)
            _gllog('texture %dx%d mip=%s' % (w, h, need_mip))
        self._tex_size = (w, h)

    def _on_tick(self):
        if self.backdrop and self.backdrop.animated and self._tex:
            durations = self.backdrop.durations or [80]
            now = time.time()
            if self._frame_clock == 0.0:
                self._frame_clock = now
            dur = durations[self._frame_idx % len(durations)] / 1000.0
            if now - self._frame_clock >= dur:
                self._frame_idx = (self._frame_idx + 1) % self.backdrop.n_frames
                # 累加而不是重置，避免累积漂移
                self._frame_clock += dur
                if now - self._frame_clock > 0.5:
                    self._frame_clock = now
                img = self.backdrop.get_frame(self._frame_idx)
                if img is not None and self._frame_idx != self._last_frame:
                    self._upload_texture(img)
                    self._last_frame = self._frame_idx
                    if self._frame_idx % 20 == 0:
                        _gllog('anim frame %d/%d' % (self._frame_idx, self.backdrop.n_frames))
        if self.layout_mode == 'subtitle' and self.entries:
            now = time.time()
            if now - self._float_ts > 0.08:
                self._float_ts = now
                self._text_dirty = True
        self.update()

    def paintGL(self):
        try:
            self._paint_gl()
        except Exception:
            import traceback
            crash_log(traceback.format_exc())

    def _paint_gl(self):
        _gllog('paintGL') if not getattr(self, '_logged_paint', False) else None
        self._logged_paint = True
        self._ensure_text_layer()
        GL.glClearColor(0.078, 0.082, 0.094, 1.0)
        GL.glClear(GL.GL_COLOR_BUFFER_BIT)
        gw, gh = self.width(), self.height()
        has_bg = bool(self._prog is not None and self._tex_size[0])
        if has_bg:
            GL.glUseProgram(self._prog)
            tw, th = self._tex_size
            tex_aspect = tw / float(th)
            # 矩形（contain 时留边）
            quad = [1.0, 1.0]
            if self.fit == 'contain':
                ga = gw / float(max(1, gh))
                if tex_aspect > ga:
                    quad = [1.0, ga / tex_aspect]
                else:
                    quad = [tex_aspect / ga, 1.0]
            scale = [1.0, 1.0]
            if self.fit == 'cover':
                ga = gw / float(max(1, gh))
                if tex_aspect > ga:
                    scale = [ga / tex_aspect, 1.0]
                else:
                    scale = [1.0, tex_aspect / ga]

            offset = [0.5 - scale[0] / 2.0, 0.5 - scale[1] / 2.0]
            # 运镜（仅静态图；动图按原样播放）
            if not (self.backdrop and self.backdrop.animated):
                t = ((time.time() - self._t0) % self.PERIOD) / self.PERIOD
                k = (1.0 - math.cos(2 * math.pi * t)) / 2.0
                z = 1.0 + self.ZOOM * (1.0 - k)
                dx = math.sin(2 * math.pi * t) * scale[0] * 0.012
                s = [scale[0] / z, scale[1] / z]
                ox = offset[0] + (scale[0] - s[0]) / 2.0 + dx
                oy = offset[1] + (scale[1] - s[1]) / 2.0
                ox = min(max(ox, 0.0), max(0.0, 1.0 - s[0]))
                oy = min(max(oy, 0.0), max(0.0, 1.0 - s[1]))
                scale, offset = s, [ox, oy]

            GL.glUniform2f(GL.glGetUniformLocation(self._prog, "uQuad"), quad[0], quad[1])
            GL.glUniform2f(GL.glGetUniformLocation(self._prog, "uScale"), scale[0], scale[1])
            GL.glUniform2f(GL.glGetUniformLocation(self._prog, "uOffset"), offset[0], offset[1])
            GL.glUniform1f(GL.glGetUniformLocation(self._prog, "uDim"), self.dim)
            GL.glActiveTexture(GL.GL_TEXTURE0)
            GL.glBindTexture(GL.GL_TEXTURE_2D, self._tex)
            GL.glUniform1i(GL.glGetUniformLocation(self._prog, "uTex"), 0)

            GL.glBindVertexArray(self._vao)
            GL.glDrawArrays(GL.GL_TRIANGLES, 0, 6)

        # 文字层：一张带 alpha 的贴图叠上去
        if self._tex_text and self._text_img is not None:
            if self._text_tex_dirty:
                self._upload_text_texture()
            GL.glUseProgram(self._prog_text)
            GL.glBindVertexArray(self._vao)
            q = GL.glGetUniformLocation(self._prog_text, "uQuad")
            GL.glUniform2f(q, 1.0, 1.0)
            s0 = GL.glGetUniformLocation(self._prog_text, "uScale")
            GL.glUniform2f(s0, 1.0, 1.0)
            o0 = GL.glGetUniformLocation(self._prog_text, "uOffset")
            GL.glUniform2f(o0, 0.0, 0.0)
            GL.glActiveTexture(GL.GL_TEXTURE0)
            GL.glBindTexture(GL.GL_TEXTURE_2D, self._tex_text)
            GL.glUniform1i(GL.glGetUniformLocation(self._prog_text, "uTex"), 0)
            GL.glEnable(GL.GL_BLEND)
            GL.glBlendFunc(GL.GL_ONE, GL.GL_ONE_MINUS_SRC_ALPHA)
            GL.glDrawArrays(GL.GL_TRIANGLES, 0, 6)
            GL.glDisable(GL.GL_BLEND)

        GL.glBindVertexArray(0)
        GL.glUseProgram(0)

        self._fps_count += 1
        now = time.time()
        if now - self._fps_clock >= 1.0:
            self.sig_fps.emit(self._fps_count / (now - self._fps_clock))
            self._fps_clock = now
            self._fps_count = 0

    # ---------------- 文字 ----------------
    def _gl_area(self):
        return 0, 0, self.width(), self.height()

    def _wrap_h(self, text, w):
        return QFontMetrics(self._font).boundingRect(
            QRectF(0, 0, max(20, w), 10000).toRect(), int(Qt.TextWordWrap), text).height()

    def _block(self, e, width):
        key = (round(width), self.theme_name, self.font_size, self.font_family)
        if e.get('_kw') == key:
            return e['_blk']
        style = self.theme['style']
        fm = QFontMetrics(self._font)
        if 'sys' in e:
            text = '· ' + e['sys']
            h = self._wrap_h(text, width - 40)
            blk = {'kind': 'sys', 'text': text, 'h': h, 'height': h + 16}
        else:
            msg = '' if e.get('hide_orig') else (e.get('orig') or '')
            trans = (e.get('trans') or '')
            if not trans and e.get('err'):
                trans = '⚠ ' + e['err']
            need = max(fm.horizontalAdvance(msg or ''),
                       fm.horizontalAdvance('→ ' + trans) if trans else 0)
            head_h = fm.height()
            if style == 'rows':
                indent, avail, pad_top, pad_bot = 88, width - 104, 8, 14
                cw = 0
            elif style == 'cards':
                cw = max(300, min(width - 30, need + 60))
                indent, avail, pad_top, pad_bot = 32, cw - 40, 15, 16
            elif style == 'bubbles':
                cw = max(200, min(width - 170, need + 44))
                indent, avail, pad_top, pad_bot = 60, cw - 32, 10, 12
            else:
                indent, avail, pad_top, pad_bot = 82, width - 104, 6, 12
                cw = 0
            msg_h = self._wrap_h(msg, avail) if msg else 0
            trans_h = self._wrap_h('→ ' + trans, avail) if trans else 0
            blk = {'kind': 'chat', 'indent': indent, 'avail': avail,
                   'msg': msg, 'trans': trans, 'msg_h': msg_h, 'trans_h': trans_h,
                   'head_h': head_h, 'w': cw,
                   'height': pad_top + head_h + (4 + msg_h if msg_h else 0)
                             + (4 + trans_h if trans_h else 0) + pad_bot}
        e['_kw'] = key
        e['_blk'] = blk
        return blk

    def _shadow(self, p, color=220):
        p.setPen(QColor(0, 0, 0, color))

    def _shadow_text(self, p, rect, text, color, flags=None):
        if flags is None:
            flags = int(Qt.AlignLeft | Qt.TextWordWrap)
        if self.theme.get('light'):
            # 亮色主题：深色字 + 极淡投影，避免白描边把字糊在一起
            p.setPen(QColor(0, 0, 0, 60))
            p.drawText(rect.translated(1, 1), flags, text)
            p.setPen(QColor(color))
            p.drawText(rect, flags, text)
        else:
            halo = QColor(self.theme.get('halo', '#000000'))
            halo.setAlpha(205)
            p.setPen(halo)
            for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, 1), (1, -1), (-1, -1)):
                p.drawText(rect.translated(dx, dy), flags, text)
            p.setPen(QColor(color))
            p.drawText(rect, flags, text)

    def _draw_entry(self, p, e, blk, width, y, selected):
        th = self._theme_colors()
        style = th['style']
        fm = QFontMetrics(self._font)
        h = blk['height']
        if blk['kind'] == 'sys':
            if selected:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(90, 150, 220, 70))
                p.drawRoundedRect(QRectF(6, y + 2, width + 4, h - 4), 4, 4)
            self._shadow_text(p, QRectF(28, y + 4, width - 40, blk['h']), blk['text'],
                              th.get('sys_fg', '#d6dbe1'))
            return

        mine = bool(e.get('mine'))
        accent = th['accent']
        name = e.get('name') or ''
        ts = e.get('ts') or ''

        if style == 'rows':
            sh = th.get('shadow', True)
            if selected:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(90, 150, 220, 70))
                p.drawRoundedRect(QRectF(6, y + 2, width + 4, h - 4), 5, 5)
            p.setFont(QFont('Consolas', 8))
            if sh:
                self._shadow_text(p, QRectF(20, y + 8, 62, blk['head_h']), ts, th['ts'],
                                  int(Qt.AlignLeft))
            else:
                p.setPen(QColor(th['ts']))
                p.drawText(QRectF(20, y + 8, 62, blk['head_h']), int(Qt.AlignLeft), ts)
            nm = QFont(self._font)
            nm.setBold(True)
            p.setFont(nm)
            if sh:
                self._shadow_text(p, QRectF(88, y + 8, width - 104, blk['head_h']),
                                  name, th['namec'], int(Qt.AlignLeft))
            else:
                p.setPen(QColor(th['namec']))
                p.drawText(QRectF(88, y + 8, width - 104, blk['head_h']),
                           int(Qt.AlignLeft), name)
            p.setFont(self._font)
            yy = y + 8 + blk['head_h'] + 4
            if blk['msg']:
                if sh:
                    self._shadow_text(p, QRectF(88, yy, blk['avail'], blk['msg_h']),
                                      blk['msg'], th['fg'])
                else:
                    p.setPen(QColor(th['fg']))
                    p.drawText(QRectF(88, yy, blk['avail'], blk['msg_h']),
                               int(Qt.AlignLeft | Qt.TextWordWrap), blk['msg'])
                yy += blk['msg_h'] + 4
            if blk['trans']:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(accent))
                p.drawRoundedRect(QRectF(88, yy + 4, 3, max(12, blk['trans_h'] - 8)), 1.5, 1.5)
                if sh:
                    self._shadow_text(p, QRectF(100, yy, blk['avail'] - 12, blk['trans_h']),
                                      '→ ' + blk['trans'], th['trans'])
                else:
                    p.setPen(QColor(th['trans']))
                    p.drawText(QRectF(100, yy, blk['avail'] - 12, blk['trans_h']),
                               int(Qt.AlignLeft | Qt.TextWordWrap), '→ ' + blk['trans'])
            p.setPen(QPen(QColor(255, 255, 255, 22), 1))
            p.drawLine(QPointF(18, y + h - 3), QPointF(width + 6, y + h - 3))

        elif style == 'cards':
            card = QRectF(14, y + 4, min(blk['w'], width - 28), h - 10)
            fill = QColor(th.get('surface', '#12161e'))
            fill.setAlpha(int(th.get('surface_a', 120)))
            border = QColor(th.get('surface_border', '#ffffff'))
            border.setAlpha(int(th.get('surface_ba', 60)))
            if selected:
                fill = QColor(90, 150, 220, 120)
                border = QColor(120, 180, 255, 170)
            p.setBrush(fill)
            p.setPen(QPen(border, 1))
            p.drawRoundedRect(card, 14, 14)
            nm = QFont(self._font)
            nm.setBold(True)
            p.setFont(nm)
            p.setPen(QColor(th['namec']))
            p.drawText(QPointF(card.x() + 18, y + 15 + fm.ascent()), name)
            nx = card.x() + 18 + QFontMetrics(nm).horizontalAdvance(name) + 10
            p.setFont(QFont('Consolas', 8))
            p.setPen(QColor(th['ts']))
            p.drawText(QPointF(nx, y + 15 + fm.ascent()), ts)
            p.setFont(self._font)
            yy = y + 15 + blk['head_h'] + 4
            if blk['msg']:
                p.setPen(QColor(th['fg']))
                p.drawText(QRectF(card.x() + 18, yy, blk['avail'], blk['msg_h']),
                           int(Qt.AlignLeft | Qt.TextWordWrap), blk['msg'])
                yy += blk['msg_h'] + 4
            if blk['trans']:
                p.setPen(QColor(th['trans']))
                p.drawText(QRectF(card.x() + 18, yy, blk['avail'], blk['trans_h']),
                           int(Qt.AlignLeft | Qt.TextWordWrap), '→ ' + blk['trans'])

        elif style == 'bubbles':
            rad = 17
            bw = min(blk['w'], width - 150)
            if mine:
                bx = width - 40 - rad * 2 - 12 - bw
                av_x = width - 40
            else:
                bx = 22 + rad * 2 + 14
                av_x = 22
            p.setPen(Qt.NoPen)
            p.setBrush(QColor('#3f9b63' if mine else th['namec']))
            p.drawEllipse(QPointF(av_x + rad, y + 12 + rad), rad, rad)
            p.setPen(QColor('#0d1a12'))
            f = QFont(self._font)
            f.setBold(True)
            p.setFont(f)
            p.drawText(QRectF(av_x, y + 12, rad * 2, rad * 2), int(Qt.AlignCenter),
                       name[:1].upper())
            # 气泡
            bubble = QRectF(bx, y + 6, bw, h - 14)
            other_fill = QColor(th.get('surface', '#10141a'))
            other_fill.setAlpha(int(th.get('surface_a', 210)))
            other_border = QColor(th.get('surface_border', '#ffffff'))
            other_border.setAlpha(int(th.get('surface_ba', 46)))
            mine_fill = QColor(th.get('mine_fill', '#2e6e48'))
            mine_fill.setAlpha(int(th.get('mine_a', 210)))
            p.setBrush(mine_fill if mine else other_fill)
            p.setPen(QPen(QColor(accent) if mine else other_border, 1))
            p.drawRoundedRect(bubble, 14, 14)
            p.setFont(QFont('Consolas', 8))
            p.setPen(QColor(th['ts']))
            p.drawText(QPointF(bx + 14, y + 20 + fm.ascent()), ts)
            p.setFont(self._font)
            nm = QFont(self._font)
            nm.setBold(True)
            p.setFont(nm)
            p.setPen(QColor(th.get('mine_fg', '#bff5cf') if mine else th['namec']))
            tsw = QFontMetrics(QFont('Consolas', 8)).horizontalAdvance(ts)
            p.drawText(QPointF(bx + 14 + tsw + 10, y + 20 + fm.ascent()), name)
            p.setFont(self._font)
            yy = y + 6 + 14 + blk['head_h']
            if blk['msg']:
                p.setPen(QColor(th['fg']))
                p.drawText(QRectF(bx + 14, yy, bw - 28, blk['msg_h']),
                           int(Qt.AlignLeft | Qt.TextWordWrap), blk['msg'])
                yy += blk['msg_h'] + 2
            if blk['trans']:
                p.setPen(QColor(th['trans']))
                p.drawText(QRectF(bx + 14, yy, bw - 28, blk['trans_h']),
                           int(Qt.AlignLeft | Qt.TextWordWrap), '→ ' + blk['trans'])

        else:  # hud
            if selected:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(87, 227, 137, 46))
                p.drawRect(QRectF(2, y + 2, width, h - 4))
            p.setFont(QFont('Consolas', 9))
            self._shadow_text(p, QRectF(16, y + 6, 64, blk['head_h'] + 4), ts, th['ts'],
                              int(Qt.AlignLeft))
            nm = QFont('Consolas', 10)
            nm.setBold(True)
            p.setFont(nm)
            self._shadow_text(p, QRectF(84, y + 6, width - 100, blk['head_h'] + 4),
                              '[' + name + ']', th['namec'], int(Qt.AlignLeft))
            p.setFont(self._font)
            yy = y + 6 + blk['head_h'] + 4
            if blk['msg']:
                self._shadow_text(p, QRectF(84, yy, blk['avail'], blk['msg_h']),
                                  blk['msg'], th['fg'])
                yy += blk['msg_h'] + 4
            if blk['trans']:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(accent))
                p.drawRect(QRectF(84, yy + 4, 2, max(12, blk['trans_h'] - 8)))
                self._shadow_text(p, QRectF(94, yy, blk['avail'] - 10, blk['trans_h']),
                                  blk['trans'], th['trans'])

    def _render_compact(self, p):
        """单行紧凑：时间 名字 原文 → 译文"""
        th = self._theme_colors()
        fm = QFontMetrics(self._font)
        line_h = fm.height() + 12
        total = max(self.height(), line_h * len(self.entries) + 20)
        self._total_h = total
        self._view_h = self.height()
        if self.stick:
            self.scroll = max(0.0, total - self._view_h)
        self.scroll = max(0.0, min(self.scroll, max(0.0, total - self._view_h)))
        y = -self.scroll + 8
        w = self.width()
        ts_f = QFont('Consolas', max(8, self.font_size - 2))
        fm_ts = QFontMetrics(ts_f)
        name_f = QFont(self._font)
        name_f.setBold(True)
        fm_name = QFontMetrics(name_f)
        sel_lo = sel_hi = None
        if self._sel_a is not None and self._sel_b is not None:
            sel_lo, sel_hi = min(self._sel_a, self._sel_b), max(self._sel_a, self._sel_b)
        def draw_txt(x, base_y, text, color, font=None):
            if font:
                p.setFont(font)
            p.setPen(QColor(0, 0, 0, 130))
            for dx, dy in ((1, 1), (1, 0), (0, 1)):
                p.drawText(QPointF(x + dx, base_y + dy), text)
            p.setPen(QColor(color))
            p.drawText(QPointF(x, base_y), text)

        idx = -1
        for e in self.entries:
            idx += 1
            if y + line_h < 0:
                y += line_h
                continue
            if y > self.height():
                break
            if sel_lo is not None and sel_lo <= idx <= sel_hi:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(90, 150, 220, 70))
                p.drawRoundedRect(QRectF(4, y, w - 8, line_h), 4, 4)
            if 'sys' in e:
                draw_txt(20, y + 6 + fm.ascent(), '· ' + e['sys'][:80],
                         th.get('sys_fg', '#cfd4da'), self._font)
                y += line_h
                continue
            x = 20
            draw_txt(x, y + 6 + fm.ascent(), e.get('ts', ''), th['ts'], ts_f)
            x += fm_ts.horizontalAdvance('00:00:00') + 14
            draw_txt(x, y + 6 + fm.ascent(), e.get('name', ''), th['namec'], name_f)
            x += fm_name.horizontalAdvance(e.get('name', '')) + 14
            p.setFont(self._font)
            orig = e.get('orig') or ''
            trans = e.get('trans') or ('⚠ ' + e['err'] if e.get('err') else '')
            avail = w - x - 24
            trans_txt = ('   →   ' + trans) if trans else ''
            o_w = fm.horizontalAdvance(orig)
            t_w = fm.horizontalAdvance(trans_txt)
            if o_w + t_w <= avail:
                draw_txt(x, y + 6 + fm.ascent(), orig, th['fg'], self._font)
                draw_txt(x + o_w, y + 6 + fm.ascent(), trans_txt, th['trans'], self._font)
            else:
                keep = max(60, avail - min(t_w, avail * 0.6) - 30)
                el = fm.elidedText(orig, Qt.ElideRight, keep)
                draw_txt(x, y + 6 + fm.ascent(), el, th['fg'], self._font)
                xx = x + fm.horizontalAdvance(el) + 20
                el2 = fm.elidedText(trans, Qt.ElideRight, max(60, w - xx - 24))
                draw_txt(xx, y + 6 + fm.ascent(), '→ ' + el2, th['trans'], self._font)
            y += line_h

    def _render_subtitles(self, p):
        """底部居中悬浮字幕：最近 3 条的「名字 + 原文 + 大字译文」。"""
        th = self._theme_colors()
        items = [e for e in self.entries
                 if 'sys' not in e and (e.get('trans') or e.get('orig'))]
        if not items:
            return
        end = max(0, len(items) - self.float_offset)
        shown = items[max(0, end - 3):end]
        if not shown:
            return

        pad = 18
        head_f = QFont(self.font_family, max(7, self.font_size - 3))
        sub_f = QFont(self.font_family, max(8, self.font_size - 1))
        main_f = QFont(self.font_family, self.font_size + 3)
        main_f.setBold(True)
        fm_head = QFontMetrics(head_f)
        fm_sub = QFontMetrics(sub_f)
        fm_main = QFontMetrics(main_f)
        w_view = self.width()

        cards = []
        for e in shown:
            orig = e.get('orig') or ''
            trans = e.get('trans') or ('⚠ ' + e['err'] if e.get('err') else '')
            main = trans or orig
            sub = orig if (trans and orig and not e.get('hide_orig')) else ''
            head = '%s   %s' % (e.get('name', ''), e.get('ts', ''))
            need = max(fm_main.horizontalAdvance(main), fm_sub.horizontalAdvance(sub),
                       fm_head.horizontalAdvance(head))
            cw = int(min(w_view - 140, max(320, need + pad * 2 + 16)))
            ch = 12 + fm_head.height() + (fm_sub.height() + 2 if sub else 0) + 6 + fm_main.height() + 12
            cards.append((e, cw, ch, head, sub, main))

        gap = 10
        total = sum(c[2] for c in cards) + gap * (len(cards) - 1)
        y = self.height() - 48 - total
        now = time.time()
        for e, cw, ch, head, sub, main in cards:
            age = now - e.get('_t', now)
            fade = 1.0
            if age > 3.6:
                fade = max(0.0, 1.0 - (age - 3.6) / 1.4)
            a = int(215 * fade)
            x = (w_view - cw) / 2.0
            p.setPen(QPen(QColor(255, 255, 255, int(40 * fade)), 1))
            p.setBrush(QColor(10, 12, 16, a))
            p.drawRoundedRect(QRectF(x, y, cw, ch), 14, 14)

            p.setFont(head_f)
            p.setPen(QColor(168, 176, 188, int(255 * fade)))
            p.drawText(QPointF(x + pad, y + 12 + fm_head.ascent()), head)
            yy = y + 12 + fm_head.height()
            if sub:
                p.setFont(sub_f)
                sc = QColor(th['fg'])
                sc.setAlpha(int(200 * fade))
                p.setPen(sc)
                p.drawText(QPointF(x + pad, yy + 2 + fm_sub.ascent()), sub)
                yy += fm_sub.height() + 2
            p.setFont(main_f)
            mc = QColor(th['trans'] if trans else th['fg'])
            mc.setAlpha(int(255 * fade))
            p.setPen(mc)
            p.drawText(QPointF(x + pad, yy + 6 + fm_main.ascent()), main)
            y += ch + gap

        # 底部提示
        p.setFont(QFont(self.font_family, max(7, self.font_size - 3)))
        p.setPen(QColor(190, 196, 206, 150))
        if self.float_offset:
            p.drawText(QRectF(0, self.height() - 30, w_view, 22), int(Qt.AlignCenter),
                       '滚轮翻看历史 · 回退 %d 条' % self.float_offset)
        else:
            p.drawText(QRectF(0, self.height() - 30, w_view, 22), int(Qt.AlignCenter),
                       '滚轮翻看历史')

    def _ensure_text_layer(self):
        try:
            self._ensure_text_layer_impl()
        except Exception:
            import traceback
            crash_log(traceback.format_exc())

    def _ensure_text_layer_impl(self):
        """内容/滚动/尺寸变了才重画文字层；按设备像素比渲染，避免放大发虚。"""
        dpr = float(self.devicePixelRatioF()) or 1.0
        w = max(1, int(round(self.width() * dpr)))
        h = max(1, int(round(self.height() * dpr)))
        if (self._text_img is None or self._text_img.width() != w
                or self._text_img.height() != h):
            self._text_img = QImage(w, h, QImage.Format_RGBA8888_Premultiplied)
            self._text_dirty = True
            self._text_scroll = None
        if (self._text_dirty or self._text_scroll != self.scroll
                or self._text_entries != len(self.entries)):
            self._text_img.fill(0)
            p2 = QPainter(self._text_img)
            p2.setRenderHint(QPainter.TextAntialiasing, True)
            p2.setRenderHint(QPainter.Antialiasing, True)
            p2.scale(dpr, dpr)
            try:
                self._render_text(p2)
            finally:
                p2.end()
            self._text_dirty = False
            self._text_tex_dirty = True
            self._text_scroll = self.scroll
            self._text_entries = len(self.entries)

    def _upload_text_texture(self):
        img = self._text_img
        if img is None or not self._tex_text:
            return
        w, h = img.width(), img.height()
        GL.glBindTexture(GL.GL_TEXTURE_2D, self._tex_text)
        GL.glPixelStorei(GL.GL_UNPACK_ALIGNMENT, 1)
        if self._text_tex_size != (w, h):
            GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA, w, h, 0,
                            GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, bytes(img.constBits()))
            self._text_tex_size = (w, h)
        else:
            GL.glTexSubImage2D(GL.GL_TEXTURE_2D, 0, 0, 0, w, h,
                               GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, bytes(img.constBits()))
        self._text_tex_dirty = False

    def _render_text(self, p):
        p.setRenderHint(QPainter.TextAntialiasing, True)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setFont(self._font)
        if self.layout_mode == 'subtitle':
            self._render_subtitles(p)
            return
        if self.layout_mode == 'compact':
            self._render_compact(p)
            return
        fm = QFontMetrics(self._font)
        width = max(160, self.width() - 16)
        total = 10
        layout = []
        for e in self.entries:
            blk = self._block(e, width)
            layout.append((e, blk, total))
            total += blk['height']
        total += 10
        self._total_h = total
        self._view_h = self.height()
        if self.stick:
            self.scroll = max(0.0, total - self._view_h)
        self.scroll = max(0.0, min(self.scroll, max(0.0, total - self._view_h)))
        y = -self.scroll + 6

        sel_lo = sel_hi = None
        if self._sel_a is not None and self._sel_b is not None:
            sel_lo, sel_hi = min(self._sel_a, self._sel_b), max(self._sel_a, self._sel_b)

        p.save()
        p.setClipRect(0, 0, self.width(), self.height())
        idx = -1
        for e, blk, top in layout:
            idx += 1
            h = blk['height']
            if y + h >= 0 and y <= self.height():
                self._draw_entry(p, e, blk, width, y,
                                 sel_lo is not None and sel_lo <= idx <= sel_hi)
            y += h
        p.restore()

        # 滚动条
        if total > self._view_h:
            bar_h = max(30.0, self._view_h * self._view_h / total)
            bar_y = (self._view_h - bar_h) * (self.scroll / max(1.0, total - self._view_h))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 46))
            p.drawRoundedRect(QRectF(self.width() - 9, bar_y, 5, bar_h), 2.5, 2.5)

    # ---------------- 交互 ----------------
    def _bar_rect(self):
        total, view = self._total_h, max(1.0, self._view_h)
        if total <= view:
            return None
        bar_h = max(30.0, view * view / total)
        max_scroll = max(1.0, total - view)
        bar_y = (view - bar_h) * (self.scroll / max_scroll)
        return QRectF(self.width() - 10, bar_y, 6, bar_h)

    def wheelEvent(self, ev):
        dy = ev.angleDelta().y()
        if self.layout_mode == 'subtitle':
            total = len([e for e in self.entries if 'sys' not in e])
            step = -1 if dy > 0 else 1
            self.float_offset = max(0, min(max(0, total - 3), self.float_offset + step))
            self._text_dirty = True
            self.update()
            ev.accept()
            return
        self._scroll_target = self.scroll - dy * 1.4
        self.stick = False
        self._scroll_timer.start()
        ev.accept()

    def _animate_scroll(self):
        total, view = self._total_h, max(1.0, self._view_h)
        target = max(0.0, min(self._scroll_target, max(0.0, total - view)))
        diff = target - self.scroll
        if abs(diff) < 0.8:
            self.scroll = target
            self._scroll_timer.stop()
        else:
            self.scroll += diff * 0.35
        self._text_dirty = True
        self.update()

    def mousePressEvent(self, ev):
        pos = ev.position()
        if ev.button() == Qt.RightButton:
            self._copy_at(pos.y())
            return
        if ev.button() != Qt.LeftButton:
            return
        bar = self._bar_rect()
        if bar is not None and pos.x() >= self.width() - 14:
            if bar.contains(pos):
                self._bar_drag = True
                self._bar_grab = pos.y() - bar.y()
            else:
                self._jump_track(pos.y())
            return
        idx = self._index_at(pos.y())
        if idx is None:
            return
        self._sel_a = idx
        self._sel_b = idx
        self._sel_drag = True
        self._scroll_timer.stop()
        self._text_dirty = True
        self.update()

    def mouseMoveEvent(self, ev):
        if self._bar_drag:
            self._drag_bar(ev.position().y())
            return
        if self._sel_drag:
            idx = self._index_at(ev.position().y())
            if idx is not None and idx != self._sel_b:
                self._sel_b = idx
                self._text_dirty = True
                self.update()

    def mouseReleaseEvent(self, ev):
        self._bar_drag = False
        self._sel_drag = False

    def _jump_track(self, y):
        total, view = self._total_h, max(1.0, self._view_h)
        if total <= view:
            return
        ratio = max(0.0, min(1.0, y / view))
        self.scroll = ratio * (total - view)
        self._scroll_target = self.scroll
        self.stick = False
        self._text_dirty = True
        self.update()

    def _drag_bar(self, y):
        total, view = self._total_h, max(1.0, self._view_h)
        if total <= view:
            return
        bar_h = max(30.0, view * view / total)
        usable = max(1.0, view - bar_h)
        pos = max(0.0, min(usable, y - self._bar_grab))
        self.scroll = (pos / usable) * (total - view)
        self._scroll_target = self.scroll
        self.stick = False
        self._text_dirty = True
        self.update()

    def keyPressEvent(self, ev):
        if ev.matches(QKeySequence.Copy):
            self.copy_selection()
            ev.accept()
            return
        if ev.key() == Qt.Key_Escape:
            self._sel_a = self._sel_b = None
            self._text_dirty = True
            self.update()
            ev.accept()
            return
        if ev.key() == Qt.Key_A and ev.modifiers() & Qt.ControlModifier:
            if self.entries:
                self._sel_a, self._sel_b = 0, len(self.entries) - 1
                self._text_dirty = True
                self.update()
            ev.accept()
            return
        super().keyPressEvent(ev)

    def _entry_text(self, e):
        if 'sys' in e:
            return e['sys']
        t = '%s: %s' % (e['name'], e['orig'])
        if e.get('trans'):
            t += ' → ' + e['trans']
        elif e.get('err'):
            t += ' ⚠ ' + e['err']
        return t

    def copy_selection(self):
        if self._sel_a is None:
            return False
        lo, hi = min(self._sel_a, self._sel_b), max(self._sel_a, self._sel_b)
        lo = max(0, lo)
        hi = min(len(self.entries) - 1, hi)
        text = '\n'.join(self._entry_text(self.entries[i]) for i in range(lo, hi + 1))
        QApplication.clipboard().setText(text)
        return True

    def _index_at(self, y):
        if self.layout_mode == 'compact':
            fm = QFontMetrics(self._font)
            line_h = fm.height() + 12
            cur = -self.scroll + 8
            for i in range(len(self.entries)):
                if cur <= y <= cur + line_h:
                    return i
                cur += line_h
            return None
        if self.layout_mode == 'subtitle':
            return None
        width = max(160, self.width() - 16)
        cur = -self.scroll + 6
        for i, e in enumerate(self.entries):
            h = self._block(e, width)['height']
            if cur <= y <= cur + h:
                return i
            cur += h
        return None

    def _copy_at(self, y):
        # 粗定位：按当前滚动位置找行
        width = max(160, self.width() - 16)
        cur = -self.scroll + 6
        for e in self.entries:
            h = self._block(e, width)['height']
            if cur <= y <= cur + h:
                if 'sys' in e:
                    text = e['sys']
                else:
                    text = '%s: %s' % (e['name'], e['orig'])
                    if e.get('trans'):
                        text += ' → ' + e['trans']
                    elif e.get('err'):
                        text += ' ⚠ ' + e['err']
                QApplication.clipboard().setText(text)
                return
            cur += h

# ---------------------------------------------------------------- 线程
class LogWatcher(QObject):
    sig_line = Signal(str)
    sig_error = Signal(str)

    def __init__(self, path, parent=None):
        super().__init__(parent)
        self.path = path
        self._stop = threading.Event()
        self._thread = None

    def start(self):
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def running(self):
        return self._thread is not None and self._thread.is_alive()

    def _run(self):
        offset = None
        buf = b''
        while not self._stop.is_set():
            try:
                if not os.path.isfile(self.path):
                    time.sleep(0.5)
                    continue
                size = os.path.getsize(self.path)
                if offset is None:
                    offset = size
                if size < offset:
                    offset = 0
                    buf = b''
                if size > offset:
                    with open(self.path, 'rb') as f:
                        f.seek(offset)
                        chunk = f.read(size - offset)
                    offset += len(chunk)
                    buf += chunk
                    parts = buf.split(b'\n')
                    buf = parts.pop()
                    for raw in parts:
                        self.sig_line.emit(raw.decode('utf-8', 'replace'))
                time.sleep(0.2)
            except Exception as e:
                self.sig_error.emit('读取日志出错：%s' % e)
                time.sleep(1.0)


class TranslateWorker(QObject):
    sig_done = Signal(str, str, str, str, str, str)  # ts,name,orig,out,err,cat
    sig_sys = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.q = queue.Queue()
        self._stop = threading.Event()
        self._thread = None
        self.translator = None

    def start(self, translator):
        self.translator = translator
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def submit(self, ts, name, orig, cat):
        self.q.put((ts, name, orig, cat))

    def _run(self):
        while not self._stop.is_set():
            try:
                ts, name, orig, cat = self.q.get(timeout=0.2)
            except queue.Empty:
                continue
            try:
                out = self.translator.translate(orig, 'zh-CN')
                self.sig_done.emit(ts, name, orig, out, '', cat)
            except RateLimited as e:
                self.sig_done.emit(ts, name, orig, '', str(e), cat)
            except Exception as e:
                self.sig_done.emit(ts, name, orig, '', str(e), cat)


# ---------------------------------------------------------------- 设置窗口
class SettingsDialog(QDialog):
    sig_test = Signal(str, str)     # out, err

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle('设置 - ' + APP_TITLE)
        self.setMinimumWidth(600)
        self.setStyleSheet(build_qss(theme_of(win.cfg.get('ui_theme', 'A'))))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 12)
        lay.setSpacing(8)

        def title(text):
            lab = QLabel(text)
            lab.setStyleSheet('color:#cfd3d8;font-weight:bold;font-size:11pt;')
            lay.addWidget(lab)

        title('翻译范围')
        row = QHBoxLayout()
        for k, label, _d in SCOPE_ITEMS:
            cb = QCheckBox(label)
            cb.setChecked(win.scope.get(k, True))
            cb.toggled.connect(lambda v, key=k: win.scope.__setitem__(key, v))
            row.addWidget(cb)
        row.addStretch(1)
        lay.addLayout(row)

        title('窗口')
        wrow = QHBoxLayout()
        wrow.addWidget(QLabel('宽'))
        self.sp_w = QSpinBox(); self.sp_w.setRange(600, 4000); self.sp_w.setValue(win.width())
        wrow.addWidget(self.sp_w)
        wrow.addWidget(QLabel('高'))
        self.sp_h = QSpinBox(); self.sp_h.setRange(400, 3000); self.sp_h.setValue(win.height())
        wrow.addWidget(self.sp_h)
        btn_apply = QPushButton('应用大小')
        btn_apply.clicked.connect(lambda: win.resize(self.sp_w.value(), self.sp_h.value()))
        wrow.addWidget(btn_apply)
        btn_fit = QPushButton('按屏幕自适应')
        btn_fit.clicked.connect(win.fit_screen)
        wrow.addWidget(btn_fit)
        wrow.addStretch(1)
        lay.addLayout(wrow)

        arow = QHBoxLayout()
        arow.addWidget(QLabel('透明度'))
        self.sl_alpha = QSlider(Qt.Horizontal)
        self.sl_alpha.setRange(30, 100)
        self.sl_alpha.setValue(int(win.cfg.get('alpha', 1.0) * 100))
        self.sl_alpha.valueChanged.connect(lambda v: win.setWindowOpacity(v / 100.0))
        arow.addWidget(self.sl_alpha, 1)
        lay.addLayout(arow)

        title('布局')
        lrow = QHBoxLayout()
        self.cb_layout = QComboBox()
        self.cb_layout.addItem('列表（传统聊天记录）', 'list')
        self.cb_layout.addItem('悬浮字幕（只显示最近几条大字）', 'subtitle')
        self.cb_layout.addItem('紧凑单行（一条一行，信息最密）', 'compact')
        cur_layout = win.cfg.get('layout_mode', 'list')
        li = max(0, self.cb_layout.findData(cur_layout))
        self.cb_layout.setCurrentIndex(li)
        self.cb_layout.currentIndexChanged.connect(
            lambda _i: win.view.set_layout_mode(self.cb_layout.currentData()))
        lrow.addWidget(self.cb_layout, 2)
        lrow.addWidget(QLabel('滚轮可翻看历史'), 3)
        lay.addLayout(lrow)

        title('界面风格')
        trow0 = QHBoxLayout()
        self.cb_theme = QComboBox()
        for key in THEMES:
            self.cb_theme.addItem(THEMES[key]['name'], key)
        cur = (win.cfg.get('ui_theme', 'A') or 'A').upper()[:1]
        idx = max(0, self.cb_theme.findData(cur))
        self.cb_theme.setCurrentIndex(idx)
        self.cb_theme.currentIndexChanged.connect(self._theme_changed)
        trow0.addWidget(self.cb_theme, 2)
        trow0.addWidget(QLabel('切换后立即预览'), 3)
        lay.addLayout(trow0)

        title('聊天字体')
        frow0 = QHBoxLayout()
        self.cb_font = QFontComboBox()
        self.cb_font.setCurrentFont(QFont(win.cfg.get('font_family', 'Microsoft YaHei UI')))
        frow0.addWidget(self.cb_font, 2)
        self.sp_fsize = QSpinBox()
        self.sp_fsize.setRange(7, 32)
        self.sp_fsize.setValue(int(win.cfg.get('font_size', 11) or 11))
        frow0.addWidget(self.sp_fsize)
        self.lb_font_prev = QLabel('预览：敌方B区两个，rush B')
        frow0.addWidget(self.lb_font_prev, 3)
        frow0.addStretch(1)
        lay.addLayout(frow0)

        def _font_preview(*_a):
            f = QFont(self.cb_font.currentFont().family(), self.sp_fsize.value())
            self.lb_font_prev.setFont(f)
        self.cb_font.currentFontChanged.connect(_font_preview)
        self.sp_fsize.valueChanged.connect(_font_preview)
        _font_preview()

        title('文字颜色（留空跟随主题）')
        crow = QHBoxLayout()
        self.color_btns = {}
        for key, label in (('fg', '原文'), ('trans', '译文'), ('name', '名字'), ('ts', '时间')):
            box = QVBoxLayout()
            box.addWidget(QLabel(label))
            btn = QPushButton()
            btn.setFixedSize(86, 28)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _c=False, k=key: self._pick_color(k))
            box.addWidget(btn)
            crow.addLayout(box)
            self.color_btns[key] = btn
        reset = QPushButton('恢复主题色')
        reset.clicked.connect(self._reset_colors)
        crow.addWidget(reset)
        crow.addStretch(1)
        lay.addLayout(crow)
        self._refresh_color_btns()

        title('动态背景')
        brow = QHBoxLayout()
        self.ed_bg = QLineEdit(win.cfg.get('bg_image', ''))
        self.ed_bg.editingFinished.connect(self._preview_bg)
        brow.addWidget(self.ed_bg, 1)
        b1 = QPushButton('浏览'); b1.clicked.connect(self._pick_bg); brow.addWidget(b1)
        b2 = QPushButton('清除'); b2.clicked.connect(lambda: self.ed_bg.setText('')); brow.addWidget(b2)
        lay.addLayout(brow)

        drow = QHBoxLayout()
        drow.addWidget(QLabel('变暗'))
        self.sl_dim = QSlider(Qt.Horizontal)
        self.sl_dim.setRange(0, 90)
        self.sl_dim.setValue(int(float(win.cfg.get('bg_dim', 0.55)) * 100))
        self.sl_dim.valueChanged.connect(lambda _v: self._preview_bg())
        drow.addWidget(self.sl_dim, 1)
        drow.addWidget(QLabel('越暗文字越清楚'))
        lay.addLayout(drow)

        frow = QHBoxLayout()
        frow.addWidget(QLabel('帧率'))
        self.cb_fps = QComboBox()
        self.cb_fps.addItems(['不限', '60', '120', '30', '24', '12'])
        cur = int(win.cfg.get('bg_fps', 0) or 0)
        self.cb_fps.setCurrentText('不限' if cur <= 0 else str(cur))
        frow.addWidget(self.cb_fps)
        frow.addWidget(QLabel('显示方式'))
        self.cb_fit = QComboBox()
        self.cb_fit.addItems(['铺满（裁切）', '完整（留边）', '拉伸'])
        self.cb_fit.setCurrentIndex({'cover': 0, 'contain': 1, 'stretch': 2}.get(
            win.cfg.get('bg_fit', 'cover'), 0))
        self.cb_fit.currentIndexChanged.connect(lambda _i: self._preview_bg())
        frow.addWidget(self.cb_fit)
        frow.addStretch(1)
        lay.addLayout(frow)

        title('我的游戏名（识别「自己发的」消息）')
        self.ed_name = QLineEdit(win.cfg.get('own_name', ''))
        lay.addWidget(self.ed_name)

        title('AI 翻译（留空则用免费机翻）')
        grid = QGridLayout()
        self.ed_base = QLineEdit(win.cfg.get('api_base', 'https://api.deepseek.com/v1'))
        self.ed_key = QLineEdit(win.cfg.get('api_key', ''))
        self.ed_key.setEchoMode(QLineEdit.Password)
        self.ed_model = QLineEdit(win.cfg.get('api_model', 'deepseek-chat'))
        grid.addWidget(QLabel('接口地址'), 0, 0); grid.addWidget(self.ed_base, 0, 1)
        grid.addWidget(QLabel('API Key'), 1, 0); grid.addWidget(self.ed_key, 1, 1)
        grid.addWidget(QLabel('模型名'), 2, 0); grid.addWidget(self.ed_model, 2, 1)
        lay.addLayout(grid)

        trow = QHBoxLayout()
        btn_test = QPushButton('测试翻译')
        btn_test.clicked.connect(self._test)
        trow.addWidget(btn_test)
        self.lb_test = QLabel('')
        self.lb_test.setWordWrap(True)
        trow.addWidget(self.lb_test, 1)
        lay.addLayout(trow)

        title('代理 / 邮箱（可选）')
        prow = QGridLayout()
        self.ed_proxy = QLineEdit(win.cfg.get('proxy', ''))
        self.ed_mail = QLineEdit(win.cfg.get('mm_email', ''))
        prow.addWidget(QLabel('代理'), 0, 0); prow.addWidget(self.ed_proxy, 0, 1)
        prow.addWidget(QLabel('邮箱'), 1, 0); prow.addWidget(self.ed_mail, 1, 1)
        lay.addLayout(prow)

        title('启动与托盘')
        brow1 = QHBoxLayout()
        self.cb_tray = QCheckBox('关闭时最小化到托盘')
        self.cb_tray.setChecked(bool(win.cfg.get('close_to_tray', False)))
        brow1.addWidget(self.cb_tray)
        self.cb_auto = QCheckBox('开机自启')
        self.cb_auto.setChecked(get_autostart())
        brow1.addWidget(self.cb_auto)
        brow1.addStretch(1)
        lay.addLayout(brow1)

        lay.addStretch(1)
        brow2 = QHBoxLayout()
        btn_reset = QPushButton('恢复默认')
        btn_reset.clicked.connect(self._reset)
        brow2.addWidget(btn_reset)
        brow2.addStretch(1)
        btn_cancel = QPushButton('取消'); btn_cancel.clicked.connect(self.reject)
        brow2.addWidget(btn_cancel)
        btn_ok = QPushButton('保存'); btn_ok.clicked.connect(self._save)
        btn_ok.setStyleSheet('background:#2f6f4f;color:#fff;padding:6px 18px;border:none;')
        brow2.addWidget(btn_ok)
        lay.addLayout(brow2)
        self.sig_test.connect(self._on_test_done)

    def _cur_colors(self):
        return {
            'fg': self.win.cfg.get('color_fg', ''),
            'trans': self.win.cfg.get('color_trans', ''),
            'name': self.win.cfg.get('color_name', ''),
            'ts': self.win.cfg.get('color_ts', ''),
        }

    def _refresh_color_btns(self):
        th = theme_of(self.win.theme_name)
        cur = self._cur_colors()
        for key, btn in self.color_btns.items():
            col = cur.get(key) or th.get({'name': 'namec'}.get(key, key), '#888888')
            c = QColor(col)
            light = c.lightness() > 150
            btn.setText(col.upper())
            btn.setStyleSheet('background:%s;color:%s;border:1px solid #666;border-radius:6px;font-size:8pt;'
                              % (col, '#111' if light else '#fff'))

    def _pick_color(self, key):
        from PySide6.QtWidgets import QColorDialog
        th = theme_of(self.win.theme_name)
        cur = self._cur_colors().get(key) or th.get({'name': 'namec'}.get(key, key), '#ffffff')
        c = QColorDialog.getColor(QColor(cur), self, '选择%s颜色' % key)
        if not c.isValid():
            return
        self.win.cfg['color_' + key] = c.name()
        self.win.view.set_colors(self._cur_colors())
        self._refresh_color_btns()

    def _reset_colors(self):
        for key in ('fg', 'trans', 'name', 'ts'):
            self.win.cfg['color_' + key] = ''
        self.win.view.set_colors({})
        self._refresh_color_btns()

    def _theme_changed(self, _i):
        self._refresh_color_btns()
        key = self.cb_theme.currentData()
        self.win.apply_theme(key)
        self.setStyleSheet(build_qss(theme_of(key)))

    def _on_test_done(self, out, err):
        if err:
            self.lb_test.setText('失败：' + err)
            self.lb_test.setStyleSheet('color:%s' % C_ERR)
        else:
            self.lb_test.setText('成功：' + out)
            self.lb_test.setStyleSheet('color:%s' % C_TRANS)

    def _pick_bg(self):
        p, _ = QFileDialog.getOpenFileName(self, '选择背景图片/动图', '',
                                           '图片 (*.gif *.webp *.png *.jpg *.jpeg *.apng *.bmp);;所有文件 (*.*)')
        if p:
            self.ed_bg.setText(p)
            self._preview_bg()

    def _preview_bg(self):
        """选图/改变暗/改显示方式时立刻预览，不用等保存"""
        try:
            self.win.view.set_backdrop(self.ed_bg.text().strip(),
                                       self.sl_dim.value() / 100.0,
                                       ['cover', 'contain', 'stretch'][self.cb_fit.currentIndex()])
        except Exception:
            pass

    def _test(self):
        self.lb_test.setText('测试中…')
        self.repaint()
        tr = Translator(proxy=self.ed_proxy.text(), api_base=self.ed_base.text(),
                        api_key=self.ed_key.text(), api_model=self.ed_model.text(),
                        email=self.ed_mail.text())
        res = {}

        def work():
            try:
                out = tr.translate('gg wp nice shot', 'zh-CN')
                self.sig_test.emit(out, '')
            except Exception as e:
                self.sig_test.emit('', str(e))

        threading.Thread(target=work, daemon=True).start()

    def _reset(self):
        if QMessageBox.question(self, APP_TITLE, '恢复默认设置？（AI Key 保留）') != QMessageBox.Yes:
            return
        self.ed_bg.setText('')
        self.sl_dim.setValue(55)
        self.cb_fps.setCurrentText('不限')
        self.cb_fit.setCurrentIndex(0)
        self.ed_name.setText('')
        self.ed_proxy.setText('')
        self.ed_mail.setText('')
        self.ed_base.setText('https://api.deepseek.com/v1')
        self.ed_model.setText('deepseek-chat')

    def _cfg_from_ui(self):
        return {
            'bg_image': self.ed_bg.text().strip(),
            'bg_dim': round(self.sl_dim.value() / 100.0, 2),
            'bg_fps': 0 if self.cb_fps.currentText() == '不限' else int(self.cb_fps.currentText()),
            'bg_fit': ['cover', 'contain', 'stretch'][self.cb_fit.currentIndex()],
            'own_name': self.ed_name.text().strip(),
            'api_base': self.ed_base.text().strip(),
            'api_key': self.ed_key.text().strip(),
            'api_model': self.ed_model.text().strip(),
            'proxy': self.ed_proxy.text().strip(),
            'mm_email': self.ed_mail.text().strip(),
            'alpha': round(self.sl_alpha.value() / 100.0, 2),
            'ui_theme': self.cb_theme.currentData(),
            'color_fg': self.win.cfg.get('color_fg', ''),
            'color_trans': self.win.cfg.get('color_trans', ''),
            'color_name': self.win.cfg.get('color_name', ''),
            'color_ts': self.win.cfg.get('color_ts', ''),
            'layout_mode': self.cb_layout.currentData(),
            'font_family': self.cb_font.currentFont().family(),
            'font_size': self.sp_fsize.value(),
            'close_to_tray': bool(self.cb_tray.isChecked()),
            'autostart': bool(self.cb_auto.isChecked()),
            'target_lang': self.win.target.currentText(),
        }

    def _save(self):
        self.win.apply_settings(self._cfg_from_ui())
        self.accept()


# ---------------------------------------------------------------- 主窗口
def build_qss(th=None):
    th = th or THEMES['A']
    r = th['radius']
    mono = "Consolas" if th['style'] == 'hud' else "SimSun"
    return """
QWidget { background: %(bar)s; color: %(fg)s; font-family: 'SimSun'; font-size: 10pt; }
QLineEdit, QComboBox, QSpinBox { background: %(field)s; border: 1px solid %(line)s;
    border-radius: %(r)spx; padding: 5px 8px; color: %(fg)s; }
QLineEdit[mono="1"] { font-family: 'Consolas'; }
QComboBox QAbstractItemView { background: %(field)s; color: %(fg)s;
    selection-background-color: %(accent)s; selection-color: %(accentfg)s; }
QPushButton { background: %(field)s; border: none; border-radius: %(r)spx; padding: 7px 14px; color: %(fg)s; }
QPushButton:hover { background: %(field2)s; }
QCheckBox, QLabel { background: transparent; }
QSlider::groove:horizontal { height: 4px; background: %(field)s; border-radius: 2px; }
QSlider::handle:horizontal { width: 12px; margin: -5px 0; border-radius: 6px; background: %(accent)s; }
QScrollBar:vertical { background: transparent; width: 8px; }
QScrollBar::handle:vertical { background: rgba(255,255,255,0.25); border-radius: 4px; min-height: 30px; }
QMenu { background: %(field)s; color: %(fg)s; border: 1px solid %(line)s; }
QSpinBox::up-button, QSpinBox::down-button { background: %(field2)s; border: none; width: 14px; }
QSpinBox::up-arrow { image: none; border-left: 4px solid transparent; border-right: 4px solid transparent; border-bottom: 5px solid %(dim)s; width: 0; height: 0; }
QSpinBox::down-arrow { image: none; border-left: 4px solid transparent; border-right: 4px solid transparent; border-top: 5px solid %(dim)s; width: 0; height: 0; }
QToolTip { background: %(field)s; color: %(fg)s; border: 1px solid %(line)s; }
#topbar, #statusbar, #bottombar { background: %(bar)s; }
#inputField { background: %(field)s; color: %(fg)s; border: 1px solid %(line)s;
    border-radius: %(r)spx; padding: 9px 14px; font-size: 10.5pt; }
#inputField:focus { border: 1px solid %(accent)s; }
QComboBox { padding: 7px 12px; }
#topbar { border-bottom: 1px solid %(line)s; }
#statusbar { border-top: 1px solid %(line)s; }
""" % {'bar': th['bar'], 'field': th['field'], 'field2': th['field2'],
       'line': _mix(th['field2'], '#000000' if th.get('light') else '#ffffff', 0.26 if th.get('light') else 0.10),
       'fg': th['fg'], 'dim': th['ts'],
       'accent': th['accent'], 'accentfg': th['accent_fg'], 'r': r}


def _mix(c1, c2, k):
    a = QColor(c1)
    b = QColor(c2)
    return QColor(int(a.red() * (1 - k) + b.red() * k),
                  int(a.green() * (1 - k) + b.green() * k),
                  int(a.blue() * (1 - k) + b.blue() * k)).name()


DARK_QSS = """
QWidget { background: %(bar)s; color: #e6e6e6; font-family: 'SimSun'; font-size: 10pt; }
QLineEdit, QComboBox, QSpinBox { background: %(field)s; border: 1px solid %(field2)s;
    border-radius: 3px; padding: 4px 6px; color: #f0f0f0; }
QComboBox QAbstractItemView { background: %(field)s; color: #e6e6e6; selection-background-color: #2f5d8a; }
QPushButton { background: %(field)s; border: none; border-radius: 3px; padding: 6px 12px; color: #eaeaea; }
QPushButton:hover { background: %(field2)s; }
QPushButton#stop { background: %(stop)s; color: #fff; }
QPushButton#start { background: %(start)s; color: #fff; }
QPushButton#accent { background: %(accent)s; color: #10232b; font-weight: bold; }
QCheckBox, QLabel { background: transparent; }
QSlider::groove:horizontal { height: 4px; background: %(field)s; border-radius: 2px; }
QSlider::handle:horizontal { width: 12px; margin: -5px 0; border-radius: 6px; background: #9aa0a6; }
QScrollBar:vertical { background: transparent; width: 8px; }
QScrollBar::handle:vertical { background: rgba(255,255,255,0.25); border-radius: 4px; min-height: 30px; }
QMenu { background: %(field)s; color: #eee; border: 1px solid %(field2)s; }
QSpinBox::up-button, QSpinBox::down-button { background: %(field2)s; border: none; width: 14px; }
QSpinBox::up-arrow { image: none; border-left: 4px solid transparent; border-right: 4px solid transparent; border-bottom: 5px solid #bbb; width: 0; height: 0; }
QSpinBox::down-arrow { image: none; border-left: 4px solid transparent; border-right: 4px solid transparent; border-top: 5px solid #bbb; width: 0; height: 0; }
QToolTip { background: %(field)s; color: #eee; border: 1px solid %(field2)s; }
"""


class MainWindow(QMainWindow):
    sig_sys = Signal(str)
    sig_chat = Signal(str, str, str, str, str)
    sig_status = Signal(str)
    sig_fps = Signal(float)
    sig_reverse = Signal(str, str)

    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.scope = {'player': True, 'server': False, 'system': True, 'bot': True, 'self': True}
        for k, _l, d in SCOPE_ITEMS:
            self.scope[k] = bool(self.cfg.get('tr_' + k, d))
        self.theme_name = (self.cfg.get('ui_theme', 'A') or 'A').upper()[:1]
        self.theme = theme_of(self.theme_name)
        # v4.0 换默认字体：宋体太丑，统一迁到微软雅黑 UI
        _fam = self.cfg.get('font_family') or ''
        if _fam in ('SimSun', '宋体', 'SimSun-ExtB', '') or _fam.startswith('仿宋') or _fam.startswith('楷体'):
            self.cfg['font_family'] = 'Microsoft YaHei UI'
            if int(self.cfg.get('font_size', 11) or 11) < 11:
                self.cfg['font_size'] = 11
        self.watcher = None
        self.worker = TranslateWorker()
        self.worker.sig_done.connect(safe(self._on_translated))
        self.debug_on = bool(self.cfg.get('debug', False))
        self.own_name = self.cfg.get('own_name', '')
        self.show_orig = bool(self.cfg.get('show_orig', True))
        self.topmost = bool(self.cfg.get('topmost', True))
        self._dbg_file = None
        self._dbg_size = 0

        self.setWindowTitle('%s v%s' % (APP_TITLE, APP_VERSION))
        self.setStyleSheet(DARK_QSS % {'bar': C_BAR, 'field': C_FIELD, 'field2': C_FIELD2,
                                       'start': C_START, 'stop': C_STOP, 'accent': C_ACCENT})
        dpr = QApplication.primaryScreen().devicePixelRatio() or 1.0
        self._dpr = dpr
        w = int(self.cfg.get('width', 1281) / dpr)
        h = int(self.cfg.get('height', 705) / dpr)
        self.resize(max(600, w), max(420, h))
        self.move(int(self.cfg.get('x', 200) / dpr), int(self.cfg.get('y', 120) / dpr))
        try:
            self.setWindowOpacity(float(self.cfg.get('alpha', 1.0)))
        except Exception:
            pass
        ico = os.path.join(app_dir(), 'app_icon.ico')
        if os.path.isfile(ico):
            self.setWindowIcon(QIcon(ico))

        central = QWidget()
        self.setCentralWidget(central)
        vbox = QVBoxLayout(central)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(0)

        # 顶部
        top = QWidget()
        top.setObjectName('topbar')
        th = QHBoxLayout(top)
        th.setContentsMargins(10, 8, 10, 8)
        th.addWidget(QLabel('CS2 日志:'))
        self.ed_path = QLineEdit(self.cfg.get('log_path', '') or find_console_log())
        th.addWidget(self.ed_path, 1)
        btn_browse = QPushButton('浏览'); btn_browse.clicked.connect(safe(self.pick_log))
        th.addWidget(btn_browse)
        self.btn_watch = QPushButton('开始监听')
        self.btn_watch.setObjectName('start')
        self.btn_watch.setStyleSheet('background:%s;color:#fff;border:none;border-radius:3px;padding:6px 16px;' % C_START)
        self.btn_watch.clicked.connect(safe(self.toggle_watch))
        th.addWidget(self.btn_watch)
        vbox.addWidget(top)

        # 中部：侧栏 + 日志区
        mid = QWidget()
        mh = QHBoxLayout(mid)
        mh.setContentsMargins(0, 0, 0, 0)
        mh.setSpacing(0)
        self.sidebar = self._build_sidebar()
        mh.addWidget(self.sidebar)

        # 日志区
        self.view = LogView()
        self.view.set_backdrop(self.cfg.get('bg_image', ''),
                               float(self.cfg.get('bg_dim', 0.55)),
                               self.cfg.get('bg_fit', 'cover'))
        self.view.set_fps(int(self.cfg.get('bg_fps', 0) or 0))
        self.view.set_show_orig(self.show_orig)
        self.view.set_font(self.cfg.get('font_family', 'Microsoft YaHei UI'),
                           int(self.cfg.get('font_size', 11) or 11))
        self.view.set_layout_mode(self.cfg.get('layout_mode', 'list'))
        self.view.set_colors({
            'fg': self.cfg.get('color_fg', ''),
            'trans': self.cfg.get('color_trans', ''),
            'name': self.cfg.get('color_name', ''),
            'ts': self.cfg.get('color_ts', ''),
        })
        self.view.sig_fps.connect(safe(self._on_fps))
        mh.addWidget(self.view, 1)
        vbox.addWidget(mid, 1)

        # 状态栏
        bar = QWidget()
        bar.setObjectName('statusbar')
        bh = QHBoxLayout(bar)
        bh.setContentsMargins(10, 4, 10, 4)
        self.lb_status = QLabel('就绪')
        self.lb_status.setStyleSheet('color:%s;' % C_DIM)
        bh.addWidget(self.lb_status, 1)
        self.lb_fps = QLabel('')
        self.lb_fps.setStyleSheet('color:%s;font-size:9pt;' % C_DIM)
        bh.addWidget(self.lb_fps)
        self.cb_debug = QCheckBox('调试'); self.cb_debug.setChecked(self.debug_on)
        self.cb_debug.toggled.connect(safe(self._toggle_debug))
        bh.addWidget(self.cb_debug)
        self.cb_orig = QCheckBox('显示原文'); self.cb_orig.setChecked(self.show_orig)
        self.cb_orig.toggled.connect(safe(self._toggle_orig))
        bh.addWidget(self.cb_orig)
        self.cb_top = QCheckBox('置顶'); self.cb_top.setChecked(self.topmost)
        self.cb_top.toggled.connect(safe(self._toggle_top))
        bh.addWidget(self.cb_top)
        btn_set = QPushButton('⚙ 设置'); btn_set.clicked.connect(safe(self.open_settings))
        bh.addWidget(btn_set)
        vbox.addWidget(bar)

        # 底部
        bottom = QWidget()
        bottom.setObjectName('bottombar')
        bb = QHBoxLayout(bottom)
        bb.setContentsMargins(10, 8, 10, 8)
        self.ed_input = QLineEdit()
        self.ed_input.setObjectName('inputField')
        self.ed_input.setPlaceholderText('输入想发到游戏里的话…')
        self.ed_input.returnPressed.connect(safe(self.reverse_translate))
        bb.addWidget(self.ed_input, 1)
        self.target = QComboBox()
        for k in TARGET_LANGS:
            self.target.addItem('%s（%s）' % (LANG_NAMES[k], k))
        cur = self.cfg.get('target_lang', '英语（en）')
        idx = self.target.findText(cur)
        if idx >= 0:
            self.target.setCurrentIndex(idx)
        bb.addWidget(self.target)
        btn_tr = QPushButton('翻译并复制')
        self.btn_translate = btn_tr
        btn_tr.setObjectName('accent')
        btn_tr.setStyleSheet('background:%s;color:#10232b;font-weight:bold;border:none;border-radius:3px;padding:6px 14px;' % C_ACCENT)
        btn_tr.clicked.connect(safe(self.reverse_translate))
        bb.addWidget(btn_tr)
        vbox.addWidget(bottom)

        self.apply_theme(self.theme_name)
        self._setup_tray()

        self.sig_sys.connect(safe(self._on_sys))
        self.sig_chat.connect(safe(self._on_chat))
        self.sig_status.connect(safe(self.lb_status.setText))
        self.sig_fps.connect(safe(self._on_fps))
        self.sig_reverse.connect(safe(self._on_reverse_done))
        self.view.add_sys('就绪：选好 console.log → 点「开始监听」。只翻译从现在开始的新聊天。')

        if self.topmost:
            self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
            self.show()
        self._status_fps = 0.0


    # ---------------- 侧栏（C 主题） ----------------
    def _build_sidebar(self):
        bar = QWidget()
        bar.setFixedWidth(212)
        bar.setObjectName('sidebar')
        v = QVBoxLayout(bar)
        v.setContentsMargins(16, 18, 16, 16)
        v.setSpacing(6)
        logo = QLabel('\u8bd1')
        logo.setAlignment(Qt.AlignCenter)
        logo.setFixedSize(38, 38)
        logo.setObjectName('logo')
        v.addWidget(logo)
        title = QLabel('CS2 \u7ffb\u8bd1')
        title.setStyleSheet('font-size:13pt;font-weight:bold;')
        v.addWidget(title)
        v.addSpacing(16)
        self._scope_btns = {}
        names = {'player': '\u804a\u5929', 'server': '\u670d\u52a1\u5668',
                 'system': '\u7cfb\u7edf', 'bot': 'BOT', 'self': '\u6211\u7684\u6d88\u606f'}
        for key, label in names.items():
            b = QPushButton(label)
            b.setCheckable(True)
            b.setChecked(bool(self.scope.get(key, True)))
            b.setProperty('scope', key)
            b.clicked.connect(lambda _c=False, k=key: self._toggle_scope(k))
            b.setStyleSheet('text-align:left;padding:8px 12px;')
            self._scope_btns[key] = b
            v.addWidget(b)
        v.addStretch(1)
        self.lb_side_state = QLabel('\u672a\u76d1\u542c')
        self.lb_side_state.setStyleSheet('font-weight:bold;')
        v.addWidget(self.lb_side_state)
        btn = QPushButton('\u8bbe\u7f6e')
        btn.clicked.connect(self.open_settings)
        v.addWidget(btn)
        return bar

    def _toggle_scope(self, key):
        self.scope[key] = not self.scope.get(key, True)
        btn = self._scope_btns.get(key)
        if btn:
            btn.setChecked(self.scope[key])
        self.cfg['tr_' + key] = self.scope[key]
        save_config(self.cfg)

    # ---------------- 托盘 ----------------
    def _setup_tray(self):
        icon = self.windowIcon()
        if icon.isNull():
            icon = QIcon(os.path.join(app_dir(), 'app_icon.ico'))
        self.tray = QSystemTrayIcon(icon, self)
        self.tray.setToolTip('%s v%s' % (APP_TITLE, APP_VERSION))
        menu = QMenu()
        act_show = QAction('显示窗口', self)
        act_show.triggered.connect(safe(self._show_from_tray))
        self._tray_watch = QAction('开始监听', self)
        self._tray_watch.triggered.connect(safe(self.toggle_watch))
        act_set = QAction('设置…', self)
        act_set.triggered.connect(safe(self.open_settings))
        act_quit = QAction('退出', self)
        act_quit.triggered.connect(safe(self._quit_app))
        menu.addAction(act_show)
        menu.addAction(self._tray_watch)
        menu.addSeparator()
        menu.addAction(act_set)
        menu.addAction(act_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(safe(self._tray_activated))
        self.tray.show()

    def _tray_activated(self, reason):
        if reason in (QSystemTrayIcon.DoubleClick, QSystemTrayIcon.Trigger):
            self._show_from_tray()

    def _show_from_tray(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _quit_app(self):
        self._real_quit = True
        self.close()
        QApplication.quit()

    # ---------------- 状态 ----------------
    def _enable_watch_if_needed(self):
        pass

    def _on_fps(self, fps):
        self._status_fps = fps
        self.lb_fps.setText('%.0f fps' % fps)

    def _on_sys(self, msg):
        self.view.add_sys(msg)

    def _on_chat(self, ts, name, orig, trans, err):
        self.view.add_chat(ts, name, orig, trans or None, err or None,
                           hide_orig=(not self.show_orig) and bool(trans))

    def _on_translated(self, ts, name, orig, out, err, cat):
        self._on_chat(ts, name, orig, out, err)

    # ---------------- 监听 ----------------
    def pick_log(self):
        p, _ = QFileDialog.getOpenFileName(self, '选择 CS2 的 console.log', '',
                                           '日志 (*.log);;所有文件 (*.*)')
        if p:
            self.ed_path.setText(p)

    def toggle_watch(self):
        if self.watcher and self.watcher.running():
            self.watcher.stop()
            self.watcher = None
            self.btn_watch.setText('开始监听')
            if getattr(self, '_tray_watch', None):
                self._tray_watch.setText('开始监听')
            self.btn_watch.setObjectName('start')
            self.btn_watch.setStyleSheet('background:%s;color:#fff;border:none;border-radius:3px;padding:6px 16px;' % C_START)
            self.lb_status.setText('已停止监听')
            if getattr(self, 'lb_side_state', None):
                self.lb_side_state.setText('未监听')
            self.view.add_sys('已停止监听')
            return
        path = self.ed_path.text().strip()
        if not path or not os.path.isfile(path):
            QMessageBox.warning(self, APP_TITLE, '找不到 console.log，请先点「浏览」选对文件。')
            return
        tr = Translator(proxy=self.cfg.get('proxy', ''),
                        api_base=self.cfg.get('api_base', ''),
                        api_key=self.cfg.get('api_key', ''),
                        api_model=self.cfg.get('api_model', ''),
                        email=self.cfg.get('mm_email', ''))
        self.worker.start(tr)
        self.watcher = LogWatcher(path)
        self.watcher.sig_line.connect(safe(self._on_line))
        self.watcher.sig_error.connect(safe(self.sig_sys.emit))
        self.watcher.start()
        self.btn_watch.setText('停止监听')
        if getattr(self, '_tray_watch', None):
            self._tray_watch.setText('停止监听')
        self.btn_watch.setObjectName('stop')
        self.btn_watch.setStyleSheet('background:%s;color:#fff;' % C_STOP)
        self.lb_status.setText('监听中: %s' % os.path.basename(path))
        if getattr(self, 'lb_side_state', None):
            self.lb_side_state.setText('● 监听中')
        self.view.add_sys('开始监听：已跳过历史消息，只翻译从现在开始的新聊天')

    def _on_line(self, line):
        if not line.strip():
            return
        if self.debug_on:
            self._dbg_write('RAW        ' + line[:400])
        item = parse_chat(line, self.own_name)
        if not item:
            if self.debug_on:
                self._dbg_write('SKIP       ' + line[:400])
            return
        name, msg, cat = item
        if self.debug_on:
            self._dbg_write('CHAT[%s]    %s' % (cat, line[:400]))
        if not self.scope.get(cat, True):
            return
        ts = time.strftime('%H:%M:%S')
        m = PREFIX_TS.search(line[:40])
        if m:
            ts = m.group(1)
        self.worker.submit(ts, name, msg, cat)

    # ---------------- 开关 ----------------
    def _toggle_debug(self, v):
        self.debug_on = bool(v)
        self.cfg['debug'] = self.debug_on
        save_config(self.cfg)

    def _toggle_orig(self, v):
        self.show_orig = bool(v)
        self.view.set_show_orig(self.show_orig)
        self.cfg['show_orig'] = self.show_orig
        save_config(self.cfg)

    def _toggle_top(self, v):
        self.topmost = bool(v)
        self.setWindowFlag(Qt.WindowStaysOnTopHint, self.topmost)
        self.show()
        self.cfg['topmost'] = self.topmost
        save_config(self.cfg)

    def fit_screen(self):
        scr = QApplication.primaryScreen().availableGeometry()
        w = max(600, int(scr.width() * 0.62))
        h = max(420, int(scr.height() * 0.62))
        self.resize(w, h)
        self.move(scr.center() - self.rect().center())
        self._save_geometry()

    # ---------------- 主题 ----------------
    def apply_theme(self, name):
        self.theme_name = (name or 'A').upper()[:1]
        th = theme_of(self.theme_name)
        self.theme = th
        self.setStyleSheet(build_qss(th))
        self.view.set_theme(self.theme_name)
        if getattr(self, 'sidebar', None) is not None:
            self.sidebar.setVisible(th['sidebar'])
        # 主按钮 / 状态色
        self.btn_watch.setStyleSheet(
            'background:%s;color:%s;border:none;border-radius:%dpx;padding:7px 18px;font-weight:bold;'
            % (th['accent'], th['accent_fg'], th['radius']))
        self.lb_status.setStyleSheet('color:%s;' % th['ts'])
        self.lb_fps.setStyleSheet('color:%s;font-size:9pt;' % th['ts'])
        if getattr(self, 'lb_side_state', None):
            self.lb_side_state.setStyleSheet('font-weight:bold;color:%s;' % th['accent'])
        if getattr(self, 'sidebar', None):
            self.sidebar.setStyleSheet(
                '#sidebar { background:%s; border-right:1px solid %s; }'
                % (th['bar'], _mix(th['field2'], '#ffffff', 0.10)))
        if hasattr(self, 'btn_translate'):
            self.btn_translate.setStyleSheet(
                'background:%s;color:%s;border:none;border-radius:%dpx;padding:8px 20px;font-weight:bold;'
                % (th['accent'], th['accent_fg'], th['radius']))

    # ---------------- 设置 ----------------
    def open_settings(self):
        dlg = SettingsDialog(self)
        dlg.exec()

    def apply_settings(self, d):
        self.cfg.update(d)
        self.own_name = d.get('own_name', '')
        self.view.set_backdrop(d['bg_image'], d['bg_dim'], d['bg_fit'])
        self.view.set_fps(d['bg_fps'])
        self.view.set_font(d.get('font_family', 'Microsoft YaHei UI'),
                           int(d.get('font_size', 11) or 11))
        self.view.set_layout_mode(d.get('layout_mode', 'list'))
        self.view.set_colors({
            'fg': d.get('color_fg', ''),
            'trans': d.get('color_trans', ''),
            'name': d.get('color_name', ''),
            'ts': d.get('color_ts', ''),
        })
        if d.get('ui_theme'):
            self.apply_theme(d['ui_theme'])
        if d.get('autostart') is not None:
            if bool(d['autostart']) != get_autostart():
                set_autostart(bool(d['autostart']))
        self.setWindowOpacity(d.get('alpha', 1.0))
        for k, v in d.items():
            if k.startswith('tr_'):
                self.scope[k[3:]] = v
        self.scope.update({k: self.scope.get(k, True) for k in self.scope})
        save_config(self.cfg)

    # ---------------- 反向翻译 ----------------
    def reverse_translate(self):
        text = self.ed_input.text().strip()
        if not text:
            return
        label = self.target.currentText()
        m = re.search(r'（(\w[\w-]*)）', label)
        tl = m.group(1) if m else 'en'
        tr = Translator(proxy=self.cfg.get('proxy', ''),
                        api_base=self.cfg.get('api_base', ''),
                        api_key=self.cfg.get('api_key', ''),
                        api_model=self.cfg.get('api_model', ''),
                        email=self.cfg.get('mm_email', ''))
        self.lb_status.setText('正在翻译…')

        def work():
            try:
                out = tr.translate(text, tl)
                self.sig_reverse.emit(out, '')
            except Exception as e:
                self.sig_reverse.emit('', str(e))

        threading.Thread(target=work, daemon=True).start()

    def _on_reverse_done(self, out, err):
        if err:
            self.lb_status.setText('翻译失败：%s' % err)
            return
        QApplication.clipboard().setText(out)
        self.lb_status.setText('已复制：%s' % out)
        self.ed_input.clear()

    # ---------------- 调试日志 ----------------
    def _dbg_write(self, s):
        try:
            p = os.path.join(app_dir(), DEBUG_NAME)
            if self._dbg_file is None or self._dbg_size > 10 * 1024 * 1024:
                if self._dbg_file:
                    try:
                        self._dbg_file.close()
                    except Exception:
                        pass
                self._dbg_file = open(p, 'a', encoding='utf-8', errors='replace')
                self._dbg_size = os.path.getsize(p) if os.path.exists(p) else 0
            line = time.strftime('%m/%d %H:%M:%S ') + s + '\n'
            self._dbg_file.write(line)
            self._dbg_file.flush()
            self._dbg_size += len(line.encode('utf-8'))
        except Exception:
            pass

    # ---------------- 关闭 ----------------
    def event(self, ev):
        try:
            return super().event(ev)
        except Exception:
            import traceback
            crash_log(traceback.format_exc())
            return False

    def _save_geometry(self):
        dpr = getattr(self, '_dpr', 1.0) or 1.0
        self.cfg.update({
            'width': int(self.width() * dpr), 'height': int(self.height() * dpr),
            'x': int(self.x() * dpr), 'y': int(self.y() * dpr),
            'log_path': self.ed_path.text(),
            'target_lang': self.target.currentText(),
            'show_orig': self.show_orig,
            'topmost': self.topmost,
            'debug': self.debug_on,
            'alpha': self.windowOpacity(),
        })
        for k, _l, _d in SCOPE_ITEMS:
            self.cfg['tr_' + k] = bool(self.scope.get(k, True))
        save_config(self.cfg)

    def _shutdown_threads(self):
        try:
            if getattr(self, 'view', None) is not None and self.view.backdrop is not None:
                self.view.backdrop.stop_prefetch()
        except Exception:
            pass
        try:
            if self.watcher:
                self.watcher.stop()
                self.watcher = None
        except Exception:
            pass
        try:
            self.worker.stop()
        except Exception:
            pass

    def closeEvent(self, ev):
        if getattr(self, '_real_quit', False):
            self._save_geometry()
            self._shutdown_threads()
            super().closeEvent(ev)
            return
        if bool(self.cfg.get('close_to_tray', False)) and getattr(self, 'tray', None):
            self._save_geometry()
            self.hide()
            self.tray.showMessage(APP_TITLE, '已最小化到托盘，双击图标恢复',
                                  QSystemTrayIcon.Information, 1500)
            ev.ignore()
            return
        self._save_geometry()
        self._shutdown_threads()
        super().closeEvent(ev)


def main():
    fmt = QSurfaceFormat()
    fmt.setVersion(3, 3)
    fmt.setProfile(QSurfaceFormat.CoreProfile)
    fmt.setDepthBufferSize(0)
    fmt.setStencilBufferSize(0)
    fmt.setSwapInterval(1)
    QSurfaceFormat.setDefaultFormat(fmt)

    install_crash_guard()

    class SafeApp(QApplication):
        def notify(self, obj, ev):
            try:
                return super().notify(obj, ev)
            except Exception:
                import traceback
                crash_log(traceback.format_exc())
                return False

    app = SafeApp(sys.argv)
    font = QFont('Microsoft YaHei UI', 10)
    app.setFont(font)
    win = MainWindow()
    win.show()
    win.showNormal()
    win.raise_()
    win.activateWindow()
    if '--theme' in sys.argv:
        idx = sys.argv.index('--theme')
        if len(sys.argv) > idx + 1:
            win.apply_theme(sys.argv[idx + 1])
    # 开发自检：--shot <png> 截图后退出（不需要窗口在前台）
    if '--shot' in sys.argv:
        idx = sys.argv.index('--shot')
        out = sys.argv[idx + 1] if len(sys.argv) > idx + 1 else 'shot.png'
        def _grab():
            try:
                win.grab().save(out)
                print('shot saved', out)
            except Exception as e:
                print('shot failed', e)
            app.quit()
        QTimer.singleShot(2000, _grab)
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
