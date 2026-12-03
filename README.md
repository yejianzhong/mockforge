# MockForge

> A lightweight, configurable mock server — zero dependencies, single-file startup, configured in the browser.

<p align="center">
  <img src="i/013d89e6-f204-477d-9c2f-efd14fde7247.jpg" alt="MockForge admin UI: mock list, paging configuration and live request log" width="100%">
</p>

Your upstream API isn't ready, but your code needs integration testing? Spin up a fake endpoint first: **custom response bodies + custom pagination logic + failure simulation**, so neither frontend nor backend integration gets blocked by the other side.

**English** | [中文说明](README.zh-CN.md)

## Why MockForge

- **Zero dependencies** — Python 3 standard library only. No Flask, no Node, no database.
- **One command to start** — `python3 mockserver.py`, then configure in your browser.
- **Fully customizable pagination** — however your API wraps its response, that's what it returns. Field names, nesting depth, extra metadata: all yours.
- **Failure & latency simulation** — test your timeout/retry and error branches. This is where integration bugs actually hide.
- **Config is a file** — `mockstore.json`, exportable and importable, easy to share with your team.

## Quick Start

```bash
python3 mockserver.py              # defaults to 0.0.0.0:9099
python3 mockserver.py 8080         # custom port
PORT=8080 python3 mockserver.py    # or via environment variable
python3 mockserver.py --host 127.0.0.1
```

```
Admin UI   : http://localhost:9099/
Mock API   : http://localhost:9099/api/...
```

Requirements: Python 3.6+ (macOS / Linux / Windows).

On first launch a default account is created: `admin` / `mockforge` — **change it immediately** after logging in (click the 👤 menu in the top right).

## The UI

Three columns:

- **Left** — mock list with search; shows method, path, whether pagination is on, whether disabled.
- **Center** — mock configuration plus live preview. Hit "Preview response" to see the real output before saving.
- **Right** — request log, auto-refreshing. Method, path, status, latency and which rule matched.

A built-in help document is available via the `? 使用说明` button in the toolbar (Chinese).

## Configuration Fields

| Field | Description |
|---|---|
| `name` | Display name |
| `method` | `GET` / `POST` / `PUT` / `DELETE` / `PATCH` / `ANY` |
| `path` | Path, wildcards supported (see below) |
| `enabled` | Whether the rule is active |
| `status` | HTTP status code, default 200 |
| `headers` | Custom response headers (JSON object) |
| `delayMs` | Artificial latency in ms — simulate a slow upstream |
| `failRate` | Failure probability, 0–1 (e.g. `0.2`) |
| `failStatus` / `failBody` | Status code and body returned when the failure fires |
| `body` | Response body for non-paginated mocks (JSON) |
| `pagination` | Enable the pagination engine |
| `pageParam` / `sizeParam` | Page and page-size parameter names, default `page` / `pageSize` |
| `paramSource` | Where to read paging params: `query`, `body`, or `both` (default) |
| `bodyParamPath` | Path inside the JSON body holding the params, e.g. `pageInfo` |
| `pageBase` | First page number: `1` (default) or `0` |
| `maxPageSize` | Upper bound per page, default 100 — protects against `pageSize=999999` |
| `dataSet` | Dataset: a static array, or a generation rule |
| `wrap` | Response wrapper template |
| `extra` | Extra variables injected into the template |

## Path Matching

| Pattern | Meaning |
|---|---|
| `/api/user/list` | Exact match |
| `/api/user/:id` | Single-segment variable; matches `/api/user/123` |
| `/api/user/{id}` | Same, brace style |
| `/api/user/*` | Catch-all: matches `/api/user/a` and `/api/user/a/b/c` |
| `/api/user/#` | Everything remaining, same as above |

Precedence: **exact > single-segment variable > catch-all**. Within the same tier, `ANY` ranks below a concrete method.

## Pagination Engine

Pagination isn't a pile of canned data — it slices a dataset on the fly based on request parameters.

### 1. Dataset

**Generated** (recommended — dozens or hundreds of rows without hand-writing them):

```json
{
  "gen": {
    "count": 47,
    "template": {
      "userId": "__{{n}}__",
      "userName": "User{{n}}",
      "dept": "Dept{{n}}",
      "enabled": true
    }
  }
}
```

- `__{{n}}__` wrapped in double underscores → **keeps the original type** (numbers stay numbers — good for ids and amounts)
- `User{{n}}` mixed into text → produces a string
- Available: `{{n}}` (1-based), `{{index}}` (0-based), `{{uuid}}`, `{{date}}`, `{{datetime}}`

**Static array** (use when you need precise edge-case data):

```json
[
  {"orderNo": "SO2026001", "amount": 128.5, "status": "PAID"},
  {"orderNo": "SO2026002", "amount": 0, "status": "UNPAID"}
]
```

### 2. Wrapper template (response format is fully yours)

Use placeholders anywhere. Field names, nesting, extra fields — your call:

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

Available variables:

| Variable | Meaning |
|---|---|
| `{{items}}` | Current page rows |
| `{{total}}` | Total row count |
| `{{page}}` / `{{pageNum}}` | Current page number |
| `{{pageSize}}` / `{{size}}` | Rows per page |
| `{{totalPages}}` / `{{pages}}` | Total page count |
| `{{hasNext}}` / `{{hasPrev}}` | Whether a next/previous page exists |
| `{{nextPage}}` / `{{prevPage}}` | Next/previous page number (null if none) |
| `{{offset}}` | Starting offset |
| `{{count}}` | Rows actually returned this page |
| `{{uuid}}` / `{{timestamp}}` / `{{datetime}}` | Random id, epoch millis, timestamp string |

### 3. Common formats

```json
// A. {code, msg, data:{list, total}}
{"code":0,"message":"ok","data":{"list":"{{items}}","total":"{{total}}"}}

// B. {success, result:{records, totalCount}}
{"success":true,"result":{"records":"{{items}}","totalCount":"{{total}}"}}

// C. Body is the array itself
"{{items}}"

// D. Full pagination metadata
{"code":200,"traceId":"{{uuid}}","data":{"records":"{{items}}",
 "page":{"pageNum":"{{page}}","pageSize":"{{pageSize}}","total":"{{total}}","hasNext":"{{hasNext}}"}}}
```

The UI ships presets for each of these — one click to apply.

### 4. Where paging parameters come from

Parameters can live in the URL query, the JSON body, or both:

```bash
# query only
curl -X POST "http://localhost:9099/api/user/query?page=2&pageSize=5"

# body only
curl -X POST "http://localhost:9099/api/user/query" \
  -H "Content-Type: application/json" -d '{"page":2,"pageSize":5}'

# mixed
curl -X POST "http://localhost:9099/api/user/query?page=2" \
  -H "Content-Type: application/json" -d '{"pageSize":5}'
```

With `paramSource: "both"` the engine checks query first, then the body. String numbers (`"page": "3"`) are accepted too.

## Non-paginated Endpoints

`body` supports the same style of variables: `{{uuid}}`, `{{timestamp}}`, `{{datetime}}`, `{{method}}`, `{{path}}`, `{{query}}`, `{{body}}`, `{{random}}`.

```json
{"code":0,"message":"created","data":{"id":"{{uuid}}","acceptTime":"{{datetime}}"}}
```

## Example Configs

**Examples are imported automatically on first launch** (only when `mockstore.json` does not exist yet), so you land on a UI with working mocks instead of an empty list.

> Want a clean slate? Start with `--empty` or delete the rules in the UI.

The `examples/` directory can also be imported directly:

| File | Description |
|---|---|
| `paged-user-list.json` | 47 generated users + `success/result/records` pagination |
| `paged-code-data-list.json` | Static array + `code/data/list` pagination |
| `plain-success.json` | Plain POST success with `{{uuid}}` |
| `error-simulation.json` | 30% failure rate + 200 ms delay |
| `catch-all.json` | `/api/ext/*` catch-all for unfinished endpoints |

Import via the "Import" button, or:

```bash
curl -X POST http://localhost:9099/__admin/import \
  -H 'Content-Type: application/json' \
  -d "{\"mocks\":[$(cat examples/paged-user-list.json)]}"
```

## Admin API

| Method | Path | Description |
|---|---|---|
| GET | `/__admin/mocks` | List all rules |
| POST | `/__admin/mocks` | Create or update (include `id` to update) |
| DELETE | `/__admin/mocks/{id}` | Delete a rule |
| POST | `/__admin/preview` | Preview rendering without saving |
| GET | `/__admin/logs?limit=200` | Request log |
| DELETE | `/__admin/logs` | Clear the log |
| GET | `/__admin/export` | Export config |
| POST | `/__admin/import` | Import config |

Admin endpoints require a login session (cookie-based).

## Authentication

- Enabled by default. Default account: `admin` / `mockforge`.
- Passwords are stored as PBKDF2-HMAC-SHA256 with a random salt (100k iterations), never plaintext.
- Sessions are cookie-based, 12-hour lifetime, stored in memory.
- **Only the admin UI and `/__admin/*` require auth. Mock endpoints under `/api/...` are open**, so clients need no changes.

Command-line helpers:

```bash
python3 mockserver.py --show-auth                  # show current account status
python3 mockserver.py --set-password <new-password> [--user <name>]
python3 mockserver.py --reset-password             # back to admin / mockforge
```

Changes take effect after a restart.

## Deployment

### systemd (Linux)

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
```

### Quick background run

```bash
nohup python3 mockserver.py 9099 > mockserver.log 2>&1 &
```

### Docker

```bash
docker build -t mockforge .
docker run -d -p 9099:9099 -v $(pwd)/data:/app/data mockforge
```

## Data File

- `mockstore.json` — rule persistence, lives next to the script. Changes take effect immediately, no restart needed.
- Request log is in-memory only (last 500 entries), cleared on restart.

## Known Limitations

- HTTP only. For HTTPS, put nginx or another reverse proxy in front.
- Passwords travel over plain HTTP — fine on a trusted LAN, not safe on the public internet.
- Request log is memory-only.
- Templates support simple variable substitution only — no conditionals or loops (the pagination engine covers most cases anyway).

## Roadmap

- [ ] Match conditions (different responses based on request body / headers)
- [ ] OpenAPI import
- [ ] Recording & replay
- [ ] English UI

## License

MIT — see [LICENSE](LICENSE).

---

## 中文说明

完整的中文文档请见：[中文 README](README.zh-CN.md)

**一句话**：对方接口没开发完时，用它在 30 秒内架起一个能自定义响应格式和分页逻辑的假接口，让联调不等上游。
