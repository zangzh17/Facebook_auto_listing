# Facebook Marketplace Auto-Lister — CLAUDE.md

## 快速启动

```powershell
# 1. 启动带 CDP 的 Chrome（首次运行后手动登录 Facebook）
.\start_chrome.ps1

# 2. 单条 dry-run 验证
uv run python main.py --ids 1 --dry-run

# 3. 真实发布（建议从小量开始）
uv run python main.py --limit 3

# 4. 查看进度
uv run python main.py --status
```

---

## 项目结构

```
Facebook_auto_listing/
├── main.py                    # CLI 入口（argparse）
├── start_chrome.ps1           # 启动 Chrome + CDP 端口
├── .env                       # API key（不提交 git）
├── .env.example               # .env 模板
├── CLAUDE.md                  # 本文件
├── pyproject.toml             # 依赖 & uv 配置
│
├── fb_lister/                 # 核心包
│   ├── config.py              # 所有常量：CDP端口、选择器、延迟、默认值
│   ├── data_loader.py         # 读取 JSON/CSV，转为统一内部格式
│   ├── category_mapper.py     # 关键词规则 → FB 顶级类目
│   ├── gemini_helper.py       # Gemini 2.5 Flash：运行时选子类 chip
│   ├── browser_connector.py   # Playwright CDP 连接管理
│   ├── marketplace_lister.py  # 表单填写 + 发布核心逻辑（3步流程）
│   ├── anti_detection.py      # 随机延迟、模拟人类操作
│   ├── progress_tracker.py    # progress.json 断点续传 + 日限额
│   ├── logger.py              # 日志 + 截图
│   └── categories.json        # FB Marketplace 22个类目列表
│
├── server_data/               # 产品数据（gitignored）
│   ├── items.json             # 81 条商品
│   └── images/                # 对应图片
│
├── logs/                      # 运行日志 + 截图（gitignored）
│   ├── YYYY-MM-DD.log
│   └── screenshots/
│
└── progress.json              # 上架进度记录（gitignored，自动生成）
```

---

## 上架流程（3步）

**Step 1** — Item details（`marketplace_lister.py`）
1. 上传图片（`input[type="file"]`，支持隐藏 input）
2. 填 Title / Price
3. 选 Category（关键词规则 → 搜索 → 选中）
4. 选子类 chip（Gemini 2.5 Flash 从可见 chip 列表里选最佳）
5. 选 Condition（默认 `Used - Like New`）
6. 填 Description
7. → Next

**Step 2** — Delivery
1. 填 Location（默认 `Westwood`，取第一个 autocomplete）
2. 勾选 Door pickup
3. → Next

**Step 3** — Publish
1. 点 Publish 按钮
2. 等待成功信号或页面跳转

---

## 关键配置（`fb_lister/config.py`）

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `CDP_PORT` | `9222` | Chrome 远程调试端口 |
| `DEFAULT_CONDITION` | `used_like_new` | 商品状况 |
| `DEFAULT_LOCATION` | `Westwood` | 默认地点（填入后取第一个建议） |
| `TIMING.daily_limit` | `15` | 每日最多上架数量 |
| `TIMING.between_listings_min/max` | `60–180s` | 两条之间随机等待 |
| `TIMING.session_break_after` | `5` | 每 5 条休息一次 |

---

## 数据格式

源数据在 `server_data/items.json`（81条，80条在售）。

字段映射（`data_loader.py/_normalise`）：

| 源字段 | 内部字段 | 备注 |
|--------|----------|------|
| `name_en` | `title` | 截断至 100 字符 |
| `description_en` | `description` | 有 `price_text_en` 时附加 |
| `price` | `price` | 整数自动去 `.0` |
| `images[0]` | `images` | 相对路径解析为绝对路径 |
| 无 | `category` | `category_mapper.py` 关键词规则自动推断 |
| 无 | `condition` | 取 `DEFAULT_CONDITION` |
| 无 | `location` | 取 `DEFAULT_LOCATION` |

---

## 类目选择策略

| 阶段 | 方案 | 原因 |
|------|------|------|
| 顶级类目（22个固定选项） | 关键词规则（`category_mapper.py`） | 快、准，无需 API；Gemini 对固定列表反而不稳定 |
| 子类 chip（运行时才知道） | Gemini 2.5 Flash（`gemini_helper.py`） | 选项来自 FB 实时页面，LLM 语义匹配更合适 |

---

## 选择器维护

所有 CSS/文本选择器集中在 `fb_lister/config.py` → `SELECTORS`。
Facebook 前端改版时，查 `logs/screenshots/` 截图定位问题，只需改 `SELECTORS` 对应条目。

当前有效选择器（2026-03-17 验证）：

```python
"title_input":      'label:has-text("Title") input[type="text"]'
"price_input":      'label:has-text("Price") input[type="text"]'
"category_label":   'label:has-text("Category")'
"category_search":  '[aria-label="Category"]'
"condition_label":  'label:has-text("Condition")'
"description_input":'label:has-text("Description") textarea'
"location_input":   '[aria-label="Location"], label:has-text("Location") input'
"publish_button":   ':text("Publish")'
```

---

## CLI 参数速查

| 参数 | 说明 |
|------|------|
| `--data PATH` | 数据文件路径，默认 `server_data/items.json` |
| `--limit N` | 本次最多处理 N 条（覆盖 `daily_limit`） |
| `--dry-run` | 填表但不点 Publish |
| `--ids 1,5,12` | 只处理指定 ID |
| `--retry-failed` | 只重试之前失败的 |
| `--confirm` | 每条发布前手动按 ENTER 确认 |
| `--cdp-port N` | Chrome CDP 端口，默认 9222 |
| `--status` | 打印进度后退出 |

---

## 安全建议

- 第一天只发 3–5 条，无异常后逐步加量
- 稳定期 ≤ 15 条/天
- 运行期间不同时用其他 Facebook 自动化工具
- 账号保持正常的手工活动（浏览、互动等）

## Chrome 启动

```powershell
# start_chrome.ps1
& 'C:\Program Files\Google\Chrome\Application\chrome.exe' `
  --remote-debugging-port=9222 `
  --user-data-dir="C:\ChromeAutomation"
```
Profile 存储在 `C:\ChromeAutomation`，首次启动后手动登录 Facebook，后续复用 session。
