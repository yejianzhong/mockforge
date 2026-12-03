# MockForge

> 轻量级可配置 Mock 服务 —— 零依赖、单文件启动、浏览器里配接口。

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

要求：Python 3.7+（macOS / Linux / Windows 均可）。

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

## 已知限制

- 只做 HTTP，不处理 HTTPS（需要时在前面挂 nginx 或反向代理）
- 无鉴权，面向内网 / 本机联调，**不要直接暴露到公网**
- 请求日志仅内存保存
- 模板只支持简单变量替换，不支持条件 / 循环（分页引擎已覆盖绝大多数场景）

## License

MIT
