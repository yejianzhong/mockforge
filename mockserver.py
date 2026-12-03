#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MockForge - 轻量级可配置 Mock 服务
================================

零依赖（Python 3.7+ 标准库），单文件启动：
    python3 mockserver.py            # 默认 0.0.0.0:9099
    python3 mockserver.py 8080       # 指定端口
    PORT=8080 python3 mockserver.py

功能：
  * 浏览器管理界面（/）增删改查 Mock 接口
  * 自定义响应状态码 / 响应头 / 响应体
  * 分页引擎：自定义包裹格式、字段路径、参数别名
  * 响应体模板变量（{{items}} {{total}} {{page}} {{uuid}} ...）
  * 路径通配 /api/user/* 兜底
  * 失败模拟（概率）与延迟模拟
  * 请求日志实时查看

数据保存于脚本同目录 mockstore.json，改配置即时生效，无需重启。
"""

import json
import os
import random
import re
import sys
import threading
import time
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn


try:
    from http.server import ThreadingHTTPServer  # Python 3.7+
except ImportError:  # Python 3.6 及更早
    class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
        daemon_threads = True
        allow_reuse_address = True
from urllib.parse import urlparse, parse_qs, unquote

# --------------------------------------------------------------------------
# 常量与全局状态
# --------------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STORE_FILE = os.path.join(BASE_DIR, "mockstore.json")

# 登录页自身需要加载的静态资源，不参与鉴权
PUBLIC_STATIC = frozenset([
    "/static/i18n.js",
    "/static/favicon.svg",
])
STATIC_DIR = os.path.join(BASE_DIR, "static")

DEFAULT_HEADERS = {
    "Content-Type": "application/json; charset=utf-8",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, PATCH, OPTIONS",
    "Access-Control-Allow-Headers": "*",
    "Access-Control-Max-Age": "86400",
}

MAX_LOG = 500

_lock = threading.RLock()
_logs = []          # list[dict]
_log_seq = 0


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# --------------------------------------------------------------------------
# 配置持久化
# --------------------------------------------------------------------------

def load_store():
    if not os.path.exists(STORE_FILE):
        return {"mocks": []}
    try:
        with open(STORE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or "mocks" not in data:
            return {"mocks": []}
        return data
    except Exception as e:
        print("[warn] mockstore.json 解析失败，使用空配置:", e)
        return {"mocks": []}


def save_store(store):
    tmp = STORE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(store, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STORE_FILE)


STORE = load_store()


# --------------------------------------------------------------------------
# 登录认证
# --------------------------------------------------------------------------

import base64
import hashlib
import hmac
import secrets

DEFAULT_USER = "admin"
DEFAULT_PASS = "mockforge"
SESSION_COOKIE = "mockforge_sid"
SESSION_TTL = 12 * 3600  # 12 小时
_sessions = {}  # sid -> {user, expire}


def hash_password(password, salt=None):
    """PBKDF2-HMAC-SHA256，返回 'salt$hash'（均为 hex）。"""
    if salt is None:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                             bytes.fromhex(salt), 100000)
    return "%s$%s" % (salt, dk.hex())


def verify_password(password, stored):
    try:
        salt, _ = stored.split("$", 1)
    except (ValueError, AttributeError):
        return False
    if not salt:
        return False
    return hmac.compare_digest(hash_password(password, salt), stored)


def _read_auth_from_disk():
    """直接从磁盘读取最新认证配置（避免内存与文件不一致）。"""
    try:
        if os.path.exists(STORE_FILE):
            with open(STORE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            cfg = data.get("auth") if isinstance(data, dict) else None
            if isinstance(cfg, dict) and cfg.get("password"):
                # 同步回内存，保持一致
                with _lock:
                    STORE["auth"] = cfg
                return dict(cfg)
    except Exception as e:
        print("[warn] 读取磁盘认证配置失败:", e)
    return None


def auth_config():
    """读取认证配置。以磁盘为准，磁盘没有才初始化并落盘。"""
    disk = _read_auth_from_disk()
    if disk:
        return disk

    with _lock:
        cfg = STORE.get("auth")
        if not isinstance(cfg, dict) or not cfg.get("password"):
            cfg = {
                "enabled": True,
                "username": DEFAULT_USER,
                "password": hash_password(DEFAULT_PASS),
                "defaultCredentials": True,
            }
            STORE["auth"] = cfg
            try:
                save_store(STORE)
                print("[auth] 已生成默认账号 admin / %s" % DEFAULT_PASS)
            except Exception as e:
                print("[warn] 无法写入认证配置:", e)
        return dict(cfg)


def auth_enabled():
    return bool(auth_config().get("enabled", True))


def new_session(user):
    sid = secrets.token_urlsafe(32)
    with _lock:
        # 清理过期会话
        now = time.time()
        for k in [k for k, v in _sessions.items() if v["expire"] < now]:
            del _sessions[k]
        _sessions[sid] = {"user": user, "expire": now + SESSION_TTL}
    return sid


def check_session(sid):
    if not sid:
        return None
    with _lock:
        s = _sessions.get(sid)
        if not s:
            return None
        if s["expire"] < time.time():
            del _sessions[sid]
            return None
        return s["user"]


def drop_session(sid):
    with _lock:
        _sessions.pop(sid, None)



def add_log(entry):
    global _log_seq
    with _lock:
        _log_seq += 1
        entry["id"] = _log_seq
        _logs.append(entry)
        if len(_logs) > MAX_LOG:
            del _logs[: len(_logs) - MAX_LOG]


# --------------------------------------------------------------------------
# 工具函数
# --------------------------------------------------------------------------

def get_path(obj, path):
    """按 a.b.c 路径取值；$ 表示对象本身；缺失返回 None。"""
    if path is None or path == "" or path == "$":
        return obj
    cur = obj
    for part in str(path).split("."):
        if part == "":
            continue
        if isinstance(cur, dict):
            if part not in cur:
                return None
            cur = cur[part]
        elif isinstance(cur, list):
            try:
                cur = cur[int(part)]
            except (ValueError, IndexError):
                return None
        else:
            return None
    return cur


def apply_pattern(index, pattern):
    """根据数据集条目的格式生成第 index 条数据。

    pattern: dict | list | 标量。若某字段是字符串且含 `` 占位，会被替换。
    """
    n = index + 1
    if isinstance(pattern, dict):
        out = {}
        for k, v in pattern.items():
            out[k] = apply_pattern(index, v)
        return out
    if isinstance(pattern, list):
        return [apply_pattern(index, v) for v in pattern]
    if isinstance(pattern, str):
        return render_gen_string(pattern, {
            "n": n,
            "index": index,
            "i": index,
            "uuid": uuid.uuid4().hex,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "datetime": now_str(),
        })
    return pattern


_NUM_STR = re.compile(r"^-?\d+$")


def render_gen_string(text, ctx):
    """渲染生成规则中的字符串。

    约定（便于在 JSON 里表达数字/布尔）：
      "__{{n}}__"   整个字符串就是变量 → 保留原始类型（数字仍是数字）
      "用户{{n}}"   混合文本 → 全部转字符串
    """
    s = text.strip()
    if s.startswith("__") and s.endswith("__") and len(s) > 4:
        inner = s[2:-2].strip()
        m = _PLACEHOLDER.fullmatch(inner)
        if m and m.group(1) in ctx:
            return ctx[m.group(1)]
        return inner
    out = _PLACEHOLDER.sub(
        lambda mm: str(ctx[mm.group(1)]) if mm.group(1) in ctx else mm.group(0), text)
    return out


def build_dataset(cfg):
    """根据接口配置生成完整数据集（list）。"""
    ds = cfg.get("dataSet")
    if ds is None:
        return []
    # 形式 1：{"gen": {...}} 生成
    if isinstance(ds, dict) and "gen" in ds:
        gen = ds.get("gen") or {}
        try:
            count = int(gen.get("count", 0))
        except (TypeError, ValueError):
            count = 0
        pattern = gen.get("template", {})
        return [apply_pattern(i, pattern) for i in range(count)]
    # 形式 2：数组：支持 {"repeat": true, "count": N} 扩写
    if isinstance(ds, list):
        if ds and isinstance(ds[0], dict) and ds[0].get("__repeat"):
            try:
                count = int(ds[0].get("count", 0))
            except (TypeError, ValueError):
                count = 0
            pattern = ds[0].get("template", {})
            return [apply_pattern(i, pattern) for i in range(count)]
        return ds
    return []


_PLACEHOLDER = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")


def substitute(template, ctx, raw_double=False):
    """替换 {{var}}；raw_double=True 时对含 __RAW__ 标记的整体替换。

    为了支持"对象/数组整体插入"，我们采用先遍历结构再在字符串位置插入。
    字符串中的 {{items}} 若目标是 list/dict，会返回标记串，由外层还原。
    """
    if isinstance(template, dict):
        return {k: substitute(v, ctx, raw_double) for k, v in template.items()}
    if isinstance(template, list):
        return [substitute(v, ctx, raw_double) for v in template]
    if isinstance(template, str):
        m = _PLACEHOLDER.fullmatch(template.strip())
        if m and m.group(1) in ctx:
            val = ctx[m.group(1)]
            if isinstance(val, (dict, list)):
                return MarkedValue(val)
            return val
        def repl(mm):
            key = mm.group(1)
            if key in ctx:
                val = ctx[key]
                if isinstance(val, (dict, list)):
                    return json.dumps(val, ensure_ascii=False)
                if isinstance(val, bool):
                    return "true" if val else "false"
                return "" if val is None else str(val)
            return mm.group(0)
        return _PLACEHOLDER.sub(repl, template)
    return template


class MarkedValue:
    """包裹"整体插入"的值，序列化时直接输出原对象。"""
    __slots__ = ("value",)

    def __init__(self, value):
        self.value = value


def to_plain(obj):
    if isinstance(obj, MarkedValue):
        return to_plain(obj.value)
    if isinstance(obj, dict):
        return {k: to_plain(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [to_plain(v) for v in obj]
    return obj


# --------------------------------------------------------------------------
# 分页引擎
# --------------------------------------------------------------------------

def int_or(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def pick_param(params, body, name, source, body_path):
    """按参数来源优先顺序取值。

    source: query | body | both（默认 both）
    body_path: body 内的参数所在路径，如 "pageInfo"；空表示顶层

    返回字符串或 None。顺序：按 source 先查 query 再查 body（both）。
    """
    source = (source or "both").lower()
    if source not in ("query", "body", "both"):
        source = "both"

    def from_query():
        if not params or name not in params:
            return None
        v = params[name]
        if isinstance(v, list):
            v = v[0] if v else None
        return v

    def from_body():
        if body is None:
            return None
        container = body
        if body_path:
            container = get_path(body, body_path)
            if container is None:
                return None
        if isinstance(container, dict):
            return container.get(name)
        return None

    order = (from_query, from_body) if source != "body" else (from_body, from_query)
    if source == "query":
        order = (from_query,)
    for fn in order:
        v = fn()
        if v is not None and v != "":
            return v
    return None


def render_pagination(cfg, params, body=None):
    """核心分页逻辑，返回 (body_text, meta)。

    cfg 关键字段：
      dataSet          数据集 / 生成规则
      pageParam        页码参数名，默认 page
      sizeParam        每页参数名，默认 pageSize
      paramSource      分页参数来源：query / body / both（默认 both）
      bodyParamPath    body 内参数所在路径，如 pageInfo；空为顶层
      pageBase         页码起始值，默认 1（传 0 表示从 0 开始）
      wrap             响应体模板，默认 {"code":0,"data":{"list":"{{items}}","total":"{{total}}"}}
      maxPageSize      单页上限，默认 100
      defaultPageSize  默认每页，默认 10
      extra            额外注入到 wrap 的变量（dict）
    """
    dataset = build_dataset(cfg)
    total = len(dataset)

    page_param = cfg.get("pageParam") or "page"
    size_param = cfg.get("sizeParam") or "pageSize"
    page_base = int_or(cfg.get("pageBase"), 1)
    default_size = int_or(cfg.get("defaultPageSize"), 10) or 10
    max_size = int_or(cfg.get("maxPageSize"), 100) or 100

    source = cfg.get("paramSource") or "both"
    body_path = cfg.get("bodyParamPath") or ""

    raw_page = pick_param(params, body, page_param, source, body_path)
    raw_size = pick_param(params, body, size_param, source, body_path)
    page = int_or(raw_page, page_base)
    size = int_or(raw_size, default_size)

    if size <= 0:
        size = default_size
    if size > max_size:
        size = max_size
    if page < page_base:
        page = page_base

    offset = (page - page_base) * size
    items = dataset[offset: offset + size] if offset < total else []
    total_pages = (total + size - 1) // size if size > 0 else 0

    ctx = {
        "items": items,
        "total": total,
        "page": page,
        "pageNum": page,
        "pageSize": size,
        "size": size,
        "totalPages": total_pages,
        "pages": total_pages,
        "hasNext": (page - page_base + 1) < total_pages,
        "hasPrev": page > page_base,
        "nextPage": page + 1 if (page - page_base + 1) < total_pages else None,
        "prevPage": page - 1 if page > page_base else None,
        "offset": offset,
        "count": len(items),
        "uuid": uuid.uuid4().hex,
        "timestamp": int(time.time() * 1000),
        "datetime": now_str(),
    }
    extra = cfg.get("extra")
    if isinstance(extra, dict):
        ctx.update(extra)

    wrap = cfg.get("wrap")
    if wrap is None or wrap == "":
        wrap = {"code": 0, "message": "ok",
                "data": {"list": "{{items}}", "total": "{{total}}"}}

    body = substitute(wrap, ctx)
    body = to_plain(body)
    text = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False, indent=2)
    return text, {"page": page, "pageSize": size, "total": total,
                  "totalPages": total_pages, "returned": len(items)}


def render_plain(cfg, req):
    """非分页模式的响应体渲染。"""
    body = cfg.get("body")
    if body is None:
        body = {}
    ctx = {
        "uuid": uuid.uuid4().hex,
        "timestamp": int(time.time() * 1000),
        "datetime": now_str(),
        "method": req["method"],
        "path": req["path"],
        "query": json.dumps(req["query"], ensure_ascii=False),
        "body": json.dumps(req["body"], ensure_ascii=False),
        "random": random.randint(100000, 999999),
    }
    out = substitute(body, ctx)
    out = to_plain(out)
    if isinstance(out, str):
        return out
    return json.dumps(out, ensure_ascii=False, indent=2)


# --------------------------------------------------------------------------
# 路由匹配
# --------------------------------------------------------------------------

def _path_to_regex(pattern):
    """
    支持：
      /api/user/:id       单段变量
      /api/user/*         单段通配（以 /* 结尾时另由 match_wildcard 兑底匹配多段）
      /api/user/#         剩余全部
      /api/user/{id}      单段变量（花括号风格）
    """
    p = pattern.strip()
    if not p.startswith("/"):
        p = "/" + p
    parts = p.split("/")
    out = []
    for seg in parts:
        if seg == "*":
            # * 与 :id 都只匹配单段，但 * 视为兜底段：单段 => [^/]+
            out.append("[^/]+")
        elif seg == "#":
            out.append(".*")
        elif seg.startswith(":") and len(seg) > 1:
            out.append("[^/]+")
        elif re.fullmatch(r"\{[a-zA-Z0-9_]+\}", seg):
            out.append("[^/]+")
        else:
            out.append(re.escape(seg))
    return re.compile("^" + "/".join(out) + "/?$")


def match_wildcard(pattern, path):
    """通配兜底：以 /* 或 /# 结尾时匹配剩余全部路径。

    /api/ext/*   => 匹配 /api/ext/a、/api/ext/a/b/c
    /api/ext/#   => 同上
    /api/ext/*/x => 保持单段语义（不做后缀削除）
    """
    p = pattern.strip()
    if not p.startswith("/"):
        p = "/" + p
    if p.endswith("/*") or p.endswith("/#"):
        prefix = p[:-2]
        if path == prefix or path == prefix + "/":
            return True
        return path.startswith(prefix + "/")
    return False


_ROUTE_CACHE = {}


def match_path(pattern, path):
    rx = _ROUTE_CACHE.get(pattern)
    if rx is None:
        rx = _path_to_regex(pattern)
        _ROUTE_CACHE[pattern] = rx
    return bool(rx.match(path))


def find_mock(method, path):
    """精确优先，其次通配；方法不匹配返回 None（放行给 404）。"""
    with _lock:
        mocks = list(STORE.get("mocks", []))

    method = (method or "GET").upper()
    candidates = []
    for m in mocks:
        if not m.get("enabled", True):
            continue
        mm = (m.get("method") or "ANY").upper()
        if mm != "ANY" and mm != method:
            continue
        mp = m.get("path", "")
        if match_path(mp, path):
            score = 0 if mp == path else 1
            if mm == "ANY":
                score += 0.5
            candidates.append((score, m))
        elif match_wildcard(mp, path):
            # 通配兑底：分数更高（优先级更低）
            score = 2 + (0.5 if mm == "ANY" else 0)
            candidates.append((score, m))
    candidates.sort(key=lambda x: x[0])
    return candidates[0][1] if candidates else None


# --------------------------------------------------------------------------
# HTTP Handler
# --------------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    server_version = "MockForge/1.0"
    protocol_version = "HTTP/1.1"

    # --- 基础设施 ---
    def log_message(self, fmt, *args):
        pass  # 静默，避免刷屏

    def _send(self, code, body_bytes, headers=None):
        self.send_response(code)
        hdrs = dict(DEFAULT_HEADERS)
        if headers:
            hdrs.update({k: v for k, v in headers.items()})
        for k, v in hdrs.items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body_bytes)))
        self.end_headers()
        try:
            self.wfile.write(body_bytes)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _send_json(self, code, obj, headers=None):
        data = json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8")
        self._send(code, data, headers)

    def _read_body(self):
        length = self.headers.get("Content-Length")
        if not length:
            return b""
        try:
            n = int(length)
        except ValueError:
            return b""
        return self.rfile.read(n) if n > 0 else b""

    # --- 方法分发 ---
    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_PUT(self):
        self._dispatch("PUT")

    def do_DELETE(self):
        self._dispatch("DELETE")

    def do_PATCH(self):
        self._dispatch("PATCH")

    def do_HEAD(self):
        self._dispatch("HEAD")

    def do_OPTIONS(self):
        self._send(204, b"")

    # --- 主流程 ---
    def _dispatch(self, method):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        query = parse_qs(parsed.query, keep_blank_values=True)
        started = time.time()
        raw_body = self._read_body()
        body_json = None
        if raw_body:
            try:
                body_json = json.loads(raw_body.decode("utf-8"))
            except Exception:
                body_json = raw_body.decode("utf-8", "replace")

        # 登录相关（无需会话）
        if path == "/login" and method == "GET":
            return self._serve_static("login.html")
        if path == "/__admin/login" and method == "POST":
            return self._login(body_json)
        if path == "/__admin/logout" and method == "POST":
            return self._logout()
        if path == "/__admin/session" and method == "GET":
            return self._session_info()

        # 管理界面与静态资源：需要登录
        if path == "/" or path == "/index.html":
            if not self._current_user():
                return self._redirect("/login")
            return self._serve_static("index.html")
        # 登录页自身依赖的静态资源：不鉴权
        if path in ("/favicon.ico", "/static/favicon.svg"):
            return self._serve_static("favicon.svg")
        if path in PUBLIC_STATIC:
            return self._serve_static(path[len("/static/"):])
        if path.startswith("/static/"):
            if not self._current_user():
                return self._send(401, b"unauthorized", {"Content-Type": "text/plain; charset=utf-8"})
            return self._serve_static(path[len("/static/"):])
        if path.startswith("/__admin/"):
            if not self._current_user():
                return self._send_json(401, {"error": "未登录或会话已过期", "needLogin": True})
            return self._admin(method, path, query, body_json, raw_body)

        # Mock 接口
        mock = find_mock(method, path)
        if not mock:
            elapsed = int((time.time() - started) * 1000)
            add_log({"time": now_str(), "method": method, "path": path,
                     "query": parsed.query, "status": 404, "ms": elapsed,
                     "matched": None, "note": "无匹配规则"})
            return self._send_json(404, {
                "error": "MockForge: no mock matched",
                "method": method, "path": path,
                "hint": "可在管理界面新增规则，或配置 %s/* 等通配规则" % path.rsplit("/", 1)[0],
            })

        # 延迟 + 失败模拟
        delay = mock.get("delayMs") or 0
        try:
            delay = int(delay)
        except (TypeError, ValueError):
            delay = 0
        if delay > 0:
            time.sleep(min(delay, 60000) / 1000.0)

        fail_rate = mock.get("failRate") or 0
        try:
            fail_rate = float(fail_rate)
        except (TypeError, ValueError):
            fail_rate = 0.0
        if fail_rate > 0 and random.random() < fail_rate:
            status = int_or(mock.get("failStatus"), 500)
            payload = mock.get("failBody")
            if payload is None:
                payload = {"error": "simulated failure", "code": status}
            elapsed = int((time.time() - started) * 1000)
            add_log({"time": now_str(), "method": method, "path": path,
                     "query": parsed.query, "status": status, "ms": elapsed,
                     "matched": mock.get("path"), "note": "模拟失败命中"})
            if isinstance(payload, (dict, list)):
                return self._send_json(status, payload, mock.get("headers"))
            return self._send(status, str(payload).encode("utf-8"), mock.get("headers"))

        req = {"method": method, "path": path, "query": query, "body": body_json}
        pagination = bool(mock.get("pagination"))
        try:
            if pagination:
                text, meta = render_pagination(mock, query, body_json)
            else:
                text, meta = render_plain(mock, req), None
        except Exception as e:
            elapsed = int((time.time() - started) * 1000)
            add_log({"time": now_str(), "method": method, "path": path,
                     "query": parsed.query, "status": 500, "ms": elapsed,
                     "matched": mock.get("path"), "note": "渲染异常: %s" % e})
            return self._send_json(500, {"error": "render error", "detail": str(e)})

        status = int_or(mock.get("status"), 200)
        elapsed = int((time.time() - started) * 1000)
        note = ""
        if meta:
            note = "p=%s size=%s total=%s" % (meta["page"], meta["pageSize"], meta["total"])
        add_log({"time": now_str(), "method": method, "path": path,
                 "query": parsed.query, "status": status, "ms": elapsed,
                 "matched": mock.get("path"), "note": note})

        # Content-Type 判断：若自定义 headers 里指定了，用它
        headers = dict(mock.get("headers") or {})
        ctype = ""
        for k, v in headers.items():
            if k.lower() == "content-type":
                ctype = v
        if not ctype:
            ctype = "application/json; charset=utf-8"
        headers["Content-Type"] = ctype
        return self._send(status, text.encode("utf-8"), headers)

    # --- 会话与登录 ---
    def _cookies(self):
        raw = self.headers.get("Cookie") or ""
        out = {}
        for part in raw.split(";"):
            if "=" in part:
                k, v = part.split("=", 1)
                out[k.strip()] = v.strip()
        return out

    def _current_user(self):
        if not auth_enabled():
            return "anonymous"
        return check_session(self._cookies().get(SESSION_COOKIE))

    def _redirect(self, location):
        self._send(302, b"", {"Location": location})

    def _login(self, body_json):
        if not isinstance(body_json, dict):
            return self._send_json(400, {"error": "请求格式错误"})
        username = (body_json.get("username") or "").strip()
        password = body_json.get("password") or ""
        cfg = auth_config()
        ok = (username == cfg.get("username") and
              verify_password(password, cfg.get("password", "")))
        if not ok:
            return self._send_json(401, {"error": "用户名或密码错误"})
        sid = new_session(username)
        cookie = "%s=%s; Path=/; HttpOnly; SameSite=Lax; Max-Age=%d" % (
            SESSION_COOKIE, sid, SESSION_TTL)
        self._send_json(200, {
            "ok": True,
            "username": username,
            "defaultCredentials": bool(cfg.get("defaultCredentials")),
        }, {"Set-Cookie": cookie})

    def _logout(self):
        drop_session(self._cookies().get(SESSION_COOKIE))
        self._send_json(200, {"ok": True},
                        {"Set-Cookie": "%s=; Path=/; Max-Age=0" % SESSION_COOKIE})

    def _session_info(self):
        user = self._current_user()
        if not user:
            return self._send_json(401, {"error": "未登录", "needLogin": True})
        cfg = auth_config()
        return self._send_json(200, {
            "ok": True, "username": user,
            "authEnabled": bool(cfg.get("enabled", True)),
            "defaultCredentials": bool(cfg.get("defaultCredentials")),
        })

    # --- 静态文件 ---
    # --- 账号管理 ---
    def _update_account(self, body_json):
        if not isinstance(body_json, dict):
            return self._send_json(400, {"error": "请求格式错误"})
        cfg = auth_config()
        old_pwd = body_json.get("oldPassword") or ""
        if not verify_password(old_pwd, cfg.get("password", "")):
            return self._send_json(400, {"error": "当前密码错误"})
        new_user = (body_json.get("username") or "").strip()
        new_pwd = body_json.get("newPassword") or ""
        if new_user and len(new_user) < 2:
            return self._send_json(400, {"error": "用户名至少 2 位"})
        if new_pwd and len(new_pwd) < 6:
            return self._send_json(400, {"error": "新密码至少 6 位"})
        if not new_user and not new_pwd:
            return self._send_json(400, {"error": "没有要修改的内容"})
        with _lock:
            # 以磁盘为准初始化，避免覆盖掉已有配置
            cfg = STORE.get("auth")
            if not isinstance(cfg, dict) or not cfg.get("password"):
                cfg = {
                    "enabled": True,
                    "username": DEFAULT_USER,
                    "password": hash_password(DEFAULT_PASS),
                    "defaultCredentials": True,
                }
                STORE["auth"] = cfg
            if new_user:
                cfg["username"] = new_user
            if new_pwd:
                cfg["password"] = hash_password(new_pwd)
                cfg["defaultCredentials"] = False
            save_store(STORE)
            result_user = cfg.get("username")
        return self._send_json(200, {
            "ok": True,
            "username": result_user,
            "passwordChanged": bool(new_pwd),
        })

    # --- 静态文件 ---

    def _serve_static(self, rel):
        rel = os.path.normpath(rel).lstrip(os.sep)
        if rel.startswith(".."):
            return self._send(403, b"forbidden")
        full = os.path.join(STATIC_DIR, rel)
        if not os.path.isfile(full):
            return self._send(404, b"not found")
        ext = os.path.splitext(full)[1].lower()
        ctypes = {
            ".html": "text/html; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".json": "application/json; charset=utf-8",
            ".svg": "image/svg+xml",
            ".png": "image/png",
            ".ico": "image/x-icon",
        }
        with open(full, "rb") as f:
            data = f.read()
        return self._send(200, data, {"Content-Type": ctypes.get(ext, "application/octet-stream")})

    # --- 管理 API ---
    def _admin(self, method, path, query, body_json, raw_body):
        sub = path[len("/__admin"):]

        if sub == "/mocks" and method == "GET":
            with _lock:
                return self._send_json(200, {"mocks": STORE.get("mocks", [])})

        if sub == "/mocks" and method == "POST":
            if not isinstance(body_json, dict):
                return self._send_json(400, {"error": "body must be a JSON object"})
            mock = normalize_mock(body_json)
            with _lock:
                mocks = STORE.setdefault("mocks", [])
                if mock["id"]:
                    for i, m in enumerate(mocks):
                        if m.get("id") == mock["id"]:
                            mocks[i] = mock
                            break
                    else:
                        mocks.append(mock)
                else:
                    mock["id"] = uuid.uuid4().hex[:12]
                    mocks.append(mock)
                save_store(STORE)
            return self._send_json(200, {"ok": True, "mock": mock})

        if sub.startswith("/mocks/") and method == "DELETE":
            mid = sub[len("/mocks/"):]
            with _lock:
                mocks = STORE.get("mocks", [])
                before = len(mocks)
                STORE["mocks"] = [m for m in mocks if m.get("id") != mid]
                save_store(STORE)
                deleted = before - len(STORE["mocks"])
            return self._send_json(200, {"ok": True, "deleted": deleted})

        if sub == "/logs" and method == "GET":
            with _lock:
                logs = list(_logs)
            return self._send_json(200, {"logs": logs[-int_or(
                (query.get("limit") or ["200"])[0], 200):]})

        if sub == "/logs" and method == "DELETE":
            with _lock:
                _logs.clear()
            return self._send_json(200, {"ok": True})

        if sub == "/export" and method == "GET":
            with _lock:
                payload = {"mocks": STORE.get("mocks", [])}
            data = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
            return self._send(200, data, {
                "Content-Type": "application/json; charset=utf-8",
                "Content-Disposition": "attachment; filename=mockforge-config.json",
            })

        if sub == "/account" and method == "POST":
            return self._update_account(body_json)

        if sub == "/import" and method == "POST":
            if not isinstance(body_json, dict) or not isinstance(body_json.get("mocks"), list):
                return self._send_json(400, {"error": "expected {\"mocks\": [...]}"})
            with _lock:
                mocks = STORE.setdefault("mocks", [])
                ids = {m.get("id") for m in mocks}
                added = 0
                for raw in body_json["mocks"]:
                    mock = normalize_mock(raw)
                    if not mock["id"] or mock["id"] in ids:
                        mock["id"] = uuid.uuid4().hex[:12]
                    ids.add(mock["id"])
                    mocks.append(mock)
                    added += 1
                save_store(STORE)
            return self._send_json(200, {"ok": True, "added": added})

        if sub == "/preview" and method == "POST":
            if not isinstance(body_json, dict):
                return self._send_json(400, {"error": "body must be a JSON object"})
            cfg = normalize_mock(body_json)
            params = {}
            raw_q = body_json.get("previewQuery") or body_json.get("query") or {}
            if isinstance(raw_q, dict):
                for k, v in raw_q.items():
                    params[k] = [v] if not isinstance(v, list) else v
            preview_body = body_json.get("previewBody")
            if isinstance(preview_body, str):
                t = preview_body.strip()
                if t:
                    try:
                        preview_body = json.loads(t)
                    except Exception:
                        preview_body = None
                else:
                    preview_body = None
            req = {"method": "GET", "path": cfg.get("path", ""), "query": params, "body": preview_body}
            try:
                if cfg.get("pagination"):
                    text, meta = render_pagination(cfg, params, preview_body)
                else:
                    text, meta = render_plain(cfg, req), None
            except Exception as e:
                return self._send_json(200, {"ok": False, "error": str(e)})
            return self._send_json(200, {"ok": True, "body": text, "meta": meta})

        return self._send_json(404, {"error": "unknown admin endpoint", "path": path})


def normalize_mock(raw):
    """校验并补默认值。"""
    m = dict(raw or {})
    m["id"] = (m.get("id") or "").strip()
    m["name"] = (m.get("name") or "").strip() or "未命名接口"
    m["path"] = (m.get("path") or "/").strip()
    if not m["path"].startswith("/"):
        m["path"] = "/" + m["path"]
    m["method"] = (m.get("method") or "ANY").upper()
    m["enabled"] = bool(m.get("enabled", True))
    m["status"] = int_or(m.get("status"), 200)
    m["pagination"] = bool(m.get("pagination", False))
    m["pageParam"] = (m.get("pageParam") or "page").strip()
    m["sizeParam"] = (m.get("sizeParam") or "pageSize").strip()
    src = (m.get("paramSource") or "both").lower()
    m["paramSource"] = src if src in ("query", "body", "both") else "both"
    m["bodyParamPath"] = (m.get("bodyParamPath") or "").strip()
    m["pageBase"] = int_or(m.get("pageBase"), 1)
    m["maxPageSize"] = int_or(m.get("maxPageSize"), 100)
    m["defaultPageSize"] = int_or(m.get("defaultPageSize"), 10)
    try:
        m["delayMs"] = max(0, int_or(m.get("delayMs"), 0))
    except Exception:
        m["delayMs"] = 0
    try:
        fr = float(m.get("failRate") or 0)
        m["failRate"] = 0.0 if fr < 0 else (1.0 if fr > 1 else fr)
    except (TypeError, ValueError):
        m["failRate"] = 0.0
    if not isinstance(m.get("headers"), dict):
        m["headers"] = {}
    return m


# --------------------------------------------------------------------------
# 入口
# --------------------------------------------------------------------------

def _cli_auth():
    """处理账号相关的命令行操作，返回 True 表示已完成并应退出。"""
    argv = sys.argv[1:]

    if "--reset-password" in argv:
        with _lock:
            STORE["auth"] = {
                "enabled": True,
                "username": DEFAULT_USER,
                "password": hash_password(DEFAULT_PASS),
                "defaultCredentials": True,
            }
            save_store(STORE)
        print("已重置账号密码：%s / %s" % (DEFAULT_USER, DEFAULT_PASS))
        print("重新启动服务后生效。")
        return True

    if "--set-password" in argv:
        i = argv.index("--set-password")
        if i + 1 >= len(argv):
            print("用法: python3 mockserver.py --set-password <新密码> [--user <用户名>]")
            return True
        new_pwd = argv[i + 1]
        if len(new_pwd) < 6:
            print("密码至少 6 位")
            return True
        new_user = None
        if "--user" in argv:
            j = argv.index("--user")
            if j + 1 < len(argv):
                new_user = argv[j + 1]

        cfg = auth_config()
        with _lock:
            cfg = STORE.setdefault("auth", {})
            cfg["password"] = hash_password(new_pwd)
            cfg["defaultCredentials"] = False
            if new_user:
                cfg["username"] = new_user
            save_store(STORE)
            final_user = cfg.get("username")
        print("已更新账号：%s / (新密码)" % final_user)
        print("重新启动服务后生效。")
        return True

    if "--show-auth" in argv:
        cfg = auth_config()
        print("用户名: %s" % cfg.get("username"))
        print("是否默认密码: %s" % ("是（建议修改）" if cfg.get("defaultCredentials") else "否"))
        print("配置文件: %s" % STORE_FILE)
        return True

    return False


def bootstrap_examples():
    """首次启动（无 mockstore.json）时自动导入 examples/ 下的示例规则。

    目的：新人 clone 下来启动后能看到有内容的界面，而不是一片空白。
    已存在 mockstore.json 时不做任何事，避免覆盖用户配置。
    """
    if os.path.exists(STORE_FILE):
        return 0
    ex_dir = os.path.join(BASE_DIR, "examples")
    if not os.path.isdir(ex_dir):
        return 0

    mocks = []
    for fname in sorted(os.listdir(ex_dir)):
        if not fname.endswith(".json"):
            continue
        path = os.path.join(ex_dir, fname)
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            mock = normalize_mock(raw)
            if not mock.get("id"):
                mock["id"] = uuid.uuid4().hex[:12]
            mocks.append(mock)
        except Exception as e:
            print("[warn] 示例文件加载失败 %s: %s" % (fname, e))

    if not mocks:
        return 0

    with _lock:
        STORE["mocks"] = mocks
        save_store(STORE)
    return len(mocks)


def main():
    if _cli_auth():
        return

    port = 9099
    host = "0.0.0.0"
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    if args:
        try:
            port = int(args[0])
        except ValueError:
            print("端口必须是数字:", args[0])
            sys.exit(1)
    if "--host" in sys.argv:
        try:
            host = sys.argv[sys.argv.index("--host") + 1]
        except IndexError:
            pass
    env_port = os.environ.get("PORT")
    if env_port and not args:
        try:
            port = int(env_port)
        except ValueError:
            pass

    if not os.path.isdir(STATIC_DIR):
        print("[warn] 未找到 static/ 目录，管理界面不可用")

    if "--empty" not in sys.argv:
        try:
            n = bootstrap_examples()
            if n:
                print("[init] 首次启动，已自动导入 %d 条示例规则（可在界面上删除）" % n)
        except Exception as e:
            print("[warn] 示例导入失败:", e)

    srv = ThreadingHTTPServer((host, port), Handler)
    srv.daemon_threads = True
    with _lock:
        count = len(STORE.get("mocks", []))
    print("=" * 58)
    print(" MockForge 已启动")
    print(" 管理界面 : http://localhost:%d/" % port)
    print(" Mock 接口 : http://localhost:%d/api/your-path" % port)
    print(" 配置文件 : %s" % STORE_FILE)
    print(" 已加载 %d 条规则" % count)
    print("=" * 58)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
        srv.shutdown()


if __name__ == "__main__":
    main()
