# MockForge

> 轻量级可配置 Mock 服务 —— 零依赖、单文件启动、浏览器里配接口。

<p align="center">
  <img src="i/c59e971f-8cae-4f0a-ac4c-2adc295ee42f.jpg" alt="MockForge 管理界面：接口列表、分页配置与请求日志" width="100%">
</p>

对方接口没开发完，你的代码却要联调？用它先把假接口跑起来：**自定义响应报文 + 自定义分页逻辑 + 失败模拟**，让前端和联调不被上游卡住。

## 为什么用它

- **零依赖**：只用 Python 3 标准库，不装 Flask / 不装 Node / 不要数据库
- **一键启动**：`python3 mockserver.py`，浏览器打开就能配
- **分页响应格式完全自定义**：你的接口怎么包裹，它就怎么返回，字段名、层级、额外元信息全由你定
- **失败与延迟模拟**：验证超时重试、异常分支——这才是联调最容易出 bug 的地方
- **配置即文件**：`mockstore.json`，可导出/导入，方便团队共享

## 快速开始

```bash
python3 mockserver.py              # 默认 0.0.0.0:9099
python3 mockserver.py 8080         # 指定端口
PORT=8080 python3 mockserver.py    # 或环境变量
python3 mockserver.py --host 127.0.0.1
```

```
管理界面 : http://localhost:9099/
Mock 接口 : http://localhost:9099/api/...
```

要求：Python 3.6+（macOS / Linux / Windows 均可）。

> 支持 **Python 3.6**（CentOS 7 自带版本），代码对 `http.server` 做了兼容处理。

首次访问管理界面时自动初始化账号：**`admin` / `mockforge`**，登录后请立即修改密码（右上角 👤）。

## 界面多语言

管理界面和登录页右上角都有 🌐 语言下拉框，支持 **中文 / English** 即时切换，选择保存在浏览器本地。

首次访问时跟随浏览器语言：中文环境默认中文，其他环境默认英文。

## 界面说明

三栏布局：

- **左**：接口列表，支持搜索，一眼看到方法 / 路径 / 是否分页 / 是否停用
- **中**：接口配置 + 实时预览（改完点「预览响应」立刻看到真实返回）
- **右**：请求日志，实时刷新，记录方法、路径、状态码、耗时、命中的规则

## 配置项

| 字段 | 说明 |
|---|---|
| `name` | 接口名称 |
| `method` | `GET` / `POST` / `PUT` / `DELETE` / `PATCH` / `ANY` |
| `path` | 路径，支持通配（见下） |
| `enabled` | 是否启用 |
| `status` | HTTP 状态码，默认 200 |
| `headers` | 自定义响应头（JSON 对象） |
| `delayMs` | 响应延迟毫秒，模拟慢接口 |
| `failRate` | 失败概率 0~1，如 `0.2` |
| `failStatus` / `failBody` | 命中失败时返回的状态码与报文 |
| `body` | 非分页模式的响应报文（JSON） |
| `pagination` | 是否启用分页引擎 |
| `pageParam` / `sizeParam` | 页码 / 每页参数名，默认 `page` / `pageSize` |
| `paramSource` | 分页参数来源：`query`（仅 URL）/ `body`（仅 Body）/ `both`（默认，都查） |
| `bodyParamPath` | Body 内参数所在路径，如 `pageInfo`；留空为顶层 |
| `pageBase` | 页码起点，`1`（默认）或 `0` |
| `maxPageSize` | 单页上限，默认 100，防 `pageSize=999999` |
| `dataSet` | 数据集：静态数组，或生成规则 |
| `wrap` | 响应包裹模板 |
| `extra` | 额外变量，注入模板 |

## 路径匹配

| 写法 | 含义 |
|---|---|
| `/api/user/list` | 精确匹配 |
| `/api/user/:id` | 单段变量，`/api/user/123` 命中 |
| `/api/user/{id}` | 同上，花括号风格 |
| `/api/user/*` | 兜底：匹配 `/api/user/a`、`/api/user/a/b/c` 全部 |
| `/api/user/#` | 剩余全部，等同于上一条 |

优先级：**精确 > 单段变量 > 通配兜底**。同优先级下 `ANY` 方法优先级低于具体方法。

## 分页引擎（核心）

分页不是返回一堆假数据，而是按"数据集 + 请求参数"动态切片。

### 1. 数据集

**生成规则**（推荐，几十上百条免手写）：

```json
{
  "gen": {
    "count": 47,
    "template": {
      "userId": "__{{n}}__",
      "userName": "用户{{n}}",
      "dept": "部门{{n}}",
      "enabled": true
    }
  }
}
```

- `__{{n}}__` 整串包裹 → **保留原始类型**（数字仍是数字，适合 id / 金额）
- `用户{{n}}` 混在文本里 → 输出字符串
- 可用变量：`{{n}}`（从 1 开始）、`{{index}}`（从 0 开始）、`{{uuid}}`、`{{date}}`、`{{datetime}}`

**静态数组**（想精确控制边界数据时用）：

```json
[
  {"orderNo": "SO2026001", "amount": 128.5, "status": "PAID"},
  {"orderNo": "SO2026002", "amount": 0, "status": "UNPAID"}
]
```

### 2. 包裹模板（响应格式完全自定义）

模板里用占位符，字段名、层级、额外字段全由你决定：

```json
{
  "success": true,
  "code": 200,
  "result": {
    "records": "{{items}}",
    "totalCount": "{{total}}",
    "current": "{{page}}",
    "size": "{{pageSize}}",
    "hasNext": "{{hasNext}}"
  }
}
```

可用变量：

| 变量 | 含义 |
|---|---|
| `{{items}}` | 当前页数据数组 |
| `{{total}}` | 总条数 |
| `{{page}}` / `{{pageNum}}` | 当前页码 |
| `{{pageSize}}` / `{{size}}` | 每页条数 |
| `{{totalPages}}` / `{{pages}}` | 总页数 |
| `{{hasNext}}` / `{{hasPrev}}` | 是否有下/上一页 |
| `{{nextPage}}` / `{{prevPage}}` | 下/上一页页码（无则 null） |
| `{{offset}}` | 起始偏移量 |
| `{{count}}` | 本页实际条数 |
| `{{uuid}}` / `{{timestamp}}` / `{{datetime}}` | 随机 id、毫秒时间戳、时间串 |

### 3. 常见格式示例

```json
// A. {code,msg,data:{list,total}}
{"code":0,"message":"ok","data":{"list":"{{items}}","total":"{{total}}"}}

// B. {success,result:{records,totalCount}}
{"success":true,"result":{"records":"{{items}}","totalCount":"{{total}}"}}

// C. 响应体本身是数组
"{{items}}"

// D. 带完整分页元信息
{"code":200,"traceId":"{{uuid}}","data":{"records":"{{items}}",
 "page":{"pageNum":"{{page}}","pageSize":"{{pageSize}}","total":"{{total}}","hasNext":"{{hasNext}}"}}}
```

界面上有这几个预设，点一下直接套用。

## 非分页接口

`body` 里同样支持变量：`{{uuid}}`、`{{timestamp}}`、`{{datetime}}`、`{{method}}`、`{{path}}`、`{{query}}`、`{{body}}`、`{{random}}`。

```json
{"code":0,"message":"创建成功","data":{"id":"{{uuid}}","acceptTime":"{{datetime}}"}}
```

## 示例配置

**首次启动会自动导入**（仅当 `mockstore.json` 不存在时），让你一打开就能看到可用规则，而不是空白界面。

> 想要干净环境：启动时加 `--empty` 参数，或删掉界面上的规则。

`examples/` 目录下可直接导入：

| 文件 | 说明 |
|---|---|
| `paged-user-list.json` | 生成 47 条用户 + `success/result/records` 分页 |
| `paged-code-data-list.json` | 静态数组 + `code/data/list` 分页 |
| `plain-success.json` | 普通 POST 成功响应，带 `{{uuid}}` |
| `error-simulation.json` | 30% 概率失败 + 200ms 延迟 |
| `catch-all.json` | `/api/ext/*` 兜底，接住未开发完成的路径 |

导入方式：界面右上角「导入」，或

```bash
curl -X POST http://localhost:9099/__admin/import \
  -H 'Content-Type: application/json' \
  -d "{\"mocks\":[$(cat examples/paged-user-list.json)]}"
```

## 管理 API

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/__admin/mocks` | 列出全部规则 |
| POST | `/__admin/mocks` | 新增 / 更新（带 `id` 为更新） |
| DELETE | `/__admin/mocks/{id}` | 删除 |
| POST | `/__admin/preview` | 预览渲染结果（不落库） |
| GET | `/__admin/logs?limit=200` | 请求日志 |
| DELETE | `/__admin/logs` | 清空日志 |
| GET | `/__admin/export` | 导出配置 |
| POST | `/__admin/import` | 导入配置 |

## 数据文件

- `mockstore.json`：规则持久化，与脚本同目录，改配置即时生效，无需重启
- 请求日志仅存内存（最近 500 条），重启清空

## 登录鉴权

- 默认启用。首次启动自动创建账号：**`admin` / `mockforge`**
- 密码用 **PBKDF2-HMAC-SHA256 + 随机盐 + 10 万次迭代**存储，不存明文
- 会话基于 Cookie，有效期 12 小时（存内存，重启需重新登录）
- **只有管理界面和 `/__admin/*` 需要登录**；`/api/...` 下的 Mock 接口不需要，客户端无需改动

登录后点右上角 👤 → 修改密码。忘记密码时用命令行：

```bash
python3 mockserver.py --show-auth                  # 查看当前账号状态
python3 mockserver.py --set-password 新密码         # 直接改密码
python3 mockserver.py --reset-password             # 重置为 admin/mockforge
```

改完需重启服务生效。

## 部署

### systemd（Linux，推荐）

```bash
sudo tee /etc/systemd/system/mockforge.service > /dev/null <<'EOF'
[Unit]
Description=MockForge Mock Server
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/MockServer
ExecStart=/usr/bin/python3 /opt/MockServer/mockserver.py 9099
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now mockforge
sudo systemctl status mockforge
```

> `ExecStart` 里的 python 路径用 `which python3` 的实际输出。CentOS 7 默认是 `/usr/bin/python3`。

常用命令：

```bash
sudo systemctl restart mockforge    # 重启
sudo systemctl stop mockforge       # 停止
sudo journalctl -u mockforge -f     # 实时日志
```

### 防火墙放行

```bash
# CentOS / RHEL
sudo firewall-cmd --permanent --add-port=9099/tcp
sudo firewall-cmd --reload

# Ubuntu / Debian
sudo ufw allow 9099/tcp
```

云服务器还要在控制台的**安全组**里放行 9099（和系统防火墙是两回事）。

### 临时后台运行

```bash
cd /data/MockServer
nohup python3 mockserver.py 9099 > mockserver.log 2>&1 &
```

> 这种方式**不会开机自启**，服务器重启后需手动再起。长期使用请配置 systemd。

### Docker

```bash
docker build -t mockforge .
docker run -d -p 9099:9099 -v $(pwd)/data:/app/data mockforge
```

## 常见问题

**Q：启动报 `Address already in use`？**
端口被占用。先查：`lsof -i:9099` 或 `ss -tlnp | grep 9099`，杀掉旧进程或换端口。

**Q：改了代码没生效？**
Python 不会热加载，**改完必须重启服务**。

**Q：登录页点登录没反应？**
检查 `/static/i18n.js` 是否可访问（应返回 200）。它被登录鉴权拦住会导致前端脚本出错。

**Q：别人访问不了，本机可以？**
防火墙或云服务器安全组没放行端口。

**Q：分页不生效，总是第 1 页？**
参数名和规则里的 `pageParam` / `sizeParam` 不一致。或参数放在了 Body 但 `paramSource` 设成了 `query`。

## 已知限制

- 只做 HTTP，不处理 HTTPS（需要时在前面挂 nginx 或反向代理）
- 密码走明文 HTTP 传输，适合内网，**不要直接暴露到公网**
- 请求日志仅内存保存
- 模板只支持简单变量替换，不支持条件 / 循环（分页引擎已覆盖绝大多数场景）

## License

MIT
