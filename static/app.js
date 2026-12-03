/* MockForge 前端逻辑 */
(function () {
  "use strict";

  const API = "/__admin";
  const t = (k, v) => window.I18N ? window.I18N.t(k, v) : k;
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));

  let mocks = [];
  let currentId = null;
  let logTimer = null;

  // ---------- 通用 ----------
  async function api(method, path, body) {
    const opt = { method, headers: { "Content-Type": "application/json" } };
    if (body !== undefined) opt.body = JSON.stringify(body);
    const res = await fetch(API + path, opt);
    const text = await res.text();
    let data = null;
    try { data = text ? JSON.parse(text) : null; } catch (e) { data = { raw: text }; }
    if (!res.ok) throw new Error((data && (data.error || data.detail)) || res.statusText);
    return data;
  }

  let toastTimer = null;
  function toast(msg, isErr) {
    const el = $("#toast");
    el.textContent = msg;
    el.className = "toast show" + (isErr ? " err" : "");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.className = "toast"; }, 2200);
  }

  function pretty(obj) {
    if (obj === undefined || obj === null || obj === "") return "";
    if (typeof obj === "string") return obj;
    try { return JSON.stringify(obj, null, 2); } catch (e) { return String(obj); }
  }

  function shortStatus(s) { return Math.round(Number(s) / 100) * 100; }

  // ---------- 预设 ----------
  const PRESETS = {
    a: {
      code: 0, message: "ok",
      data: { list: "{{items}}", total: "{{total}}" }
    },
    b: {
      success: true, code: 200, message: "success",
      result: { records: "{{items}}", totalCount: "{{total}}", current: "{{page}}", size: "{{pageSize}}" }
    },
    c: "{{items}}",
    d: {
      code: 200, message: "ok", traceId: "{{uuid}}",
      data: {
        records: "{{items}}",
        page: { pageNum: "{{page}}", pageSize: "{{pageSize}}", total: "{{total}}",
                pages: "{{totalPages}}", hasNext: "{{hasNext}}", hasPrev: "{{hasPrev}}" }
      }
    },
    e: {
      code: 0,
      payload: {
        meta: { requestId: "{{uuid}}", generatedAt: "{{timestamp}}" },
        body: { rows: "{{items}}", rowCount: "{{count}}", total: "{{total}}" }
      }
    }
  };

  // ---------- 列表 ----------
  function renderList() {
    const kw = ($("#search").value || "").trim().toLowerCase();
    const list = mocks.filter(m =>
      !kw || (m.name || "").toLowerCase().includes(kw) ||
      (m.path || "").toLowerCase().includes(kw));
    $("#mockCount").textContent = mocks.length;
    const box = $("#mockList");
    box.innerHTML = "";
    if (!list.length) {
      box.innerHTML = '<div class="m2" style="padding:16px;text-align:center"></div>';
      box.firstChild.textContent = t("list.empty");
      return;
    }
    list.forEach(m => {
      const div = document.createElement("div");
      div.className = "mock-item" + (m.id === currentId ? " active" : "") + (m.enabled === false ? " disabled" : "");
      div.innerHTML =
        '<div class="m1"><span class="method ' + (m.method || "ANY") + '">' + (m.method || "ANY") + '</span>' +
        '<span class="path"></span>' + (m.pagination ? '<span class="tag">' + t("list.badge.paged") + '</span>' : "") + '</div>' +
        '<div class="m2"></div>';
      $(".path", div).textContent = m.path || "";
      $(".m2", div).textContent = m.name || "";
      div.onclick = () => selectMock(m.id);
      box.appendChild(div);
    });
  }

  async function loadMocks() {
    const data = await api("GET", "/mocks");
    mocks = data.mocks || [];
    renderList();
  }

  // ---------- 编辑 ----------
  function selectMock(id) {
    currentId = id;
    const m = mocks.find(x => x.id === id);
    renderList();
    if (!m) { $("#editor").hidden = true; $("#emptyState").hidden = false; return; }
    fillForm(m);
    $("#emptyState").hidden = true;
    $("#editor").hidden = false;
    $("#previewBox").hidden = true;
  }

  function fillForm(m) {
    const f = $("#editor");
    f.name.value = m.name || "";
    f.enabled.value = m.enabled === false ? "false" : "true";
    f.method.value = m.method || "ANY";
    f.path.value = m.path || "";
    f.status.value = m.status == null ? 200 : m.status;
    f.delayMs.value = m.delayMs || 0;
    f.failRate.value = m.failRate || 0;
    f.failStatus.value = m.failStatus == null ? 500 : m.failStatus;
    f.failBody.value = m.failBody ? pretty(m.failBody) : "";
    f.headers.value = m.headers && Object.keys(m.headers).length ? pretty(m.headers) : "";

    const paged = !!m.pagination;
    $("#paginationToggle").checked = paged;
    togglePaging(paged);

    f.pageParam.value = m.pageParam || "page";
    f.sizeParam.value = m.sizeParam || "pageSize";
    f.paramSource.value = m.paramSource || "both";
    f.bodyParamPath.value = m.bodyParamPath || "";
    f.pageBase.value = m.pageBase === 0 ? "0" : "1";
    f.maxPageSize.value = m.maxPageSize || 100;
    f.dataSet.value = m.dataSet ? pretty(m.dataSet) : pretty({
      gen: { count: 47, template: { id: "__{{n}}__", name: "测试用户{{n}}", age: "__{{n}}__", status: "ENABLED" } }
    });
    f.wrap.value = m.wrap ? pretty(m.wrap) : pretty(PRESETS.a);
    f.extra.value = m.extra ? pretty(m.extra) : "";
    f.body.value = m.body !== undefined && m.body !== null ? pretty(m.body) : pretty({ code: 0, message: "ok", data: {} });
  }

  function togglePaging(on) {
    $("#pagingBox").hidden = !on;
    $("#plainBox").hidden = on;
  }

  function parseJsonField(el, label, silent) {
    const v = (el.value || "").trim();
    if (!v) return undefined;
    try {
      return JSON.parse(v);
    } catch (e) {
      if (!silent) throw new Error(t("toast.invalidJson", { label: label }) + ": " + e.message);
      return undefined;
    }
  }

  function collectForm() {
    const f = $("#editor");
    const paged = $("#paginationToggle").checked;
    const obj = {
      id: currentId || "",
      name: f.name.value.trim(),
      enabled: f.enabled.value === "true",
      method: f.method.value,
      path: f.path.value.trim(),
      status: Number(f.status.value) || 200,
      delayMs: Number(f.delayMs.value) || 0,
      failRate: Number(f.failRate.value) || 0,
      failStatus: Number(f.failStatus.value) || 500,
      failBody: parseJsonField(f.failBody, t("paging.failBody")),
      headers: parseJsonField(f.headers, t("form.headers")) || {},
      pagination: paged
    };
    if (paged) {
      obj.pageParam = f.pageParam.value.trim() || "page";
      obj.sizeParam = f.sizeParam.value.trim() || "pageSize";
      obj.paramSource = f.paramSource.value;
      obj.bodyParamPath = f.bodyParamPath.value.trim();
      obj.pageBase = Number(f.pageBase.value);
      obj.maxPageSize = Number(f.maxPageSize.value) || 100;
      obj.dataSet = parseJsonField(f.dataSet, t("paging.dataSet"));
      obj.wrap = parseJsonField(f.wrap, t("paging.wrap"));
      obj.extra = parseJsonField(f.extra, t("paging.extra"));
    } else {
      obj.body = parseJsonField(f.body, t("plain.body"));
    }
    return obj;
  }

  // ---------- 预览 ----------
  async function doPreview() {
    try {
      const cfg = collectForm();
      const q = {};
      ($("#previewQuery").value || "").split("&").forEach(pair => {
        if (!pair) return;
        const i = pair.indexOf("=");
        const k = i < 0 ? pair : pair.slice(0, i);
        const v = i < 0 ? "" : decodeURIComponent(pair.slice(i + 1));
        if (k) q[k] = v;
      });
      cfg.previewQuery = q;
      cfg.previewBody = ($("#previewBody").value || "").trim();
      const res = await api("POST", "/preview", cfg);
      $("#previewBox").hidden = false;
      if (!res.ok) {
        $("#previewBody").textContent = t("preview.fail") + res.error;
        $("#previewMeta").textContent = "";
        return;
      }
      $("#previewBody").textContent = res.body;
      $("#previewMeta").textContent = res.meta
        ? ("page " + res.meta.page + " / size " + res.meta.pageSize +
           " / " + t("meta.total") + " " + res.meta.total + " / " + t("meta.returned") + " " + res.meta.returned + (t("meta.returnedUnit") ? " " + t("meta.returnedUnit") : ""))
        : "";
    } catch (e) {
      toast(e.message, true);
    }
  }

  // ---------- 日志 ----------
  function renderLogs(logs) {
    const box = $("#logList");
    box.innerHTML = "";
    logs.slice().reverse().forEach(l => {
      const d = document.createElement("div");
      d.className = "log-item";
      const sc = "s" + shortStatus(l.status);
      d.innerHTML =
        '<span class="log-time"></span>' +
        '<span class="log-status ' + sc + '"></span>' +
        '<span class="log-method"></span>' +
        '<span class="log-path"></span>' +
        '<div class="log-note"></div>';
      $(".log-time", d).textContent = (l.time || "").slice(11);
      $(".log-status", d).textContent = l.status;
      $(".log-method", d).textContent = l.method;
      $(".log-path", d).textContent = l.path + (l.query ? "?" + l.query : "");
      $(".log-note", d).textContent = (l.matched ? "✓ " + l.matched + " " : "") +
        (l.ms + "ms") + (l.note ? " · " + l.note : "");
      box.appendChild(d);
    });
  }

  async function loadLogs() {
    try {
      const data = await api("GET", "/logs?limit=200");
      renderLogs(data.logs || []);
    } catch (e) { /* 静默 */ }
  }

  function startLogPolling() {
    if (logTimer) clearInterval(logTimer);
    logTimer = setInterval(() => {
      if ($("#autoLog").checked) loadLogs();
    }, 2000);
  }

  // ---------- 事件绑定 ----------
  function bind() {
    $("#btnHelp").onclick = () => {
      window.open("/static/help.html", "mockforge_help",
        "width=980,height=820,scrollbars=yes");
    };

    $("#search").addEventListener("input", renderList);

    $("#btnNew").onclick = () => {
      currentId = null;
      fillForm({
        name: "", method: "GET", path: "/api/new", status: 200, enabled: true,
        pagination: false, body: { code: 0, message: "ok", data: {} }
      });
      $("#emptyState").hidden = true;
      $("#editor").hidden = false;
      $("#previewBox").hidden = true;
      $("#editor").name.focus();
    };

    $("#paginationToggle").onchange = e => togglePaging(e.target.checked);

    $("#btnPreview").onclick = doPreview;

    $("#editor").onsubmit = async e => {
      e.preventDefault();
      try {
        const cfg = collectForm();
        await api("POST", "/mocks", cfg);
        await loadMocks();
        const saved = mocks.find(m => m.path === cfg.path && m.method === cfg.method);
        if (saved) selectMock(saved.id);
        toast(t("toast.saved"));
      } catch (err) {
        toast(err.message, true);
      }
    };

    $("#btnDelete").onclick = async () => {
      if (!currentId) { toast(t("toast.saveFirst"), true); return; }
      if (!confirm(t("toast.confirmDelete"))) return;
      try {
        await api("DELETE", "/mocks/" + currentId);
        currentId = null;
        $("#editor").hidden = true;
        $("#emptyState").hidden = false;
        await loadMocks();
        toast(t("toast.deleted"));
      } catch (err) { toast(err.message, true); }
    };

    $$(".chip[data-preset]").forEach(chip => {
      chip.onclick = () => {
        const p = PRESETS[chip.dataset.preset];
        if (p) $("#editor").wrap.value = pretty(p);
      };
    });

    $("#btnExport").onclick = () => { window.location.href = API + "/export"; };

    $("#btnImport").onclick = () => $("#fileImport").click();
    $("#fileImport").onchange = async e => {
      const file = e.target.files[0];
      if (!file) return;
      try {
        const text = await file.text();
        const data = JSON.parse(text);
        const res = await api("POST", "/import", data);
        await loadMocks();
        toast(t("toast.imported", { n: res.added || 0 }));
      } catch (err) {
        toast(t("toast.importFail", { msg: err.message }), true);
      }
      e.target.value = "";
    };

    $("#btnClearLog").onclick = async () => {
      await api("DELETE", "/logs");
      renderLogs([]);
    };
  }

  // ---------- 账号 ----------
  let currentUser = null;

  async function loadSession() {
    try {
      const res = await fetch("/__admin/session", { credentials: "same-origin" });
      if (res.status === 401) { location.replace("/login"); return false; }
      const d = await res.json();
      currentUser = d;
      $("#userName").textContent = d.username || t("user.current");
      $("#ddUser").textContent = t("user.current") + ": " + (d.username || "");
      return true;
    } catch (e) {
      location.replace("/login");
      return false;
    }
  }

  function bindLangSwitch() {
    const sel = $("#langSelect");
    const sync = () => {
      if (!sel) return;
      sel.value = window.I18N.currentLang();
    };
    sync();
    if (sel) {
      sel.onchange = () => window.I18N.setLang(sel.value);
    }
    document.addEventListener("i18n:changed", () => {
      sync();
      renderList();
      if (currentId) {
        const m = mocks.find(x => x.id === currentId);
        if (m) fillForm(m);
      }
      if (!$("#previewBox").hidden) doPreview();
    });
  }

  function bindUserMenu() {
    const dd = $("#userDropdown");
    $("#btnUser").onclick = e => {
      e.stopPropagation();
      dd.hidden = !dd.hidden;
    };
    document.addEventListener("click", ev => {
      if (!dd.hidden && !dd.contains(ev.target)) dd.hidden = true;
    });
    $$(".dd-item", dd).forEach(btn => {
      btn.onclick = () => {
        dd.hidden = true;
        if (btn.dataset.act === "pwd") openPwdModal();
        else if (btn.dataset.act === "logout") doLogout();
      };
    });
  }

  async function doLogout() {
    try {
      await fetch("/__admin/logout", { method: "POST", credentials: "same-origin" });
    } catch (e) { /* 忽略 */ }
    location.replace("/login");
  }

  function openPwdModal() {
    $("#pwdErr").className = "m-err";
    $("#pwdOld").value = "";
    $("#pwdUser").value = (currentUser && currentUser.defaultCredentials) ? "" : (currentUser ? currentUser.username : "");
    $("#pwdNew").value = "";
    $("#pwdNew2").value = "";
    $("#pwdModal").hidden = false;
    $("#pwdOld").focus();
  }

  function closePwdModal() { $("#pwdModal").hidden = true; }

  async function savePwd() {
    const oldPwd = $("#pwdOld").value;
    const newUser = $("#pwdUser").value.trim();
    const newPwd = $("#pwdNew").value;
    const newPwd2 = $("#pwdNew2").value;
    const errBox = $("#pwdErr");
    errBox.className = "m-err";

    if (!oldPwd) { errBox.textContent = t("toast.needOldPwd"); errBox.classList.add("show"); return; }
    if (newPwd && newPwd !== newPwd2) {
      errBox.textContent = t("toast.pwdMismatch"); errBox.classList.add("show"); return;
    }
    if (!newUser && !newPwd) {
      errBox.textContent = t("toast.nothingToChange"); errBox.classList.add("show"); return;
    }
    try {
      const res = await fetch("/__admin/account", {
        method: "POST", credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ oldPassword: oldPwd, username: newUser, newPassword: newPwd })
      });
      const d = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(d.error || t("toast.saveFailed"));
      if (currentUser) { currentUser.username = d.username; currentUser.defaultCredentials = false; }
      $("#userName").textContent = d.username || t("user.current");
      $("#ddUser").textContent = t("user.current") + ": " + (d.username || "");
      closePwdModal();
      toast(d.passwordChanged ? t("toast.pwdChanged") : t("toast.userChanged"));
    } catch (ex) {
      errBox.textContent = ex.message || t("toast.saveFailed");
      errBox.classList.add("show");
    }
  }

  function bindPwdModal() {
    $("#pwdClose").onclick = closePwdModal;
    $("#pwdCancel").onclick = closePwdModal;
    $("#pwdSave").onclick = savePwd;
    $("#pwdModal").addEventListener("click", e => {
      if (e.target.id === "pwdModal") closePwdModal();
    });
    document.addEventListener("keydown", e => {
      if (e.key === "Escape" && !$("#pwdModal").hidden) closePwdModal();
    });
  }

  // ---------- 启动 ----------
  async function init() {
    $("#baseBadge").textContent = location.origin;
    const ok = await loadSession();
    if (!ok) return;
    bind();
    bindUserMenu();
    bindLangSwitch();
    bindPwdModal();
    try {
      await loadMocks();
      if (mocks.length) selectMock(mocks[0].id);
    } catch (e) {
      toast(t("toast.loadFail", { msg: e.message }), true);
    }
    loadLogs();
    startLogPolling();
  }

  document.addEventListener("DOMContentLoaded", init);
})();
