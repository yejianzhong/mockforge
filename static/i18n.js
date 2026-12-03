/* MockForge i18n — 中英文语言包与切换逻辑 */
(function () {
  "use strict";

  const I18N = {
    zh: {
      // ---------- 通用 ----------
      "app.title": "MockForge · Mock 接口管理",
      "app.sub": "Mock 接口服务",

      // ---------- 顶栏 ----------
      "top.help": "使用说明",
      "top.new": "新建接口",
      "top.import": "导入",
      "top.export": "导出",
      "top.lang": "English",

      // ---------- 用户菜单 ----------
      "user.current": "当前账号",
      "user.changePwd": "修改密码",
      "user.logout": "退出登录",

      // ---------- 列表 ----------
      "list.title": "接口列表",
      "list.search": "搜索名称或路径…",
      "list.empty": "暂无接口",
      "list.badge.paged": "分页",

      // ---------- 空状态 ----------
      "empty.hint": "选择左侧接口进行编辑，或新建一个 Mock 接口",

      // ---------- 编辑表单 ----------
      "form.name": "名称",
      "form.name.ph": "用户列表查询",
      "form.enabled": "启用",
      "form.enabled.on": "启用",
      "form.enabled.off": "停用",
      "form.method": "方法",
      "form.method.any": "ANY（任意）",
      "form.path": "路径",
      "form.path.ph": "/api/user/list",
      "form.path.hint": "支持精确路径 <code>/api/user/list</code>、单段变量 <code>/api/user/:id</code>、多段通配 <code>/api/user/*</code>、剩余全部 <code>/api/user/#</code>",
      "form.status": "状态码",
      "form.delay": "延迟 (ms)",
      "form.failRate": "失败概率 (0~1)",
      "form.failStatus": "失败时状态码",
      "form.failBody": "失败响应体 (JSON)",
      "paging.failBody": "失败响应体",
      "form.failBody.ph": "{\"code\":500,\"message\":\"服务异常\"}",
      "form.headers": "响应头（自定义）",
      "form.headers.ph": "{\"X-Trace-Id\":\"abc\",\"Content-Type\":\"application/json\"}",
      "form.headers.hint": "JSON 对象；留空使用默认 <code>application/json</code>",

      // ---------- 分页开关 ----------
      "paging.toggle": "启用分页引擎",
      "toast.saveFailed": "修改失败",
      "toast.invalidJson": "{label} 不是合法 JSON",


      // ---------- 分页配置 ----------
      "paging.pageParam": "页码参数名",
      "paging.sizeParam": "每页参数名",
      "paging.pageBase": "页码起始",
      "paging.pageBase.1": "从 1 开始",
      "paging.pageBase.0": "从 0 开始",
      "paging.maxPageSize": "单页上限",
      "paging.source": "分页参数来源",
      "paging.source.both": "URL 和 Body 都查（默认）",
      "paging.source.query": "仅 URL 参数",
      "paging.source.body": "仅 Body",
      "paging.bodyPath": "Body 内参数路径（可选）",
      "paging.bodyPath.ph": "如 pageInfo，留空为顶层",
      "paging.source.hint": "“URL 和 Body 都查”时先看 URL query，取不到再看 JSON body。Body 路径用于嵌套写法，如 <code>{\"pageInfo\":{\"pageNum\":1}}</code> 填 <code>pageInfo</code>。",
      "paging.dataSet": "数据集（可填数组，或用 {\"gen\":{\"count\":N,\"template\":{...}}} 批量生成）",
      "paging.dataSet.hint": "生成规则里字段值写 <code>\"__{{n}}__\"</code> 会保留数字类型；写 <code>\"用户{{n}}\"</code> 输出字符串。<code>{{n}}</code> 从 1 开始，<code>{{index}}</code> 从 0 开始，另可用 <code>{{uuid}}</code>。",
      "paging.wrap": "响应包裹模板（响应格式完全自定义）",
      "paging.wrap.hint": "可用变量：<code>{{items}}</code> <code>{{total}}</code> <code>{{page}}</code> <code>{{pageSize}}</code> <code>{{totalPages}}</code> <code>{{hasNext}}</code> <code>{{hasPrev}}</code> <code>{{nextPage}}</code> <code>{{prevPage}}</code> <code>{{offset}}</code> <code>{{count}}</code> <code>{{uuid}}</code> <code>{{timestamp}}</code> — 字段名、层级、是否加额外字段全由你决定。",
      "paging.preset": "预设：",
      "paging.preset.a": "{code,data:{list,total}}",
      "paging.preset.b": "{success,result:{records,totalCount}}",
      "paging.preset.c": "扁平数组",
      "paging.preset.d": "含分页元信息",
      "paging.preset.e": "嵌套双层",
      "paging.extra": "额外变量（可选，JSON，注入到模板）",
      "paging.extra.ph": "{\"env\":\"mock\"}",

      // ---------- 普通响应 ----------
      "plain.body": "响应报文",
      "plain.body.ph": "{\"code\":0,\"message\":\"ok\",\"data\":{}}",
      "plain.hint": "可用变量：<code>{{uuid}}</code> <code>{{timestamp}}</code> <code>{{datetime}}</code> <code>{{method}}</code> <code>{{path}}</code> <code>{{query}}</code> <code>{{body}}</code> <code>{{random}}</code>",

      // ---------- 预览 ----------
      "preview.query": "预览请求参数（query，如 page=2&pageSize=10）",
      "preview.body": "请求体 (JSON，可选)",
      "preview.btn": "预览响应",
      "preview.title": "预览结果",
      "preview.fail": "渲染失败：",

      // ---------- 操作 ----------
      "action.delete": "删除",
      "action.save": "保存",
      "action.cancel": "取消",

      // ---------- 日志 ----------
      "log.title": "请求日志",
      "log.auto": "自动",
      "log.clear": "清空",
      "log.note.noMatch": "无匹配规则",

      // ---------- 修改密码弹窗 ----------
      "pwd.title": "修改账号密码",
      "pwd.old": "当前密码",
      "pwd.newUser": "新账号（留空不改）",
      "pwd.newPwd": "新密码（留空不改，至少 6 位）",
      "pwd.newPwd2": "确认新密码",

      // ---------- 提示 ----------
      "toast.saved": "已保存",
      "toast.deleted": "已删除",
      "toast.imported": "已导入 {n} 条",
      "toast.importFail": "导入失败：{msg}",
      "toast.loadFail": "加载失败：{msg}",
      "toast.pwdChanged": "密码已修改，下次登录请用新密码",
      "toast.userChanged": "账号已修改",
      "toast.needOldPwd": "请输入当前密码",
      "toast.pwdMismatch": "两次输入的新密码不一致",
      "toast.nothingToChange": "没有要修改的内容",
      "toast.saveFirst": "请先保存该接口",
      "toast.confirmDelete": "确认删除该接口？",

      // ---------- 预览元信息 ----------
      "meta.page": "page",
      "meta.size": "size",
      "meta.total": "total",
      "meta.returned": "返回",
      "meta.returnedUnit": "条",

      // ---------- 登录页 ----------
      "login.sub": "Mock 接口管理平台",
      "login.username": "账号",
      "login.password": "密码",
      "login.btn": "登 录",
      "login.btn.loading": "登录中…",
      "login.warn": "当前使用默认账号密码，建议登录后立即在右上角「修改密码」中更换。",
      "login.hint": "首次使用默认账号：",
      "login.fail": "登录失败",
      "login.error.credentials": "用户名或密码错误",
      "login.error.notLoggedIn": "未登录或会话已过期"
    },

    en: {
      // ---------- common ----------
      "app.title": "MockForge · Mock Server",
      "app.sub": "Mock API Server",

      // ---------- topbar ----------
      "top.help": "Help",
      "top.new": "New Mock",
      "top.import": "Import",
      "top.export": "Export",
      "top.lang": "中文",

      // ---------- user menu ----------
      "user.current": "Signed in as",
      "user.changePwd": "Change password",
      "user.logout": "Sign out",

      // ---------- list ----------
      "list.title": "Mocks",
      "list.search": "Search by name or path…",
      "list.empty": "No mocks yet",
      "list.badge.paged": "paged",

      // ---------- empty state ----------
      "empty.hint": "Select a mock on the left to edit, or create a new one",

      // ---------- form ----------
      "form.name": "Name",
      "form.name.ph": "User list query",
      "form.enabled": "Enabled",
      "form.enabled.on": "Enabled",
      "form.enabled.off": "Disabled",
      "form.method": "Method",
      "form.method.any": "ANY",
      "form.path": "Path",
      "form.path.ph": "/api/user/list",
      "form.path.hint": "Supports exact <code>/api/user/list</code>, single segment <code>/api/user/:id</code>, catch-all <code>/api/user/*</code>, remainder <code>/api/user/#</code>",
      "form.status": "Status",
      "form.delay": "Delay (ms)",
      "form.failRate": "Failure rate (0–1)",
      "form.failStatus": "Failure status",
      "form.failBody": "Failure body (JSON)",
      "paging.failBody": "Failure body",
      "form.failBody.ph": "{\"code\":500,\"message\":\"Service unavailable\"}",
      "form.headers": "Custom headers",
      "form.headers.ph": "{\"X-Trace-Id\":\"abc\",\"Content-Type\":\"application/json\"}",
      "form.headers.hint": "JSON object; leave empty to use <code>application/json</code>",

      // ---------- pagination toggle ----------
      "paging.toggle": "Enable pagination engine",
      "toast.saveFailed": "Update failed",
      "toast.invalidJson": "{label} is not valid JSON",


      // ---------- pagination config ----------
      "paging.pageParam": "Page param name",
      "paging.sizeParam": "Size param name",
      "paging.pageBase": "First page",
      "paging.pageBase.1": "Starts at 1",
      "paging.pageBase.0": "Starts at 0",
      "paging.maxPageSize": "Max page size",
      "paging.source": "Param source",
      "paging.source.both": "Query and body (default)",
      "paging.source.query": "Query only",
      "paging.source.body": "Body only",
      "paging.bodyPath": "Body param path (optional)",
      "paging.bodyPath.ph": "e.g. pageInfo, empty for top level",
      "paging.source.hint": "\"Query and body\" checks the URL query first, then the JSON body. For nested params like <code>{\"pageInfo\":{\"pageNum\":1}}</code> put <code>pageInfo</code> here.",
      "paging.dataSet": "Dataset (an array, or {\"gen\":{\"count\":N,\"template\":{...}}} to generate)",
      "paging.dataSet.hint": "In generation templates, <code>\"__{{n}}__\"</code> keeps the numeric type, while <code>\"User{{n}}\"</code> produces a string. <code>{{n}}</code> is 1-based, <code>{{index}}</code> is 0-based; <code>{{uuid}}</code> is also available.",
      "paging.wrap": "Response wrapper (format is entirely yours)",
      "paging.wrap.hint": "Available: <code>{{items}}</code> <code>{{total}}</code> <code>{{page}}</code> <code>{{pageSize}}</code> <code>{{totalPages}}</code> <code>{{hasNext}}</code> <code>{{hasPrev}}</code> <code>{{nextPage}}</code> <code>{{prevPage}}</code> <code>{{offset}}</code> <code>{{count}}</code> <code>{{uuid}}</code> <code>{{timestamp}}</code> — field names, nesting and extra fields are up to you.",
      "paging.preset": "Presets:",
      "paging.preset.a": "{code,data:{list,total}}",
      "paging.preset.b": "{success,result:{records,totalCount}}",
      "paging.preset.c": "Bare array",
      "paging.preset.d": "With page metadata",
      "paging.preset.e": "Nested wrapper",
      "paging.extra": "Extra variables (optional JSON, injected into the template)",
      "paging.extra.ph": "{\"env\":\"mock\"}",

      // ---------- plain ----------
      "plain.body": "Response body",
      "plain.body.ph": "{\"code\":0,\"message\":\"ok\",\"data\":{}}",
      "plain.hint": "Available: <code>{{uuid}}</code> <code>{{timestamp}}</code> <code>{{datetime}}</code> <code>{{method}}</code> <code>{{path}}</code> <code>{{query}}</code> <code>{{body}}</code> <code>{{random}}</code>",

      // ---------- preview ----------
      "preview.query": "Query (e.g. page=2&pageSize=10)",
      "preview.body": "Request body (JSON, optional)",
      "preview.btn": "Preview response",
      "preview.title": "Preview",
      "preview.fail": "Render failed: ",

      // ---------- actions ----------
      "action.delete": "Delete",
      "action.save": "Save",
      "action.cancel": "Cancel",

      // ---------- logs ----------
      "log.title": "Request log",
      "log.auto": "Auto",
      "log.clear": "Clear",
      "log.note.noMatch": "no rule matched",

      // ---------- password modal ----------
      "pwd.title": "Change credentials",
      "pwd.old": "Current password",
      "pwd.newUser": "New username (leave empty to keep)",
      "pwd.newPwd": "New password (leave empty to keep, min 6)",
      "pwd.newPwd2": "Confirm new password",

      // ---------- toasts ----------
      "toast.saved": "Saved",
      "toast.deleted": "Deleted",
      "toast.imported": "Imported {n} mock(s)",
      "toast.importFail": "Import failed: {msg}",
      "toast.loadFail": "Load failed: {msg}",
      "toast.pwdChanged": "Password updated — use the new one on next sign-in",
      "toast.userChanged": "Username updated",
      "toast.needOldPwd": "Please enter the current password",
      "toast.pwdMismatch": "The two new passwords do not match",
      "toast.nothingToChange": "Nothing to change",
      "toast.saveFirst": "Save this mock first",
      "toast.confirmDelete": "Delete this mock?",

      // ---------- preview meta ----------
      "meta.page": "page",
      "meta.size": "size",
      "meta.total": "total",
      "meta.returned": "returned",
      "meta.returnedUnit": "",

      // ---------- login ----------
      "login.sub": "Mock API Management",
      "login.username": "Username",
      "login.password": "Password",
      "login.btn": "Sign in",
      "login.btn.loading": "Signing in…",
      "login.warn": "You are using the default credentials. Change them right after signing in via the user menu.",
      "login.hint": "Default account:",
      "login.fail": "Sign-in failed",
      "login.error.credentials": "Incorrect username or password",
      "login.error.notLoggedIn": "Not signed in or session expired"
    }
  };

  const LANG_KEY = "mockforge.lang";

  function currentLang() {
    const saved = localStorage.getItem(LANG_KEY);
    if (saved === "zh" || saved === "en") return saved;
    // 跟随浏览器语言，中文环境默认中文
    const nav = (navigator.language || "en").toLowerCase();
    return nav.indexOf("zh") === 0 ? "zh" : "en";
  }

  function t(key, vars) {
    const lang = currentLang();
    let s = (I18N[lang] && I18N[lang][key]) || (I18N.zh[key] || key);
    if (vars) {
      Object.keys(vars).forEach(k => {
        s = s.replace(new RegExp("\\{" + k + "\\}", "g"), vars[k]);
      });
    }
    return s;
  }

  function apply(root) {
    const scope = root || document;
    // textContent
    scope.querySelectorAll("[data-i18n]").forEach(el => {
      const key = el.getAttribute("data-i18n");
      const val = t(key);
      if (el.hasAttribute("data-i18n-html")) el.innerHTML = val;
      else el.textContent = val;
    });
    // placeholder
    scope.querySelectorAll("[data-i18n-ph]").forEach(el => {
      el.setAttribute("placeholder", t(el.getAttribute("data-i18n-ph")));
    });
    // title
    scope.querySelectorAll("[data-i18n-title]").forEach(el => {
      el.setAttribute("title", t(el.getAttribute("data-i18n-title")));
    });
    // 页面标题
    const titleEl = document.querySelector("title[data-i18n]");
    if (titleEl) document.title = t(titleEl.getAttribute("data-i18n"));

    document.documentElement.lang = currentLang() === "zh" ? "zh-CN" : "en";
  }

  function setLang(lang) {
    localStorage.setItem(LANG_KEY, lang);
    apply();
    document.dispatchEvent(new CustomEvent("i18n:changed", { detail: { lang: lang } }));
  }

  function toggle() {
    setLang(currentLang() === "zh" ? "en" : "zh");
    return currentLang();
  }

  window.I18N = { t, apply, setLang, toggle, currentLang, I18N };

  // 尽早应用，避免闪烁
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => apply());
  } else {
    apply();
  }
})();
