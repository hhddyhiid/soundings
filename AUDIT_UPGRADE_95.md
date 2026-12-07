# Soundings v95 严审与升级报告

**对象**：`hhddyhiid/soundings`（GitHub `main` HEAD `5baf8cc`，2026-12-03 的 v3）
**基准**：第四轮独立盲审的五维意见（Long Tail 五维口径，每维 20 分制）
**本轮目标**：按「黑客松评委最严苛视角」盲审挑刺 → 直接修复升级 → 争冠水准
> **v5 附记（2026-12-06）**：第三轮盲审结论为 HOLD，逐条回应见文末附录 A。本次只做口径与诚实性修复，
> 不新增功能；测试 267 → 305。
> **v6 附记（2026-12-06 18:0x HKT）**：v5 复测 + 盲审结论为 HOLD，其六组最小修复集
> 已全部落地，逐条见附录 B；测试 305 → 354，覆盖率 92%，`live_output/` 用 0.6.0 真网重跑（含逐页 429 证据）。
> **v6.1 附记（2026-12-06 19:0x HKT）**：v6 盲审结论为 HOLD，六组实修清单 G1–G6 已全部落地，
> 逐条见附录 C；测试 354 → 380，覆盖率 92%，
> `live_output/` 用 0.6.1 再度真网重跑。**本附录不放自评分数**。
> **v6.2 附记（2026-12-06 19:5x HKT）**：v6.1 复测结论为 HOLD，六组实修清单 H1–H6 已全部落地，
> 逐条见附录 D；测试 380 → 415，覆盖率 92%，
> `live_output/` 用 0.6.2 真网重跑（`2026-12-06T11:47:05Z`），影片按 0.6.2 重生成。**本附录不放自评分数**。
> **v6.3 附记（2026-12-06 20:4x HKT）**：v6.2 复测结论为 HOLD，八组实修清单 V0–V8 已全部落地，
> 逐条见附录 E；测试 415 → 436，覆盖率 92%，`live_output/` 用 0.6.3 真网重跑
> （`2026-12-06T12:40:51Z`）。**本附录与全篇不放自评分数与分数轨迹**。
> **v6.4 附记（2026-12-06 22:4x HKT）**：v6.3 独立复测（两轮裁决 78／86，V0 补完后 84／90，皆 HOLD）
> 指出扣分只剩「生成句与界面上的一致性」：八组 W1–W8 与五项次要项已全部落地，逐条见附录 F；
> 测试 436 → 455，覆盖率 93%，`live_output/` 用 0.6.4 真网重跑（`2026-12-06T14:45:33Z`）。
> W0（部署、重截图、重录影片、送件文案三个数字）按清单留给 `@edu` 执行。**本附录不放自评分数**。
> **v6.5 附记（2026-12-07 0x HKT）**：v6.4 独立复测＋15 段盲审结论为 HOLD，扣分集中在「核心那句话的
> 时态」与「三份界面各讲各的」：八组 Y1–Y8 与三项次要项已全部落地，逐条见附录 G；测试 455 → 473，
> 覆盖率 93%，`live_output/` 用 0.6.5 真网重跑（`2026-12-06T15:45:52Z`）。
> Y0（部署、重截图、重录影片、送件文案三个数字）按清单留给 `@edu` 执行。**本附录不放自评分数**。
> **v6.6 附记（2026-12-07 4x HKT）**：v6.5 独立复测＋15 段盲审结论为 HOLD，扣分集中在「比率方向没有数学依据」
> 「插值被写成可卖量」「量到的 $0 被写成 unknown」「只有深度没量到被写成整个币 n/a」：七组 Z1–Z7 已全部落地，
> 逐条见附录 H；测试 473 → 490，覆盖率 93%，`live_output/` 用 0.6.6 真网重跑（`2026-12-06T20:42:58Z`）。
> Y0（部署、重截图、重录影片、送件文案三个数字）按清单留给 `@edu` 执行。**本附录不放自评分数**。
> **v6.9 附记（2026-12-07 07:2x HKT）**：v6.8 独立复测（A 88／B 86，四次全 HOLD）认定只剩「S2 修了分母、
> 没修分子」（**U1，两位裁决官共同的唯一阻挠项**）与「缺测摘要把 3 说成 2」（U2），加上一串评审会读到的
> 字面（U3–U11）。已按 U1 → U11 逐条实修，逐条见附录 K；测试 550 → 570（`tests/test_v69.py` 20 条），
> 覆盖率 93%，`demo_output/` 连跑两次逐位元一致，`live_output/` 用 0.6.9 真网重跑
> （`2026-12-06T23:19:53Z`）。今天这一跑五币都有现金计价，分子与分母恰好同一批；U1 真正会分岔的
> 分支用一个离线重现（删掉 STONK 的池清单）钉住（见 K.3）。Y0 仍由 `@edu` 执行。**本附录不放自评分数**。
> **v6.10 附记（2026-12-07 08:0x HKT）**：v6.9 独立复测（A 87／90、B 93／93，四次全 HOLD）认定**N1 是唯一放行阻擋**，
> 其餘 16 條為字面與邊界。N1（未讀完的池清單＋讀到的現金池全報 `$0`）已修成 unknown，N2–N17 一併落地，逐條見附錄 L；
> 測試 570 → 589（`tests/test_v610.py` 19 條），覆蓋率 93.13%，`demo_output/` 連跑兩次逐位元一致，
> `scan --live` 用 0.6.10 真網重跑到隔離目錄（`2026-12-06T23:55:53Z`，exit 0），未寫 `demo_output/`。
> 部署、重截圖、重錄影片與送件三個數字仍由 `@edu` 執行。**本附录不放自评分数**。

**成本**：0 元。只使用公开 API、既有部署与标准库；未注册账号、未领 key、未 push 远端、未改动线上部署。

---

## 0. 摘要

- 本轮**复现了上一轮仅列为 P2 的 S-P2-18，并发现它比报告描述的更严重**：2026-12-06 的 `scan --live` 在 GeckoTerminal 429 时，headline 打印 **“2 of 5 tokens have a measured cash-quoted TVL — $0 in all”**，把「读失败」当成「测得 0」。这是评委会直接抓住的诚实性问题，已升级为 P1 级修复。
- 同时发现 **provenance 说谎**：当 token 的池子清单读取失败、改用首页样本时，`liq/cash/vol` 三条证据仍硬编码 `status=200`，指向一个实际返回 429 的请求。
- 修复后，同样的 429 场景输出：`4 of 5 tokens have a measured cash-quoted TVL — $7,870,352 in all … Qern is not measurable in this run and is excluded from those totals, not filled in.`，且 `liq.qern/cash.qern/vol.qern` 的证据状态均为 `429`、值为 `n/a`。
- 此外修掉 1 个会导致 `--mint` 深池代币**崩溃**的零冲击插值 bug、1 个「Jupiter 流动性冒充 indexer TVL」的口径问题、1 个「自报价池计入流动性」的遗漏，以及 README 两处过度声明。
- 新增：`--position`（单笔仓位退出成本）、`--target`（阈值可换）、`soundings diff`（周环比）、流量/集中度/流通盘表、Coingecko `/coins/markets` 市场背景、`--strict` 降级信号、每源请求节流与 `Retry-After`、仪表盘扫描缓存与限流、反向代理 base path、快照年龄提示、真实浏览器截图与 2:15 演示视频。
- **测试 209 → 267**（全部离线），CI 扩为 Python 3.10/3.12 矩阵；演示输出仍逐字节确定。
- 按同一套五维 rubric 的逐项判断见 §7（只写依据，不写分数）。最终结论以独立评委为准；本报告只列可复现证据。

---

## 1. 审阅环境与复现

| 项目 | 值 |
|---|---|
| 仓库 | <https://github.com/hhddyhiid/soundings>，clone `main` HEAD `5baf8cc` |
| 工作副本 | `projects/soundings-95`（未 push） |
| Python | 3.12（CI 另测 3.10） |
| 线上站点 | <https://check.amerb.com/soundings/> → 301 → `/soundings/` → **200**（当前部署仍是 v3） |
| 线上实测 | 2026-12-06 15:24 HKT 用浏览器打开，并把 STONK mint 贴进 mint box，服务端实时返回 `$109,434 before −5%`（截图见 `docs/assets/live-scan.png`） |
| 离线复现 | `./run.sh` → `demo_output/report.md` md5 `05831d3915cc9972c7e1be83f1cb8fa9` |
| 真网复现 | `scan --live` 2026-12-06 07:23Z，GeckoTerminal 对 3 个 token 返回 429；修复后的报告如实显示 n/a（`live_output/`） |

上一轮报告：`memory/clones/058f4f16-edu/pickle/2026-12-03-1503/received/0-review-report-round4.md`。

---

## 2. 上一轮 86 分的扣分点

| 维度 | 得分 | 扣分原因（原文归纳） |
|---|---|---|
| A. Usefulness | 18/20 | 无 watchlist／排程／通知 |
| B. Coingecko data at work | 17/20 | 只用 public 方案；megafilter／holder／Insights 未用 |
| C. Execution | 18/20 | live 429 的 `$0` 语义；dashboard 单线程 |
| D. Solana integration | 18/20 | 纯只读、无钱包连接／交易 |
| E. Design and demo | 15/20 | **无 live URL、无影片**；截图只有渲染图 |
| **合计** | **86** | 判词：「差的只剩一支影片和一個公開連結。」 |

P2 清单：`S-P2-18`（429 记成 $0）、`S-P2-15`（无 live URL/影片）、`S-P2-17`（dashboard 单线程）、`S-P2-16`（只读 GT page 1）。

---

## 3. 本轮发现（含证据）

### 3.1 S-P2-18：比上一轮描述更严重（P1 级）

复现命令（离线即可，429 写入 fixture 副本）：

```bash
cp -r fixtures/recorded /tmp/fx
python3 - <<'PY'
import json
p='/tmp/fx/gt.token_pools.qern.json'
w=json.load(open(p)); w['meta']['status']=429; json.dump(w,open(p,'w'))
PY
python3 -m soundings demo --fixtures /tmp/fx --out /tmp/fxout
```

修复前（真网 2026-12-06 07:16Z，3 个 token 429）：

```
2 of 5 tokens have a measured cash-quoted TVL — $0 in all — and only $0 of that
can leave before a 5% drop (0.0%); the median token lets you out with $477,074.
```

同一份真网报告里，Solve / Buffett 的 reported 与 cash 都是 `$0`——因为首页样本里它们的池子 reserve 只有 `9.45e-07`，而代码把这个「样本」当成了完整口径。**这不是「0」，是「没读到」。**

修复后（同一离线 429 场景）：

```
4 of 5 tokens have a measured cash-quoted TVL — $7,870,352 in all — and only
$1,388,543 of that can leave before a 5% drop (17.6%); the median token lets you
out with $4,400. Qern is not measurable in this run and is excluded from those
totals, not filled in.
```

| 证据 key | 修复前 | 修复后 |
|---|---|---|
| `liq.qern` | `200`（实际请求 429） | `429`，值 `null`，note 说明 “no total is claimed” |
| `cash.qern` | `200`，值 `0.0` | `429`，值 `null`，“unknown (not zero)” |
| `vol.qern` | `200`，部分和 | `429`，值 `null` |
| `pools.qern` | `429`，但下游仍当完整 | `429`，注明 “1 pool(s) sighted on the front-page sample” |

**根因**：`_measure_token` 在 token 池子清单失败时，把首页样本 `rows` 当作完整池集，`reported/cash/volume` 照常求和；`metrics.aggregate` 用 `is not None` 判断「已测得」，于是部分样本进入分母。**修复**：新增 `pools_complete` 口径；不完整时 `reported/cash/volume` 一律 `None`，证据带真实状态；headline 新增「没有一个可读的现金口径」分支，绝不再打印 “$0 in all”。

### 3.2 provenance 的 200 是硬编码的（P1 级）

修复前，`liq/cash/vol` 三条证据无论实际请求结果如何都写 `status=200`。评委只要点开 Provenance 对照 endpoint，就会发现「200」对应的地址在报告自己的 §Gaps 里是 429。**修复**：这三条现在沿用 `fetched_pools.status`，并把 `source/endpoint` 指向真正产生数字的请求。

### 3.3 零冲击 rung 会让 `--mint` 崩溃（P1 级）

`depth_at()` 在目标落在「impact=0 的 rung」与下一档之间时，会对 `log(0)` 抛 `ValueError`。深池代币（或大市值代币）第一次 rung 的 `priceImpactPct` 四舍五入就是 `0`，`scan --live --mint <blue-chip>` 会直接 traceback。**修复**：zero rung 以 `1e-9` 兜底插值，并夹在上界之内；新增 `test_a_zero_impact_rung_does_not_crash_the_interpolation`。

### 3.4 Jupiter 流动性冒充 indexer TVL（P2 级）

无 indexer 池子时，旧代码把 `/price/v3` 的 `liquidity` 放进 `reported_liquidity_usd`。这是两个不同的量（router 的 quote-side vs indexer 的双边 reserve）。**修复**：新增独立字段 `router_liquidity_usd` 与 `router_liq.*` 证据；reported 列保持 `n/a`。

### 3.5 README 两处过度声明（P2 级）

- §6 声称用 `getTokenLargestAccounts` / `getAccountInfo` 解析真实持有人——代码从未调用（fixture 里只有一条 429）。**处理**：删除该声明；改用 `getTokenSupply` 真正参与计算（TVL/float、per-wallet flow）。
- §「How it is measured」声称已剔除 base=quote 的自报价池——代码没有。**处理**：`_measure_token` 现在真的剔除，并在 warning 与证据 note 里写明。

### 3.6 线上部署与仓库不一致（P2 级）

- 线上是 v3；仓库更新后需要重新部署（见 §8）。
- `https://hhddyhiid.github.io/soundings/` → 301 → `http://rhv.me/soundings/` → **404**。GitHub Pages 这条链接不可用；README 与送件材料统一使用 <https://check.amerb.com/soundings/>，不要填 Pages 地址。
- v3 的 form action 被手工改成 `/soundings/scan`，但仓库代码没有 base path 概念；重新部署会 404。**修复**：`SOUNDINGS_BASE_PATH` / `--base-path`，表单与链接统一带前缀。
- 部署平台通常只给 `$PORT`；旧 `serve` 固定 8000。**修复**：`PORT` / `SOUNDINGS_PORT`。
- 公开 mint box 无缓存、无限流，可能被当成免费代理。**修复**：5 分钟缓存 + 每 IP 12 次/小时 + `Retry-After`。
- 页面不标快照年龄，13 天前的 demo 看起来像今天的行情。**修复**：`recorded 6.9 days ago` + “not today's market — run `make live`”。

### 3.7 请求节流写了但没用（P2 级）

`Settings.request_pause = 1.1` 从未被任何代码读取；live run 连续打请求，正是 429 的部分原因。**修复**：`Transport` 增加每源最小间隔（CG/GT 2.6s、Jupiter 0.35s、RPC 0.5s），支持 `SOUNDINGS_PAUSE_SCALE`，并遵守 `Retry-After`（上限 8s）。真网 run 从「3 个 token 全 429」改善为「Solve/Buffett 成功、3 个仍 429」，耗时 42 秒。

### 3.8 其他小问题

- 表格列头写死 `depth@5%`，`--target 2` 时显示错误 → 改为动态。
- `money()` 把 `$0.000001` 显示成 `$0` → 改为 `<$1`。
- README 测试数、`Makefile package` 路径仍指旧目录 → 更新为 `downloads/soundings-v95.tar.gz`。
- 单 token 扫描的 headline 语法（“1 of … tokens hold”）→ 改为 “This token holds …”。

---

## 4. 改动明细

### 4.1 诚实性与口径（核心）

| 文件 | 改动 |
|---|---|
| `soundings/pipeline.py` | `pools_complete/pool_source/pool_status`；不完整时 TVL/volume/yield 为 `None`；证据带真实状态；剔除自报价池；`router_liquidity_usd`；流量字段；`position_usd`；`_load_market_context`；有 key 时 per-token 池子清单优先走 Coingecko |
| `soundings/providers/coingecko.py` | 新增 `token_pools()`（`/onchain/networks/solana/tokens/{mint}/pools`），让「sponsor first」对每个池子数字都成立 |
| `soundings/metrics.py` | 新增 flow/position/float 计算；headline 五种状态（全无、无现金口径、近空池、单 token、部分缺失）；总和只加已测得项 |
| `soundings/models.py` | 新字段：`pools_complete`、`pool_status`、`router_liquidity_usd`、`trades_24h`、`unique_traders_24h`、`top_pool_share`、`liquidity_to_float`、`position_*`、`market_context` |
| `soundings/depth.py` | zero-impact rung 兜底；上界夹取 |
| `soundings/report.py` | `<$1`；市场背景；Flow 表；Position 列；`§Gaps and refusals`；归因链接；版本行 |
| `soundings/providers/pools.py` | 解析 h24 buys+sells → `txns_24h` |

### 4.2 工程与运行

| 文件 | 改动 |
|---|---|
| `soundings/http.py` | 每源最小间隔、`Retry-After`（上限 8s）、可注入 clock/sleep 便于测试 |
| `soundings/config.py` | `pause_scale`、`base_path`、`port`、`pause_for()`、环境变量解析 |
| `soundings/web.py` | base path、快照年龄、证据表、归因链接、扫描缓存、每 IP 限流、`$PORT`、HSTS、`/health` 版本 |
| `soundings/cli.py` | `--target`、`--position`、`--strict`（exit 3）、`diff` 子命令、`--base-path`、动态列头 |
| `.github/workflows/ci.yml` | Python 3.10/3.12 矩阵、`compileall`、策略参数冒烟、双跑 md5、committed-output 检查 |
| `Makefile` | `package` 指向 `downloads/soundings-v95.tar.gz`；`diff` target；测试数更新 |
| `.env.example` | 新增 `SOUNDINGS_PAUSE_SCALE`、`SOUNDINGS_BASE_PATH`、`PORT` |

### 4.3 产品与呈现

| 文件 | 改动 |
|---|---|
| `README.md` | 重写：live URL、真实截图、2:15 视频、判委路径、v4 变更、精确命令、诚实限制、文档索引 |
| `docs/METHOD.md` | 新：深度模型、现金口径、失败语义、flow 启发式、fragility 公式 |
| `docs/JUDGE_QA.md` | 新：5 个评委问题的可复现回答 |
| `docs/DEPLOY.md` | 新：路径前缀部署、`$PORT`、健康检查、更新流程 |
| `CHANGELOG.md` | 新：0.1 → 0.4，含每条 review item |
| `submission/long-tail-analytics.md` | 更新：live URL、视频、counter-audit 第 3 条改为「部分样本不得当总数」、表单字段 |
| `docs/assets/live-*.png` | 2026-12-06 浏览器实拍（非渲染） |
| `docs/assets/soundings-demo.mp4` | 2:15、1080p、3.7 MB、字幕式、从真实输出与截图生成 |
| `scripts/make_demo_video.py` | 可复现的视频生成脚本（Pillow + ffmpeg，可选） |

### 4.4 测试

新增 `tests/test_regressions_95.py`（49 条），覆盖：

- 429 语义（单 token / 全部 token / 样本不得当 200 / router 流动性分离 / 真空池仍是测量）
- 零冲击 rung、CPMM 插值边界
- `<$1` 格式
- position / target / 单 token 语法
- `diff` 表格与 JSON、缺失文件
- `--strict` exit 3
- headline 五种状态与可复算不变量
- flow/float/top pool
- dashboard 归因链接、证据表、快照年龄、base path、`<$1`
- 服务端 base path、缓存、限流、`Retry-After`、`/health`
- 请求节流与 `Retry-After` 解析
- 自报价池剔除

另扩充 `tests/test_repo.py`：live URL、归因链接、文档存在性、视频存在性、测试数与 README 一致、CI 矩阵、Makefile 路径。

---

## 5. 新增能力（评委可点）

| 能力 | 命令 | 价值 |
|---|---|---|
| 单笔仓位体检 | `scan --position 50000`（或页面） | 回答「我这 5 万美元退出要多少 bps、占深度多少」——路线图里的 “would I fit?” 提前落地 |
| 阈值策略 | `scan --target 2` | 把「5% 是政策选择」从口号变成命令 |
| 周环比 | `soundings diff a.json b.json [--json]` | 无数据库的每日快照对比（roadmap 30 天项） |
| 流量画像 | 报告 §Flow | trades/wallet、volume/wallet、top pool share、TVL/float；明确不指控 wash trading |
| 市场背景 | 报告头部 | SOL/BTC 价格与 24h 变化（Coingecko `/coins/markets`，无 key 可用） |
| 降级信号 | `--strict` → exit 3 | 自动化能区分「完整」与「部分」 |
| 公开部署防滥用 | 缓存 + 限流 + `Retry-After` | 不把主人的 IP 变成免费代理 |
| 快照年龄 | 页面 chip | 旧 demo 不会被误读为今日行情 |

---

## 6. 测试与验证结果

```text
$ python3 -m unittest discover -s tests -t .
Ran 267 tests in 7.4s
OK

$ ./run.sh
wrote demo_output/report.md      md5 05831d3915cc9972c7e1be83f1cb8fa9
wrote demo_output/report.json    md5 a14a6459cebd363606b4918491dcfa85
wrote demo_output/card.svg       md5 3c7fa544e6b3bf97cc4ab4eb1c52c922
（连跑两次，三个文件 md5 均不变）
```

| 验证 | 结果 |
|---|---|
| 离线演示确定性 | 两次 `./run.sh` 的 `report.md` 完全相同 |
| 429 降级 | headline 4/5、Qern `n/a`、三条证据 429、深度仍测出 $4,383 |
| 零冲击 rung | 插值成功，结果在上下界之间 |
| 真网 | 2026-12-06 `scan --live` 42 秒完成；Solve/Buffett 近空池如实显示 `<$1`；3 个 429 显示 n/a |
| 真网源检查 | `verify --live`：Coingecko onchain / markets、GeckoTerminal、Jupiter、RPC 全部 `ok` |
| 线上页面 | `/soundings/` 200；mint box 实测 STONK 返回 $109,434（截图） |
| 安全头 | CSP、nosniff、Referrer-Policy、X-Frame-Options、Permissions-Policy、HSTS |
| 部署前缀 | `--base-path /soundings` 下表单 action、返回链接、`/health` 均正确 |
| 文档命令 | `test_repo.py` 校验 README 中每个 `cd`/文档链接存在 |
| 压缩包 | `downloads/soundings-v95.tar.gz`；SHA-256 见交付消息；解压后 267 测试全绿（已实测） |

---

## 7. 逐维判断（不含分数）

| 维度 | 本轮的改动（可复现依据） |
|---|---|
| A. Usefulness | position 单笔体检、diff 周环比、target 策略；仍无自动排程/通知 |
| B. Coingecko data at work | `/coins/markets` 市场背景（无 key 可用）+ new_pools 分布 + 有 key 时 per-token 池子清单直接走 Coingecko；仍未用 megafilter/holder/Insights |
| C. Execution | 429 语义、证据状态、零冲击 bug、节流、缓存/限流、436 测试、CI 矩阵、确定性 |
| D. Solana integration | supply 真正参与计算、任意 mint、钱包退出；仍纯只读、无钱包连接/交易 |
| E. Design and demo | README live URL、真实截图、2:15 影片、部署文档、METHOD/JUDGE_QA；影片为字幕式而非真人旁白 |

> 真实的变量是：线上部署是否更新到本版、影片是否上传到可公开访问的链接、以及评委是否实际点开 mint box。

---

## 8. 需要 `@edu` 同步的清单

### 8.1 GitHub（本次未 push）

1. 用 `downloads/soundings-v95.tar.gz` 解压后的 `soundings-95/` 覆盖仓库内容（保留 `.git`）。
2. `git add -A && git commit -m "v4: honest 429 semantics, position/target/diff, real screenshots and demo"`。
3. `git push origin main`。确认 CI 两个 Python 版本都绿。
4. 仓库 About：description 改为 “Measure how much of a Solana token can actually leave before −5% — every figure cited.”；topics 加 `solana`、`coingecko`、`defi`、`analytics`、`hackathon`。
5. 确认 `LICENSE` 仍被 GitHub 识别为 MIT。

### 8.2 线上部署（当前是 v3）

1. 拉取 v6 代码（本地工作树 / 压缩包），重新生成快照：`./run.sh demo`（或 `scan --live --out demo_output`）。
2. 用以下环境变量重启：
   ```bash
   SOUNDINGS_BASE_PATH=/soundings PORT=8000 python3 -m soundings serve --out demo_output
   ```
   反向代理把 `/soundings/` 转到 `127.0.0.1:8000/` 即可；应用同时接受带前缀与被剥前缀的路径。
3. 部署后自检：
   ```bash
   curl -s https://check.amerb.com/soundings/health
   curl -sI https://check.amerb.com/soundings/ | grep -i content-security-policy
   curl -s "https://check.amerb.com/soundings/scan?mint=6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx" | head
   ```
   期望：`/health` 返回 `version 0.6.0`；表单 action 与返回链接带 `/soundings`；mint box 返回一次真实测量（不是 traceback）。
4. 线上 `demo_output/` 若是 v4 生成的，页面会显示 `recorded … days ago` 与 `not today's market` chip，属预期。

### 8.3 送件

1. 把 `docs/assets/soundings-demo.mp4` 上传到 YouTube（Unlisted 或 Public），把链接填进 Superteam 表单与 README 的 “Demo video” 行（目前是仓库内路径）。
2. 用 `submission/long-tail-analytics.md` 的表单字段填 Superteam Earn；live app 填 <https://check.amerb.com/soundings/>。
3. 可选但建议：2026-12-12 前领免费 Coingecko Analyst key，部署时加 `COINGECKO_API_KEY`，让 onchain 走主路径（代码已支持，无需改动）。
4. 截止：**2026-12-16 07:59 HKT**。建议 12-14 前完成部署与影片，留一天缓冲。

---

## 9. 残留风险与未做

- **GeckoTerminal 的 429 仍在**：本次真网 run 仍有 3 个 token 的 pool list 被限流。代码已如实降级、节流并遵守 `Retry-After`；要彻底消除需要 Analyst key（Coingecko 主路径）或私有 RPC/GT 额度。
- **只读 GT page 1**：`S-P2-16` 未做分页；README/METHOD 已明确写出，且 depth 不依赖它。分页会成倍增加请求，在当前 429 环境下不一定更好。
- **影片是字幕式**：无真人旁白。已包含真实终端输出、报告表格、线上页面与失败样本；若时间允许，建议用同一脚本的镜头表录一版真人旁白。
- **演示质量不是本轮的变量**：影片为字幕式、无真人旁白；最终以独立评委的判断为准。
- **线上部署未动**：按任务要求没有 push、没有改线上；当前线上仍是 v3，README 的截图与 URL 在重新部署前会显示旧页脚（数据本身一致）。

---

## 10. 附：关键文件

| 路径 | 说明 |
|---|---|
| `projects/soundings-95/` | 完整源码（未 push） |
| `downloads/soundings-v95.tar.gz` | 交付归档（含 `.github`、fixtures、demo_output、live_output、docs、视频） |
| `projects/soundings-95/AUDIT_UPGRADE_95.md` | 本报告 |
| `projects/soundings-95/docs/assets/live-*.png` | 线上实拍 |
| `projects/soundings-95/docs/assets/soundings-demo.mp4` | 2:15 演示片 |
| `projects/soundings-95/docs/METHOD.md` | 方法白皮书 |
| `projects/soundings-95/docs/JUDGE_QA.md` | 评委问答 |
| `projects/soundings-95/docs/DEPLOY.md` | 部署手册 |

---

# 附录 A — v5：对第三轮盲审（HOLD）的逐条回应

**对象**：第三轮独立盲审报告 `0-out3.md`（2026-12-06，结论 HOLD）。
**本轮目标**：把 C 维度的口径问题逐条修到可复现，不设分数目标。
**做法**：不改产品定位、不加新功能，只把「报告说的」与「代码做的」对齐；每一条扣分点都有一个可在离线环境重跑的测试。测试数 **267 → 305**，新增 `tests/test_v5.py`（38 条）。

## A.1 逐条对照

| # | 维 | 盲审原话 | v5 改动 | 证据（文件 / 测试） |
|---|---|---|---|---|
| ① | C | 缺 reserve/volume 按零求和 | 缺失字段保持 `None`；总额只加「答了」的池，标 `§`，证据 note 以 `floor:` 开头；一个池都没报 volume 时 volume=`n/a`（不是 0） | `pipeline.py::_measure_token`；`test_v5.MissingPoolFieldTests`（4 条） |
| ② | C | 钱包缺价记零 | `amount * (price or 0.0)` → 缺价时 `usd_value/cost_bps/share_of_depth` 全 `n/a`，行内写 “not zero” | `pipeline.py::_size_wallet`、`report.py::_wallet_line`；`WalletWithoutPriceTests`（2 条） |
| ③ | C | 加权集合不一致、headline 样本口径混写 | 分子/分母/计数统一取「cash 与 depth 都读到」的交集；headline 分别写「可读 TVL 的币」「有深度的币」及交集数 | `metrics.py::aggregate/headline`；`WeightedYieldSetTests`（2 条） |
| ④ | C | 首屏非空即称完整、宣传 whole footprint | 池清单真分页（20/页，最多 4 页）；只有短页结束才 `pools_complete=True`；读不到末尾即 `pools_partial` + 总额为 floor；宣传文案改为 page by page | `pipeline.py::_read_pool_list`；`PaginationTests`（4 条）；`submission/` §1 |
| ⑤ | C | 封顶与 README 矛盾 | `depth_yield` 去掉 `min(1.0)`；README/METHOD 明写「不封顶，>100% 是索引覆盖不全的信号」 | `metrics.py::depth_yield`；`YieldCapTests`（2 条） |
| ⑥ | C | 参与者上下界写反 | 跨池 unique wallets 求和是**上界（ceiling）**；报告/METHOD/README 同步，并注明 per-wallet 比值因此是下界 | `report.py` Flow 段；`docs/METHOD.md` §6 |
| ⑩ | C | 反代共享限流额度 | 限流 key 依次取 `CF-Connecting-IP` → `X-Real-IP` → `X-Forwarded-For` 首跳 → socket | `web.py::_client_key`；`ForwardedClientTests`（5 条） |
| ⑪ | C | `--target` 文案残留 | 表头、正文、限制说明、SVG 卡全部用 `report.target_impact`；`--target 2` 全文无 `−5%`/`5% price impact` | `report.py`；`TargetAndMoneyTests`（2 条） |
| ⑫ | C | 微额显示为零 | 表格单元统一走 `money()` → `$0.0004` 显示 `<$1`，`0.0` 仍为 `$0` | `report.py::_money_cell`；`TargetAndMoneyTests`（3 条） |
| ⑦ | A | 超出梯度沿用末档成本、外推被称为 bound | `Depth.kind` 三态：`measured` / `lower-bound`（`≥`，最大档仍在阈值内）/ `estimate`（`~`，CPMM 形状外推）；正文、表、卡、headline 全部按 kind 措辞 | `models.py::Depth.kind`、`depth.py`；`DepthKindTests`（5 条） |
| ⑭ | A | 同 symbol 异 mint 的 diff 误配 | `diff` 以 mint 为键；同 ticker 多 mint 时标签带 mint 前缀；JSON 带 `matched_on: mint` | `cli.py::cmd_diff`；`DiffByMintTests` |
| ⑧ | B | 宣传 token_snapshot，流水线未调用 | 删除 `CoinGecko.token_snapshot` 及解析函数、README 行 | `providers/coingecko.py`；`AdvertisedOnlyTests`（3 条） |
| ⑨ | B | 无 key 时未先试 CG | 无论有无 key，token 池清单先问 Coingecko；401 记进证据并写明 fallback | `pipeline.py::_read_pool_list`；`CoingeckoFirstWithoutKeyTests`（3 条） |
| ⑬ | B | 供应量未参与 per-wallet，与文档不符 | 文档改为：supply 只用于 `TVL / float value`；per-wallet 来自池子自身的 txns | `README.md` §6、`docs/METHOD.md` §2、`CHANGELOG.md`；`AdvertisedOnlyTests` |

## A.2 复现命令与结果

```text
$ python3 -m unittest discover -s tests -t .
Ran 305 tests in 8.7s
OK

$ ./run.sh          # 连跑两次
demo_output/report.md    34bdc793ee2ae43bb5568e2dd25b1959   （两次一致）
demo_output/report.json  12295026ddb2cde808bd5ce94ba0242e
demo_output/card.svg     537d17a163cbbade677192219cd0d9c7
```

**①/④ 的现场**（离线快照只有一页池清单）：

```text
| **STONK** | $122.65M § [E56] ‡ | $1.89M § [E57] [E58] | $90,401 [E70] | 4.8% [E70][E57] | $23.24M § [E59] | 257× | 79 |
| **ANT**   | $6.46M § [E74] ‡   | $5.66M § [E75] [E76] | $1.29M [E87] | 22.8% [E87][E75] | $41.97M § [E77] | 32× | 30 |
§ the token's pool list or one of its pool fields was incomplete this run; its TVL and volume are floors (`≥`), not complete totals.
```

headline 同时给出两种覆盖率，并点名 floor：

```text
5 of 5 tokens have a readable cash-quoted TVL — $8,066,991 in all — and 5 of 5 have an
exit-depth figure; across the 5 where both were read, only $1,392,926 of that $8,066,991
can leave before a 5% drop (17.3%), and the median token lets you out with $4,400.
The TVL and volume for STONK and ANT are floors: a pool field or a page of the token's
pool list was missing, so those sums are lower bounds, not complete totals.
```

**④ 的真网现场**（2026-12-06 08:18Z，`scan --live --symbol STONK`，产物在
`live_output/v5-stonk-pagination/`）：

```text
! STONK: Coingecko pool list answered 429 rate limited; GeckoTerminal used
! STONK: the token's pool list was not read to the end (page 2 of the token's pool
  list answered 429 rate limited); TVL and volume are floors over the 20 pool(s)
  that were read, not complete totals
```

同一分钟的前一次真网运行读到了 **2 页（40 个池）**才在第 3 页被 429 拦住——这说明 STONK 的
池清单确实不止一页，v4 的「首页非空即完整」在真网上是错的，v5 的 floor 标注是对的。
（真网 429 是公开额度限制，不是代码问题；本轮不领 key、不改部署。）

**⑭ 的现场**（同 ticker、不同 mint）：

```text
$ python3 -m soundings diff a.json b.json
token                depth before    depth after    change
STONK mintAA               $1,000         $2,000   +100.0%
STONK mintBB              $50,000            n/a       n/a
```

## A.3 分项说明（不含分数）

| 维度 | v5 改动（可复现依据） |
|---|---|
| A. Usefulness | ⑦ 的下界/估计三态已落到正文、表、卡与 headline；⑭ 按 mint 对齐 |
| B. Coingecko data at work | ⑨ 无 key 也先问 CG 并记录 401；⑧ 删掉未调用端点；⑬ supply 口径改写 |
| C. Execution & honesty | ①–⑥、⑩–⑫ 全部有对应代码 + 回归测试；分页上限 4 页是设计选择，已在 METHOD 写明 |
| D. Solana integration | 未改动，且未发现新增问题 |
| E. Design & demo | 未改动 |

> 以上只是逐项依据，不是分数；最终以独立评委为准。

## A.4 仍未解决 / 明确不做

- **池清单最多读 4 页（80 个池）**：这是为实时限流做的上限。超过 4 个满页的代币会被标
  `§`（floor），不会假装完整。分页本身没有上限，上限是「本次运行愿意花多少请求」。
- **离线快照只有一页**：所以 demo 里 STONK/ANT 是 floor。这不是缺陷，而是快照的边界；
  `scan --live` 会真的翻页。演示因此比 v4 更保守，而不是更好看。
- **深度仍来自单档报价插值**：Jupiter 每档独立路由，真实拆单可能更好；这是保守方向。
- **未 push、未改线上部署**：按任务要求，交付物是本地工作树 + 压缩包。

## A.5 真网源检查（2026-12-06 08:2xZ，无 key）

```text
$ python3 -m soundings verify --live
Soundings 0.5.0 · mode=live · key=no
  coingecko onchain ok   https://api.coingecko.com/api/v3/onchain/networks/solana/new_pools
  coingecko markets ok   https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&ids=solana,bitcoin
  geckoterminal  ok      https://api.geckoterminal.com/api/v2/networks/solana/pools?page=1&sort=h24_volume_usd_desc
  jupiter        ok      https://lite-api.jup.ag/price/v3?ids=DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus
  solana-rpc     ok      https://api.mainnet-beta.solana.com
```

这一条同时印证 ⑨：**没有 key 时 Coingecko onchain 也可能是 200**。既然它会答，就没有理由
「只在有 key 时才先问它」；现在的顺序是无条件先问、拒绝就记录并回退。

---

# 附录 B — v6：对 v5 复测（HOLD）六组修补的逐条回应

**审阅输入**：`memory/clones/058f4f16-edu/pickle/2026-12-06-1741/received/0-REPORT-v5-review.md`
（v5 独立复测 + 星馳 10 轮分段盲审，结论 HOLD；其 §5 给出六组最小修复集）。
**本轮目标**：一次做完 6 组 + §2/§3 全部真问题，并把真网证据换成 0.6.0 产物。
**边界**：未 push、未动线上部署、未领 key；所有探针都在本地 fixture 副本上做。

## B.0 结论

| 项目 | v5（复测） | v6（本轮） |
|---|---|---|
| 测试数 | 305 | **354**（新增 `tests/test_v6.py` 48 条 + 1 条真网 bug 回归） |
| 覆盖率 | 91% | **92%**（`coverage --source=soundings`） |
| 离线 demo | md5 `34bdc793…` | md5 **`9da91eb83d04e7ea9ff66a084dddafbe`**，两次运行与 committed 逐字节一致 |
| 真网证据 | `live_output/` 是 0.4.0 产物 | **0.6.0 真网重跑（2026-12-06T10:08:00Z）**，分页失败逐页入表 |
| 六组修补 | 0/6 | **6/6**，逐组见 B.2 |

一句话：v5 抓到的三类新问题（深度只取首个跨线、可换参数的文案/取整失真、出处表与分页失败对不上）
以及 §2 里只修一半的 ①②④⑦⑩⑫，本轮全部改到「正常操作下可复现」这一层，并把每一条钉成测试。

## B.1 六组对照

| # | 组 | 改动位置 | 验收 |
|---|---|---|---|
| 1 | 出处归属与分页失败入表 | `pipeline.py::_read_pool_list` / `_record_skipped_page` | `test_v6.PoolListAttributionTests`（7 条） |
| 2 | 实测/估算/缺测标示统一 & 微额 | `models.Depth.__post_init__`、`metrics._yield_bound`、`report.py`、`format.py` | `test_v6.MissingReserveTests` / `LabelAndMicroAmountTests`（12 条） |
| 3 | 实收/跌幅口径 | `metrics.headline`、`report.py`、`amm.py`、`docs/METHOD.md §1` | `test_v6.ImpactWordingTests`、`test_amm`（3 条） |
| 4 | `depth_at` 首跨线、`--position` 超梯、web 三处 | `depth.py`、`metrics.position_cost`、`web.py`、`providers/*` | `test_v6.FirstCrossingTests` / `PositionBeyondLadderTests` / `WebPlumbingTests`（8 条） |
| 5 | 下界、缺值、漏页结论 | `metrics`、`report`、`pipeline`、`cli.cmd_diff` | `test_v6.LowerBoundAndFloorTests` / `DiffTests`（9 条） |
| 6 | 门槛取整与文案夸张 | `format.target_pct`、`report.py`、`cli.py`、`web.py`、README/METHOD/DEPLOY/submission | `test_v6.ThresholdPrecisionTests` / `CopyTests` / `StrictExitTests`（9 条） |

## B.2 逐组现场

### 1. 出处归属与分页失败入表

- 回退到 GeckoTerminal 时，`pools.*` 的 label / source / endpoint / status 全部取自 **实际产生这批数据的那次请求**；
  Coingecko 的失败另占 `pools_cg.*` 一行，source/endpoint/status 也取自失败请求本身（不再硬编码路径）。
- 续页失败（page 2 429 / 未录制）各自成列：`pools_cg.<slug>.pN` 或 `pools.<slug>.pN`，label 里带页码与来源，
  并出现在 `§Gaps and refusals`（值 None 或状态非 200 即入表）。
- 真网副作用：同一 token 两个源都拒绝时，旧代码把两条拒绝都写进 `pools_cg.<slug>`，
  触发 `DuplicateEvidence` 让整次运行崩溃——本轮真网跑出来的 bug，已修并加回归
  `test_both_sources_refusing_page_one_is_not_a_duplicate_key_error`。

```text
$ python3 -m soundings demo --out demo_output        # 离线：未录制的第 2 页
| [E53] | STONK pool list, page 2 (fixture) | not recorded | page 2 of the token's pool list answered not recorded ... |
| [E72] | ANT pool list, page 2 (fixture)   | not recorded | ... |

$ python3 -m soundings scan --live --out live_output # 真网：第 2/3 页 429
| [E54] | STONK pool list, page 2 (geckoterminal) | 429 rate limited | page 2 of the token's pool list answered 429 rate limited ... |
| [E74] | ANT pool list, page 3 (geckoterminal)   | 429 rate limited | page 3 of the token's pool list answered 429 rate limited ... |
```

出处表同时补了 `Fetched (UTC)` 栏（N6），正文「at the timestamps in the provenance table」现在有表可指。

### 2. 实测 / 估算 / 缺测统一 & 微额

- **整份池清单没有任何 reserve** → `reported_liquidity_usd` / `cash_liquidity_usd` 都是 `None`（n/a），
  不再出现 `$0`，也不再印「the indexer lists this token's pools at $0 reserve」；真 0.0 仍按测量处理
  （`test_a_genuine_zero_reserve_is_still_a_measurement`）。
- **缺价导致无 ladder**：token 段不再整段跳过钱包，输出「持有 N 颗，美元价值 n/a（不是 0）」。
- **有余额无 cost** → `n/a`，不再 `0 bps`。
- **`Depth(method="measured")` 必须有上下界报价**，否则构造即报错（`bounded` 不再是无证据的宣称）。
- **SVG 卡**对下界/估算加 `≥` / `~`，页脚不再写「measured, not modelled」。
- headline 中位深度、flow 表 `volume_per_trader_usd`、出处表数值统一走 `money()` / `sig()`
  （`<$1`、`1e-06`），消灭 `$0` / `0.0000` 假零。

```text
$ # 把 Solve 唯一那个池的 reserve_in_usd 删掉后
This token's exit depth was measured ($4,400 at a measured price impact of ≤5%), but its
cash-quoted TVL was not readable this run ..., so no depth-yield ratio is claimed.
The TVL for Solve is unknown, not zero: the token's pool list was read and no pool in it
reported a reserve.
```

### 3. 实收 / 跌幅口径

- 主句、表头、findings、卡片、limitations、送件稿统一为 **「at a measured price impact of ≤X%」**，
  全文不再把冲击率写成「before a X% drop」。
- `amm.py` 的 `impact` 定义改成与 Jupiter 相同（成交价相对中间价的折价，`S/(Q+S)`），
  其「5% 冲击 ≈ 平衡池 TVL 的 2.6%」上限不再与实测 yield（Solve 2.2%）自相矛盾；
  `docs/METHOD.md §1` 明说两者关系（成交后价格跌幅约 2 倍）。

```text
$ python3 -m soundings demo --symbol Solve
Soundings · ... · target ≤5% price impact
> The median token in the desk lets $4,400 be sold at a measured price impact of ≤5% ...
```

### 4. 首跨线、超梯与 web

- `depth_at` 扫完全部区间取最大安全尺寸；非单调路由下返回 $1,000 并标 lower-bound（原来卡在 $50 却标 measured）。

```text
QuotePoint(10,1%),(100,10%),(1000,2%), target 5%
→ depth 1000 lower-bound above-ladder
  "the $1,000 quote was still inside the 5% impact target, although a smaller sale ($50)
   crossed it — the router's curve is not monotone here ..."
```

- `--position` 超出最大阶梯：`≥9,674 bps ... (beyond the ladder)`，不再印精确 bps；
  `position_cost_kind` / `cost_kind` 进 JSON。
- web：扫描结果页的 JSON 链接绑到 `/api/scan?mint=<刚扫的 mint>`；429 的 `Retry-After` 取一小时窗口内真实剩余秒数；
  非 JSON 的 HTTP 200 在 provider 层转成 `0 no data` + "unreadable payload"（CoinGecko / Jupiter / RPC / GT 一致），
  不再冒 `ValueError` traceback。

### 5. 下界、缺值与漏页

- 分母是 floor → yield 标 `≤`（真 TVL ≥ 已读之和，真比率 ≤ 显示值）；`Depth.kind` 为 lower-bound 时标 `≥`；
  两者叠加以 `≤` 为主并在脚注说明。METHOD §4 的方向已改正。
- headline 对含 floor 币的比值改用 **「at most 17.3%」** 并加一句「ratio is an upper bound because ...」，
  § 币的 yield 不再出现在确定语句里（表内仍是 `≤4.8%` / `≤22.8%`）。
- 单币 lower-bound 改「at least $X」，不再「only $X」。
- `unique_traders_24h` / `trades_24h` 跨池求和：任一池缺值 → `None` + note，不再 `or 0`。
- 刚好 4 个满页：措辞改为「all 4 pages ... were full; whether the token's list ends there was not established」，
  不再断言「the list continues」。
- `diff`：目标冲击率不一致直接拒跑（exit 1，除非 `--allow-different-targets`）；缺 mint 回退 symbol 时
  每行 `matched_on` 与整体 `matched_on` 都写明，同 symbol 歧义不参与相减。

```text
$ python3 -m soundings diff a.json b.json
soundings: these reports used different impact thresholds (5% vs 2%); a depth change
between them is not a time change.
```

### 6. 门槛取整与文案

- 全部门槛显示走 `target_pct()`：`--target 2.5` → `≤2.5% price impact`，`--target 0.3` → `≤0.3%`，
  dashboard 卡片同步（不再 `round(100*target)`）。
- `_findings` 里的「5% exit depth」改读 `report.target_impact`；「every pool the indexer will serve」已从报告删除，
  送件稿删掉未调用的 `/tokens/{address}` 与「bound」措辞。
- README / METHOD / 送件稿与 flow 表对齐 STONK：单池 97.2%，off-quote 98.4%；`getTokenSupply` 称 **total supply**
  而非 float；`volume_weighted_depth_yield` 更名 `depth_to_cash_yield` 并注明算式（Σ depth ÷ Σ cash TVL，非成交量加权）。
- `--strict` 对 0-token 报告返回 3；`DEPLOY.md` 的 nginx 范例改为**覆写** `X-Forwarded-For` / `X-Real-IP`。

## B.3 §2/§3 其余条目对照

| 条目 | 状态 | 证据 |
|---|---|---|
| N1 首跨线 | 修 | `depth_at` 取全部区间最大值 + 非单调回归 |
| N2 超梯精确 bps | 修 | `≥ ... (beyond the ladder)` |
| N3 全缺 reserve 印 $0 | 修 | 见 B.2-2 |
| N4 门槛取整 | 修 | 见 B.2-6 |
| N5 分页失败不入表 | 修 | 见 B.2-1 |
| N6 出处表无时间戳 | 修 | `Fetched (UTC)` 栏 |
| N7 单币「only」 | 修 | `at least` |
| N8 SVG 无标记 | 修 | `≥`/`~` + 新页脚 |
| N9 人数 `or 0` | 修 | `_sum_if_complete` |
| N10 `0 bps` | 修 | `n/a` |
| N11 JSON 链固定 `/api/report` | 修 | `/api/scan?mint=` |
| N12 `Retry-After` 600 | 修 | 窗口剩余秒数 |
| N13 非 JSON 200 崩 | 修 | provider 层转 failed read |
| N14 diff 不校验 target / 缺 mint | 修 | 拒跑 + matched_on |
| N15 METHOD §4 方向 | 修 | `≤` + 正文改写 |
| N16 文案夸张 | 修 | 见 B.2-6 |
| N17 98% vs 97.2% | 修 | README 分开写 97.2%（单池）/ 98.4%（off-quote） |
| N18 总供给称 float | 修 | total supply / supply value |
| N19 `--strict` 空报告 | 修 | exit 3 |
| N20 冲击 ≠ 跌幅 | 修 | 见 B.2-3 |
| N21 4 满页「continues」 | 修 | 见 B.2-5 |
| N22 `volume_weighted_*` 名不副实 | 修 | `depth_to_cash_yield` + 说明 |
| N23 `Depth` 不变量 | 修 | `__post_init__` |

## B.4 验证数据

```text
$ python3 -m unittest discover -s tests -t .
Ran 354 tests in 13.0s
OK

$ python3 -m coverage run --source=soundings -m unittest discover -s tests -t .
TOTAL   2529   211    92%

$ python3 -m compileall -q soundings tests          # 通过
$ python3 -m ruff check --select=E9,F63,F7,F82 soundings tests   # All checks passed
$ ./run.sh 两次 → report.md md5 9da91eb83d04e7ea9ff66a084dddafbe（与 committed 一致）
```

真网（2026-12-06T10:08:00Z，无 key，`scan --live`）：

```text
Soundings 0.6.0 · live data · target ≤5% price impact
5 of 5 tokens have a readable cash-quoted TVL — $6,357,105 in all — and 2 of 5 have an
exit-depth figure; across the 2 where both were read, only $951,216 ... (at most 15.0%)
STONK  $2.84M §  $1.54M §  $118,610  ≤7.7%
ANT    $5.65M §  $4.81M §  $832,606  ≤17.3%
Solve/Buffett/Qern：池子已死（reserve < $1），Jupiter 无路由 → TVL/深度均如实 n/a
```

- 分页证据：STONK 第 2 页、ANT 第 3 页各 429，逐页入 §Gaps；ANT 实读到 2 页 40 池。
- 同一轮里 Coingecko 的 401（token pools）与 429（universe / new_pools）也都留在账本里。

## B.5 仍未解决 / 明确不做

- **池清单最多读 4 页（80 池）**：仍是设计上限；超出即标 `§` floor，不假装完整。
- **单档报价插值**：Jupiter 每档独立路由，真实拆单可能更好；方向保守，维持。
- **演示视频仍是 v5 录制**：本轮未重录（清单未要求，且脚本可复跑 `scripts/make_demo_video.py`）。
- **未 push、未改线上部署**：按任务要求，交付物是本地工作树 + 压缩包；线上仍是旧版，需 @edu 另行部署。

---

# 附录 C — v6.1：对 v6 实修清单（G1–G6）的逐条回应

**依据**：`0-soundings-v61-fixlist.md`（v6 盲审结论 HOLD）。
**版本**：`0.6.0` → **`0.6.1`**（`soundings/__init__.py`）。
**范围**：只做清单 G1–G6 与清单明列的「不要动的地方」；未加新功能、未领 key、未 push、未改线上。
**测试**：354 → **380**（新增 `tests/test_v61.py` 26 条：G1×4、G2×5、G3×4、G4×4、G5×4、G6×5），
`unittest discover` 全绿；`coverage --source=soundings` **92%**（与 0.6.0 持平）。
本附录只列改动与可复现证据，**不放自评分数**。

## C.1 逐条对照

| 清单项 | 改了什么（文件·函数） | 钉死的测试 | 现场证据 |
|---|---|---|---|
| **G1** 插值与实测分开 + 最大实测点 | `depth.py::depth_at` 交会点改 `method="interpolated"`，并在每个 `Depth` 上带 `measured_safe_usd/impact`、`next_rung_usd/impact`；`models.py::Depth` 接受新 kind、`describe()` 新分支、`to_dict()` 输出四个新字段；`metrics.py::depth_claim` 统一措辞；`report.py` 新增「Where each interpolated depth sits」表与逐币一行、卡片/`web.py` 同步；`docs/METHOD.md §1/§3`、`README §3`、`submission` 同步 | `test_an_interpolated_crossing_is_not_labelled_measured`、`test_the_largest_measured_safe_rung_is_reported_next_to_the_interpolated_depth`、`test_a_quote_outside_the_target_is_not_called_the_largest_safe_sale`、`test_headline_no_longer_claims_the_size_itself_was_measured` | 真网 0.6.1（`2026-12-06T11:08:53Z`）：STONK `$133,801`，两端 `$100,000 [3.73%]` / `$300,000 [11.27%]`，**最大实测点 `$100,000`**；ANT `$882,167`，两端 `$300,000 [1.25%]` / `$1,000,000 [5.88%]`，**最大实测点 `$300,000`**。离屏 demo：Solve `$4,400`，两端 `$3,000 [3.64%]` / `$10,000 [9.87%]`，最大实测点 `$3,000` |
| **G2** 缺测/空交集 → `null`，不变 0 | `metrics.py::aggregate` 全部总量与中位数无样本时 `None`，新增 `median_depth_samples` 等三个计数；`total_basis_including_unmeasured_usd` 任一 token reported 未知即 `None`；`models.py::Aggregate` 字段改 Optional、`to_dict()` 输出 `null`；`report.py` 卡片「of an unknown reported TVL (not zero)」、含插值/估算的总和标 `~`（绝不 `≥`）、`n/a §` 保留 `§`、Provenance 前言改成实话；`metrics.py::_yield_bound` 新增 `unknown-direction`，`_ratio_text`/`_headline_qualifiers` 输出「between X% and unknown」；`headline` 空交集分支不再写 `$0`（并修掉 `total_basis_liquidity_usd=None` 时的比较崩溃） | `test_a_report_with_no_measurement_serialises_null_not_zero`、`test_an_empty_intersection_does_not_print_zero_percent`、`test_a_floor_denominator_with_a_lower_bound_numerator_is_not_an_upper_bound`、`test_a_totals_markan_estimate_is_not_a_lower_bound`、`test_an_unknown_reported_tvl_card_does_not_say_zero` | 全缺测样本：JSON 八个字段 `null`，`card.svg` 无 `$0`；`A` 只有 TVL、`B` 只有深度时 headline 不含 `$0`／`0.0%`；floor 分母 + lower-bound 分子 → 表内「between X% and unknown」 |
| **G3** 多页成功入表 + 跨页去重 | `pipeline.py::_read_pool_list` 每成功一页写 `pools.<slug>.pN`（`note="page read"`），`_PoolList.page_refs` 汇总后由 `pools.<slug>` note 打印「pages read: p1 [E..], p2 [E..]」；新增 `_dedupe_pools`（按 `(source, address)` 保留首次出现）并写 warning/note「N duplicate pool row(s) across pages counted once」；`_measure_token` 的 universe 兜底改为 `token.mint in (p.base_mint, p.quote_mint) and p.base_mint != p.quote_mint`，note 标「sighted with the token on the quote side」；三处 `/price/v3` 文案改「returned a row without a usable price」 | `test_every_successful_page_has_an_evidence_row`、`test_a_pool_repeated_on_page_two_is_counted_once`、`test_the_front_page_fallback_sees_a_pool_where_the_token_is_the_quote_side`、`test_a_price_row_without_a_usable_price_is_not_called_missing` | 真网 0.6.1 STONK / ANT 的 `pools.<slug>.p1`（200，20 池）与 `.p2`（429）各一列，`pools.<slug>` note 列出两页 ref；重跑后 TVL 与单页一致（重复池只算一次） |
| **G4** Solana 数量与 RPC 错误 | `solana_rpc.py` 新增 `_token_amount()`：先 `amount`/`decimals`，再 `uiAmount`，全缺回 `None`；三个 parser 与 `_parse_owned`（任一未知即 `None`）改用它；`_call()` 收到 HTTP 200 + JSON-RPC `error` 时 `status=0`、记录 error 文本；`cli.cmd_verify` 按 `status == 200` 计失败并打印 error | `test_ui_amount_null_falls_back_to_raw_amount_and_decimals`、`test_a_missing_quantity_is_none_not_zero`、`test_a_json_rpc_error_at_http_200_is_a_failed_read`、`test_verify_exits_non_zero_when_a_chain_read_fails` | `uiAmount=null` + `amount`/`decimals` 的 supply/最大账户/持仓三条路径都回真实数量；JSON-RPC error@200 → `supply()` status 0、`verify` 退出码 1、输出不是 `ok` |
| **G5** 报价量与标记对齐 + 单币坏阶梯容错 | `jupiter.py::Jupiter.quote`：`amount == 0` 直接回 `NoQuote`（status 0，不发送）；`effective_usd` 与请求额差 >1% 时以 `effective_usd` 作为 `QuotePoint.size_usd` 并写 `request_note`（pipeline 写进 ledger note）；`format.size_key()` 取代 `int(size)`/`{size:g}`（`100.1`/`100.9` 不再撞键，`1,000,000` 不会变 `1e+06`）；`pipeline.py::_measure_token` 用 `try/except NoQuote` 把坏阶梯降为该币 `depth=None` + warning | `test_the_requested_size_is_the_size_actually_sent`、`test_a_size_smaller_than_one_token_is_refused_not_relabelled`、`test_a_token_whose_quotes_are_all_unusable_does_not_kill_the_report`、`test_fractional_ladder_sizes_do_not_collide_in_the_evidence_ledger` | $200 / price $300 / decimals 0 → 标签 `$300` + note「requested $200.00, sent 1 token(s) = $300.00」；$100 → status 0「nothing to send」；Solve 八档全 100% 冲击时其余四币照出 |
| **G6** 文案、取整、转义 | `report.py::_findings` churn 三段式（`≥1000` thousands / `≥100` hundreds / 实际倍数），深度与 yield 标记（`~`/`≥`/`at most`/between）沿用；`metrics.py::desk_note` 依当次 `volume_24h_usd`/reserve 生成，`desk.py` 的 Qern 静态 note 改为「入选理由」而非行情断言；`format.pct_ceil()/pct_floor()`，`≤` 上界一律外取（`0.228286 → ≤22.9%`）；`format.md()` 转义 `\|`、换行、`[`、`]` 并套到表/清单里的 symbol、route、pool 名；README §3 三句改成样本限定 + `≤5% price impact` + 「at least」（送件稿同步） | `test_churn_wording_matches_the_number`、`test_the_desk_note_is_generated_from_the_snapshot`、`test_an_upper_bound_percentage_is_rounded_outward`、`test_a_symbol_or_route_containing_a_pipe_cannot_break_the_table`、`test_findings_keep_the_depth_and_yield_markers` | 26× → 「26× its own depth per day」（无 thousands）；9,770× → 「thousands of times」；volume 0 → 「no 24h volume in this snapshot」；`EV\|IL`、`A\|B` 不再撑破表格 |

## C.2 与清单措辞不同的三处（理由与证据）

1. **`measured_safe_usd` 的取值口径**：清单举例「真网 STONK 会 $100,000、$100k 5.48%」。本实现取「实测冲击 ≤ 目标的最大档」：真网 0.6.1 的 STONK $100k 是 **3.72%**（在目标内）→ `$100,000`，与清单预期**一致**；但**离线快照**里 STONK 的 $100k 是 **5.48%**（已超 5%），所以离线报告如实写 `$30,000`（1.85%）而不是 `$100,000`——把超标的档叫「安全点」正是这轮要消灭的那类标签。测试 `test_a_quote_outside_the_target_is_not_called_the_largest_safe_sale` 钉死了这一点。
2. **多币 headline 不再塞一个 `$X`**：单币句给出具体金额（「…the largest sale actually quoted inside the target is $3,000」）；五币句改为「interpolated between measured quotes (…ratio…)，each token's largest sale actually quoted inside the target is listed under the desk」，因为一个总额旁的单一 `$X` 会被读成整桌的最大实测点。每币的 `$X` 在 desk 下方的表与各币段落里逐行给出。
3. **`size_key()` 而非 `f"{size_usd:.2f}"`**：清单建议的 `.2f` 会把 `1000` 变成 `1000.00`，与已录 fixture 键 `jup.quote.solve.1000` 不再匹配；`size_key()` 对整数给 `1000`、对小数给 `100.1`，既避免撞键也不破坏离线重放。另：`Depth.bounded` 对 `interpolated` 仍为 `true`（「两端都有实测报价」这个含义不变），JSON 的 `kind` 才是区分实测/插值的字段。

## C.3 按清单要求重跑的结果

```text
$ python3 -m unittest discover -s tests -t .
Ran 380 tests in 15.5s
OK
$ python3 -m coverage run --source=soundings -m unittest discover -s tests -t .
TOTAL   2781   227   92%
$ ./run.sh demo        # 连跑两次
report.md    e61c5c186d818996f363ef837c60e419
report.json  d91f45a33cc8611a78739eb1f357ecdb
card.svg     0f318dd491e56be373f6af352ddaa38d   （两次逐字节一致）
$ ./run.sh scan --live --out live_output
Soundings · 2026-12-06T11:08:53Z · live data · target ≤5% price impact
STONK  $2.99M §  $1.62M §  $133,801 的深度；最大实测点 $100,000（3.73%），下一档 $300,000 为 11.27%
ANT    $5.59M §  $4.84M §  $882,167 的深度；最大实测点 $300,000（1.25%），下一档 $1,000,000 为 5.88%
STONK/ANT 第 2 页各 429，逐页入 §Gaps；`pools.<slug>` note 列出 p1/p2 两个 ref
Solve/Buffett/Qern：池子已死（reserve < $1，volume 0）→ 深度 n/a，TVL 如实「<$1」
```

## C.4 「不要动的地方」核对

- `_record_skipped_page`：未改（只新增了成功页的同类证据行）。
- `_clean()`／`depth_at()` 的「扫全区间取最大」与 `lower-bound`／`estimate` 分支：逻辑未改，只给返回的 `Depth` 加字段、把交会点 kind 改名。
- 缺 reserve → `None` + `unknown, not zero`：未改。
- `--target` 全链路：未改；`test_v6` 的 2／2.5／0.3 用例仍绿。
- `_client_key` 与 `DEPLOY.md`：未改。

## C.5 仍未解决 / 明确不做

- **池清单仍最多读 4 页**：设计上限，超出即 `§` floor（与 v6 相同）。
- **真网 live_output 会随节流变差**：本轮重跑期间 Coingecko/GeckoTerminal 多次 429，同一份 0.6.1 代码三次真网结果的深度各不相同（STONK `$132,490` / `$134,392` / `$133,801`）；交付的 `live_output/` 是最后一次 `11:08:53Z` 的完整一跑（STONK、ANT 的池清单与阶梯都读到了），页面上的每一次 429 都在 §Gaps 里，没有用旧数字补。
- **未 push、未改线上**：`main` HEAD 仍是 v3 时代的 `5baf8cc`；线上部署仍是旧版，由 @edu 决定是否部署。

---

# 附录 D — v6.2：对 v6.1 实修清单（H1–H6）的逐条回应

**依据**：`0-soundings-v62-fixlist.md`（本輪獨立複測＋星馳 `gpt-6.1-sol` 盲審，结论 HOLD）。
**版本**：`0.6.1` → **`0.6.2`**（`soundings/__init__.py`）。
**范围**：只做清单 H1–H6 与清单明列的「不要动的地方」；未加新功能、未领 key、未 push、未改线上部署。
**测试**：380 → **415**（新增 `tests/test_v62.py` 35 条：H1×6、H2×7、H3×6、H4×5、H5×3、H6×8），
`unittest discover` 全绿；`coverage --source=soundings` **92%**。
本附录只列改动与可复现证据，**不放自评分数**。

## D.1 逐条对照

| 清单项 | 改了什么（文件·函数） | 钉死的测试 | 现场证据 |
|---|---|---|---|
| **H1-1** `≥` 用四舍五入 | 新增 `format.money_floor()` / `dollars_floor()`（向下截断）；`report._depth_text` / `_depth_marked` / `_depth_headline` / 卡片 / `web._card` 的 `≥` 全部改截断；desk 与 card 的 `≥` yield 改 `pct_floor`；headline 的 "at least" 与 findings 的 "at least" 同理 | `test_a_lower_bound_percentage_is_rounded_down`、`test_a_lower_bound_yield_in_the_desk_is_truncated` | `pct_floor(0.2286)→22.8%`、`money_floor(100.6)→$100`；`≥22.8%` 不再写成 `≥22.9%` |
| **H1-2** 缺页钱包加总仍叫 ceiling | `report` Flow 段按 `token.pools_complete` 拆两句：完整 → 原句；缺页 → 「wallet counts over the pools read — **not a ceiling** … trades and volume per wallet are not bounds either」，并点名 STONK/ANT 与页数 | `test_a_wallet_count_over_unread_pages_is_not_called_a_ceiling` | demo 与 0.6.2 真网报告均出现「For STONK and ANT … not a ceiling」；单币完整样本仍写 ceiling |
| **H1-3** 偶数笔中位数借用单币 bracket | `aggregate()` 只在奇数笔取 `representative_depth`，并新增 `depth_kinds`；`headline` 偶数笔用 `desk_phrase(depth_kinds)`；`_findings` 偶数笔写「median of N tokens, each marked in the desk」 | `test_an_even_sample_median_is_not_paired_with_one_tokens_brackets` | 两币样本：`representative_depth=None`，headline/findings 不含任一枚的 `$400` 安全点 |
| **H1-4** 跨币不确定互相抵消 | `aggregate()`：`basis_floor` 非空 **且** `both` 内出现 lower-bound/estimate → `unknown_yield_symbols` 取整个交集（不必同一枚）；`_headline_qualifiers` 改为「desk ratio has no direction at all」，分别点名 floor 侧与 bound 侧 | `test_cross_token_floor_and_bound_make_the_ratio_directionless` | A floor + B lower-bound → 表内 `between X% and unknown`，headline 不再说「true ratio can only be lower」 |
| **H1-5** 多币 headline 一律写 interpolated | 新增 `metrics.desk_phrase(kinds)`；`headline` 开句与 `_findings` 首句都按样本 kind 集合生成；`leaves` 取 `at least`/`about`/`only` | `test_headline_does_not_say_interpolated_when_every_depth_is_an_estimate` | 两枚全 estimate → headline 无 "interpolated"，写 estimated；全 interpolated 的 demo 仍保留原句（`test_v6.test_no_rendered_sentence_calls_the_threshold_a_drop` 依旧绿） |
| **H2-1** 现金资产在 base 侧被漏 | `pipeline._measure_token`：`cash_pools = quote in MAJORS or (base in MAJORS and quote == token.mint)`；`cash.<slug>` note 写「N pool(s) hold the cash asset on the base side … count here too」 | `test_a_cash_asset_on_the_base_side_still_counts_as_cash_quoted` | base=SOL、quote=Solve 的池计入 cash（$250,000），off_quote=0，note 含 "base side" |
| **H2-2** cash 未知时 off_quote 写 0.0 | `models.TokenReport.off_quote_usd: float \| None = None`；pipeline 两侧任一未知即 `None`；`metrics.aggregate` 只汇总已知值；报告不印 `‡`、JSON 为 `null`、liq note 不再有 `$0` | `test_unknown_cash_tvl_does_not_print_zero_off_quote` | reported=50,000、cash=None → `off_quote_usd=null`，desk 行无 `‡` |
| **H2-3** 实测零警告被 `[0.0, None]` 触发 | 条件加 `len(known_reserves) == len(rows)` | `test_the_measured_zero_warning_needs_every_pool_to_have_a_reserve` | 两池 `[0.0, None]` → 无 "measured zero"，有 "reported no reserve" |
| **H2-4** volume 缺值把完整 TVL 变 floor | `TokenReport` 新增 `reserve_partial` / `volume_partial`；`liquidity_partial = reserve_partial or not pools_complete`；`_yield_bound` 只看 reserve/page | `test_a_missing_volume_does_not_turn_a_complete_tvl_into_a_floor` | 完整 TVL + 缺一个 volume → yield 不是 `upper`，TVL 格无 `§`，volume 与 churn 格有 `§` |
| **H2-5** 缺页没传到 churn / 集中度 / 卡片 | churn 格写 `257× §`；Top pool share 加 `§`；非现金占比 finding 补「over the pools read … floor too (§)」；卡片 `section_mark = " §" if reported is None or liquidity_partial`；卡片副标按 kind 写 `bounds and estimates marked ≥ / ~`；desk 脚注新增 Fragility「ranking only; inputs may be floors」 | `test_a_floor_page_marks_churn_concentration_and_the_card` | demo：`257× §`、`97.2% §`、SVG 内 `STONK §`；0.6.2 真网同样带 `§` |
| **H2-6** CG 200 空清单不回退 | `pipeline._read_pool_list`：CG 首頁 200 且 0 行 → 写 `pools_cg.<slug>`（value 0、note 说明）后 `continue` 问 GeckoTerminal | `test_an_empty_success_page_falls_back_to_the_other_indexer` | 空的 CG 200 下仍由 GT 得到 20 池；`pools_cg.solve`=0、note 含 "empty" |
| **H2-7** 超梯成本称 floor | `depth.cost_at()` docstring 改「extrapolation, not a proven floor」；position 栏 `≥` → `≈`（Markdown、web card、wallet 行），Limitations 同步 | `test_the_position_past_the_ladder_is_an_extrapolation_not_a_floor` | 报告出现 `≈… bps (beyond the ladder; an extrapolation)`，不再有 "a bigger sale can only cost more" |
| **H3-1** decimals 缺失猜 6 | `TokenRef.decimals: int \| None`；`token_from_mint` 未知即 `None`（`mint.<slug>.meta` 写明）；`_measure_token` skip ladder 并 warning「decimals unavailable; the ladder could not be sized」；`Jupiter.quote` 收到 `None` 直接 status 0 | `test_an_unknown_decimals_does_not_default_to_six` | 两个 indexer 都不知道的 mint → `decimals=None`、note「decimals unknown」，quote 不再发送 |
| **H3-2** Jupiter 搜索结果不核对 mint | `providers/jupiter.py::token()` 用 `next(row for row in payload if row.get("id") == mint)`；无匹配 → status 0 /「token search returned no row for this mint」 | `test_a_search_result_for_another_mint_is_not_accepted` | 返回另一 mint 的数组 → status 0、data None |
| **H3-3** symbol+mint 同币量两次 | `build_report` 新增 `_dedupe_tokens()`（按 mint 保留首次），`notes` 写「N duplicate token input(s) removed」 | `test_symbol_and_mint_for_the_same_token_are_measured_once` | `demo --symbol Solve --mint <Solve mint>` → 1 个 token、1 份 depth（0.6.1 时是 2 倍） |
| **H3-4** `--position` 接受 NaN/inf | `cli._settings`：`math.isfinite(...) and > 0`；`--target` 同样加 `isfinite` | `test_position_rejects_nan_and_infinity` | nan/inf/-inf 三种都 exit 1 并报错 |
| **H3-5** RPC 200 空 result 当成功 | `solana_rpc._call`：`result` 为 None/`{}`/`[]` → `status=0, error="empty result"` | `test_an_empty_rpc_result_at_200_is_a_failed_read` | `verify` 对该读回显示失败、退出码 1 |
| **H3-6** 缺 decimals 用量 0 | `_token_amount`：`amount` 只有在 `decimals` 存在时才除；否则退回 `uiAmount` | `test_missing_decimals_falls_back_to_ui_amount` | `{"amount":"12345","uiAmount":1.2345}` → 1.2345；有 decimals 时仍按 `amount/10^d` |
| **H4-1** `_money_cell` 无 key 照印数字 | `key not in ledger` → 返回 `n/a`；Flow 表逐行引用 `vol.<slug>` `pools.<slug>` `supply.<slug>`；Provenance 前言改成「Every headline figure and every desk-table cell carries a reference. Each row of the flow table cites …」 | `test_a_measurement_cell_without_a_ledger_key_is_not_printed_as_a_number`、`test_the_provenance_preamble_matches_what_is_actually_cited` | `_money_cell({}, "missing", 123)` → `n/a`；desk 与 flow 每行至少一个 `[En]`；前言不再有 "every table cell" |
| **H4-2** 「same snapshot」跨 8 分钟 | 新增 `report._request_window(ledger)`；market context 改「from the same recorded run (requests 05:26–05:35Z)」，live 用实际起讫 | `test_the_market_context_names_the_run_interval_not_a_snapshot` | 文本中 "same snapshot" 不再出现，换成实际区间 |
| **H4-3** universe evidence 写 p1 | `_load_universe` 记录 `last_ok`，返回 `source.gt.pools.p{last_ok}` | `test_the_universe_evidence_names_the_page_that_answered` | p1 429、p2 200 → evidence=`source.gt.pools.p2` |
| **H4-4** metadata fallback 不留痕 | `_resolve_mints(mints, gt, jup, ledger)` / `token_from_mint(..., ledger)`；desk / GT / Jupiter / unknown 四条分支各写 `mint.<slug>.meta` | `test_metadata_fallback_leaves_a_ledger_row` | Jupiter 分支 → `source=jupiter`、note「… from the Jupiter token search」 |
| **H5-1** 影片 0:41 文案 | `scripts/make_demo_video.py`：0:41 改「A $2,060 sale is where the router's price impact reaches 5%」；同片其余 `−5%` / "price drop" 一并改为 `≤5% price impact`；`docs/assets/soundings-demo.mp4` 用 0.6.2 产物重跑（135 s / 3.8 MB） | `test_the_demo_video_subtitle_names_the_impact` | 脚本内已无 "moves its price 5%" / "price drop"；影片由 `demo_output` + `live_output` 重新生成 |
| **H5-2** `/health` 无版本 | 版本常量升 `0.6.2`（`/health` 直接读 `__version__`） | `test_the_health_endpoint_carries_the_version` | 本地起服务实测 `{"ok":true,"version":"0.6.2",…,"mode":"offline"}` |
| **H5-3** README 与实档不一致 | `≤4.8%`、`98.5%`（1−1.89/122.65=98.459%）、live 段改 0.6.2 / 2026-12-06 11:47Z / page 2 of STONK's and page 2 of ANT's、测试数 415；Limitations 的 position 改 `≈` | `test_readme_matches_the_committed_live_run`（时间戳、页码集合、≤4.8%、98.5%、0.6.2 全部从 `live_output/report.json` 反查） | 本次 `scan --live` 的确只有 `pools.stonk.p2` / `pools.ant.p2` 为 429 |
| **H6-1** JUDGE_QA 两句不成立 | `:4` → 「Every offline command runs with no key and no network; the two `--live` commands below are the exceptions and say so.」；`:73` → 「No gap is filled silently: a depth that is not a measured crossing is printed `≥` or `~` and named as such.」 | `test_judgeqa_claims_match_the_renderers` | 两处旧句已删，新句与渲染器一致 |
| **H6-2** METHOD 理由错 / 缺 unknown-direction | §3.2 改「impact rises with size; the inverse (size at a given impact) is what we interpolate, and it is not linear in either space」；§4 补 `unknown-direction` 三条 | `test_method_explains_the_inverse_function` | 「both grow super-linearly」已删 |
| **H6-3** depth 模块自述与 estimate 矛盾 | 模块 docstring 改「nothing is passed off as a measurement … an estimate that is labelled `~` and named as one」；`curve_notes(quotes, depth)` 对单档 estimate 写「the depth is an estimate … (marked ~)」 | `test_the_depth_module_story_matches_the_estimate_branch`、`test_an_estimated_depth_is_not_called_a_bound_in_curve_notes` | 单档超目标 → curve note 不再说 "bound" |
| **H6-4** 第 4 点分母口径 | report「How it is measured」第 4 点改为「divided by the **cash-quoted TVL** — the pools a holder can sell into for SOL/USDC/USDT — after removing self-quoted pools」，并点明 reported 与它的 60 倍差距 | `test_v6.test_the_findings_follow_the_target`（既有）＋人工核对 | 报告正文不再说分母是「reported TVL 去掉同 mint 池」 |
| **H6-5** Fresh launches 全称句 | 句子改为由 snapshot 生成：「{thin} of the {with_reserve} that listed a reserve reported one under $1,000, and the smallest was {money}」，落款「Thin, but not empty.」 | `test_v62` 现场（`cg.new_pools`） | demo：6 of 20、最小 $5；不再写 "it starts empty" |
| **H6-6** 缺测摘要不点真因 | `_measure_token` 收集每个失败 rung 的 (status, error)，无任何 quote 时写 dominant 失败：「no usable quote rung: 8 of 8 rungs asked failed — {…"NO_ROUTES_FOUND"} (HTTP 400)」；`Jupiter.quote` 在非 200 时用 body 补 `error`（离线重放同样有原因） | `test_the_missing_depth_summary_names_the_quote_failure` | 0.6.2 真网 Solve/Buffett/Qern 三行 warnings 均点名 `NO_ROUTES_FOUND (HTTP 400)`（0.6.1 只说 401/429/价格） |
| **H6-7** `size_key` 撞键 / `md()` 未转义 `<` `>` | `size_key` 改 `f"{size:.8f}".rstrip("0").rstrip(".")`（整数仍是 `1000`，录制 fixture 键不变）；`md()` 增加 `&`/`<`/`>` 转义 | `test_two_near_identical_ladder_sizes_get_different_keys`、`test_markdown_escapes_angle_brackets` | `100.00001` 与 `100.00002` 键不同；`md("<b>")` → `&lt;b&gt;` |
| **H6-8** tiny target 抛 ValueError | `depth_at` 在 `upper.impact == low_impact`（含 0 被 floor 成 1e-9 后相等）时 `continue`，落回 measured rung；`cost_at`/`impact_at` 对相等值直接返回该值 | `test_a_tiny_target_does_not_raise` | `target=5e-12`、上档 1e-9 → 返回 `lower-bound`，CLI 不再 traceback |

## D.2 与清单措辞不同的三处（理由与证据）

1. **`size_key` 用 `.8f` 去尾零，而不是 `repr(size)`**：清单两种都允许。`repr(1000.0)` 会得到 `1000.0`，与已录制的 fixture 键 `jup.quote.solve.1000` 不再匹配，离线 demo 会整片「not recorded」。现在整数仍是 `1000`、小数保留到 8 位，既消除了 100.00001/100.00002 撞键，也不动 68 个录制文件。
2. **`liquidity_partial` 对「完全没读到池清单」的 token 仍为 False**：清单写 `reserve_partial or not pools_complete`。这类 token 的 `reported` 本来就是 `None`，TVL 格显示 `n/a`，`liquidity_partial=True` 只会让它多一个 `§`；保留 0.6.1 的行为避免动到 G2 已验收的「n/a § / n/a」区分。yield 方向仍严格由 `reserve_partial` 与 `pools_complete` 决定（`_yield_bound` 读的就是这个合成值）。
3. **超梯位置用 `≈`，不用 `*`**：`≈` 已是 `_depth_text` 之外唯一还在用的「非精确」符号家族（`~` 专给 estimate），读者一眼能看懂；`*` 需要额外脚注，而本报告已有三个脚注符号（`† § ‡`）。

## D.3 按清单要求重跑的结果

```text
$ python3 -m unittest discover -s tests -t .
Ran 415 tests in 15.0s
OK

$ python3 -m coverage run --source=soundings -m unittest discover -s tests -t .
TOTAL   2970   231   92%

$ ./run.sh demo          # 连跑两次，逐字节一致
report.md    a48dfe3ddc72386810af5eb52c740445
report.json  5946cbb629abd397eed7fc1a8aa3563c
card.svg     758f17e66bea426c0b15b8c06691cf14

$ python3 -m soundings scan --live --out live_output
Soundings · 2026-12-06T11:47:05Z · live data · target ≤5% price impact
5 of 5 tokens have a readable cash-quoted TVL — $6,454,496 in all — and 2 of 5 have an
exit-depth figure; across the 2 where both were read, only $1,056,874 … can be sold at a
price impact of ≤5% … (at most 16.4% of the liquidity) …
! Solve: no usable quote rung: 8 of 8 rungs asked failed —
  {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} (HTTP 400)
```

| 项目 | 0.6.1 | 0.6.2（本轮） |
|---|---|---|
| 测试 | 380 | **415** |
| 覆盖率 | 92% | **92%**（2970 语句 / 231 未覆盖） |
| demo md5 | `e61c5c18…` | **`a48dfe3d…`**，两次运行与 committed 一致 |
| 真网 | 11:08:53Z | **11:47:05Z**，STONK `$135,369`（safe `$100,000`，≤8.4%）、ANT `$921,505`（safe `$300,000`，≤19.1%） |
| 缺页证据 | STONK p2 / ANT p2 各 429（3 页尝试） | `pools.stonk.p2`、`pools.ant.p2` 各 429；每页独立入表 |
| 死池摘要 | 401/429 与 `/price/v3` | **`NO_ROUTES_FOUND (HTTP 400)` ×8**，三币逐一点名 |
| 影片 | v5 录制 | 0.6.2 重生成（135 s，3.8 MB）；线上页截图待 0.6.2 部署后重截 |

## D.4 「不要动的地方」核对

- G1 `kind="interpolated"`、`measured_safe_*`、两端报价、`test_v61` G1×4：全部仍绿。
- G2 空样本 `null`、卡片「unknown reported TVL (not zero)」、总和 `~` 不标 `≥`：`test_v61` G2×5 仍绿；本轮只把「跨币抵消」从单币推广到整桌。
- G3 每页 evidence、`pools.<slug>` pages read、跨页 `(source,address)` 去重：`test_v61` G3×4 仍绿（`_dedupe_pools` 未改）。
- G4 `uiAmount:null` → `amount/decimals`、JSON-RPC error@200 → `status=0`、verify exit 1：`test_v61` G4×4 仍绿；本轮新增「200 空 result」与「缺 decimals 退回 uiAmount」，不改原分支。
- G5 `amount==0` 拒报、`effective_usd` 标签、`NoQuote` 逐币隔离：`test_v61` G5×4 仍绿（`size_key` 只改小数位宽）。
- G6 churn 三段式、`pct_ceil`、desk note、`md()` 的 `|`／换行转义：`test_v61` G6×5 仍绿；`md()` 新增 `<`/`>` 不改变既有 `|` 行为。
- `_record_skipped_page`、`_clean()`/`depth_at()` 的扫全区间与 kind 分支、`--target` 全链路、`_client_key` 与 `DEPLOY` 的 XFF 覆写：未改（`depth_at` 只加了两个 `continue` 守卫，原有 case 由 `test_v6.FirstCrossingTests` 继续钉住）。

## D.5 仍未解决 / 待 @edu

- **线上部署仍是旧版**：`main` HEAD 与 `check.amerb.com/soundings/` 未动；0.6.2 的 `/health` 版本、首页文案与影片里的线上截图要等部署后才会一致。部署步骤仍是 `AUDIT §8.2`。
- **影片里的两张线上截图**（`docs/assets/live-desk.png`、`live-scan.png`）仍是 0.6.2 之前的页面，截图里的「before −5%」无法由本地脚本改写；本次已在 1:15 字幕注明，部署 0.6.2 后需重截并再跑一次 `scripts/make_demo_video.py`。
- **真网结果随节流变化**：同一份代码不同时刻跑出的 STONK/ANT 深度不同（0.6.1 三次为 `$132,490`/`$134,392`/`$133,801`，0.6.2 为 `$135,369`）；`live_output/` 存的是 `11:47:05Z` 这一跑，所有 429 逐条在 §Gaps 里，没有用旧数字补。
- **池清单仍最多读 4 页**：设计上限，超出即 `§` floor（与 0.6.0/0.6.1 相同）。

---

# 附录 E — v6.3：对 v6.2 复测实修清单（V0–V8）的逐条回应

**审阅输入**：`memory/clones/058f4f16-edu/pickle/2026-12-06-2022/received/0-soundings-v63-fixlist.md`
（v6.2 独立复测 + 三次盲审，结论均为 HOLD；其结论是「引擎、测试、确定性、真网都站得住，扣分全在送出去的决策面」）。
**本轮做法**：只做树内实修（V1–V8 + V0 中非部署部分的字幕/静态检查），不加新功能、不领 key、不 push、不动线上部署；
每一条都钉进 `tests/test_v63.py`。
**本附录不放自评分数与分数轨迹**：下面写的全部是可复跑的改动、命令和产物。

## E.1 逐条对照

| # | 清单原话（归纳） | 改动 | 证据（文件 / 测试） |
|---|---|---|---|
| **V0** | 影片 1:15 与线上页仍是「5% drop」 | 字卡/图表脚本改为「at a price impact of ≤5%」；`tests/test_v63.py` 静态扫描脚本、`docs/`、`demo_output/`、`live_output/`，禁止四个旧串 | `scripts/render_assets.py`、`scripts/make_demo_video.py`；`test_no_produced_artefact_still_says_before_a_five_percent_drop` |
| **V1** | live 报告硬编码「factor of sixty」（live 实为 1.85×） | 从当前 `report.tokens` 取「reported ÷ cash 最大且两者皆有」的币，`>=2` 印 `65×`、否则 `1.85×`；`*smallerthan` → `*smaller than*` | `report.py::_liquidity_gap_sentence`；`test_the_liquidity_comparison_is_computed_from_the_snapshot`、`test_the_measured_section_has_no_missing_space_typo` |
| **V2** | 上界向内取整、「between X% and unknown」、裸百分比、`leaves` 用全桌 | `_ratio_text` 接 `pct_ceil`／`pct_floor`；无方向改「direction unknown (the printed X% could be above or below the truth)」；`Aggregate.ratio_depth_kinds` 只看交集，混合 lower-bound＋estimate 说 about；`money_floor`/`dollars_floor` 对 `0<v<1` 印 `$0.4` | `metrics.py`、`format.py`、`report.py`、`web.py`；5 条 `test_v63.BoundLanguageTests` |
| **V3** | 占比误标 `§` floor | top-pool share 改成 `97.2% (pools read)`；off-quote 句改「the full-list share can be higher or lower — it is not a floor」；`§` 只留金额；图例加 `(pools read)` 说明 | `report.py`；`test_a_share_over_read_pools_is_not_called_a_floor`；既有 `test_v62…marks_churn_concentration…` 改为断言 `(pools read)` |
| **V4** | 前言承诺「每格有引用」，Fragility 与 flow 的 trades/wallets 没有 | `pipeline._measure_token` 新增 `flow.<slug>.trades`／`flow.<slug>.wallets` 两列 ledger（单位、池数、ceiling 告示齐备）；flow 行引这两行；Fragility 格引 `depth`＋`vol`＋`cash` | `pipeline.py`、`report.py`；`test_every_desk_cell_with_a_number_carries_a_reference`、`test_a_flow_row_cites_its_trades_and_wallet_rows` |
| **V5** | 未知聚合被 `sum([])` 变成 0 | `total_off_quote_usd`、`total_basis_with_depth_usd`、`total_depth_on_cash_basis_usd` 改 `float \| None`，空集为 `null`；`> 0` 守卫改 `(v or 0) > 0` | `metrics.py`、`models.py`、`report.py`；`test_an_all_unknown_off_quote_is_null_in_json`、`test_an_empty_intersection_is_null_not_zero` |
| **V6** | 缺 depth 原因说错；卡片分母没标 | `no_depth_all_router`：只有每个缺 depth 的币都带 `no usable quote rung` 警告才说 router，否则「no exit-depth figure this run (see each token's warnings)」；卡片副标 + `cash basis` 栏头 + 「depth ÷ cash-quoted TVL」；含 floor 的总数加 `§`，页脚补「or a total that includes a floor」 | `metrics.py`、`report.py`；3 条 `test_v63.MissingDepthAndCardBasisTests`；`test_regressions_95.test_no_depth_at_all_says_so` 改为带 router 警告的版本 |
| **V7** | METHOD／DEPLOY／README／desk_note／size_key 边角 | METHOD §9 改为「唯一形状假设是 below-ladder estimate」、§6 补「未读完的池清单求和既非 ceiling 也非 floor」、§4 改 `(direction unknown)`；DEPLOY 改为 `--out live_output` 并说明 `demo_output/` 只放确定性输出；README 改 `$2,060–$4,400`、「one small process — no database, no login」；`desk_note` 对实测 0 说「a measured zero」；`size_key` 十位小数 | `docs/*`、`README.md`、`metrics.py`、`format.py`；4 条 `test_v63.DocumentAndFormatTests` |
| **V8** | 自评轨迹留在公开面 | README／CHANGELOG 去掉全部分数与分数轨迹（含分维度括号分数与 `HOLD` 字样），README 不再链 `AUDIT_UPGRADE_95.md`；CHANGELOG 新增 0.6.3 段只写变更与关闭的条目 | `README.md`、`CHANGELOG.md`；`test_no_self_score_is_published` |

## E.2 验证数据

```text
$ python3 -m unittest discover -s tests -t .
Ran 436 tests in 16.6s
OK

$ python3 -m coverage run --source=soundings -m unittest discover -s tests -t .
TOTAL   3017   228    92%

$ ./run.sh demo   （连跑两次，三档 md5 一致）
demo_output/report.md    b000e22366cc05ff6c95c257c9c77184
demo_output/report.json  2139132dd7a9dff231b8559db9572ec2
demo_output/card.svg     e09317b8f439fa7e664fa661f16b3306

$ python3 -m soundings scan --live --out live_output
Soundings · 2026-12-06T12:40:51Z · live data · target ≤5% price impact
$ python3 -m soundings diff demo_output/report.json live_output/report.json
（出表，逐币深度、变化率）
```

- **新增测试 21 条**（`tests/test_v63.py`），旧测试 6 条按新口径更新（`test_v62` 四条、`test_v61` 一条、`test_regressions_95` 一条），其余 415 条全部保持原意通过。
- **真网 STONK 现场**：本轮写入 `live_output/` 的 12:40:51Z 跑到 STONK `$3.16M` reported / `$1.60M` cash-quoted，报告第 4 点现在写「for STONK the two differ by 1.97×」；同日 12:29Z 的一次探针跑到 `$2.99M` / `$1.62M`（1.85×）。两种快照各自算出自己的倍数，不再有写死的「factor of sixty」。
- **缺页证据**：这次真网 STONK 读到 2 页、第 3 页 429；ANT 第 2 页 429；每页各自成行并入 `§Gaps`，两币 TVL 标 `§` floor。

## E.3 仍未做 / 待 @edu（不进本轮树内实修）

- **部署 0.6.3**：本轮不动线上部署。部署后 `/health` 应为 `{"ok":true,"version":"0.6.3"}`，首页 headline 与卡片应为「≤5% price impact」（页面渲染已改，但线上要等新包上线）。
- **重截两张线上截图**：`docs/assets/live-desk.png`、`live-cards.png` 仍是旧页面的浏览器截图，脚本无法改写像素；部署后用 0.6.3 页面重截，再跑一次 `scripts/make_demo_video.py`（1:15 段直接读该文件路径）。
- **重录影片**：0.6.3 部署并重截后重跑脚本；本轮只保证脚本里的字幕/字卡与图片输入不含旧文案。
- **GitHub description / push**：仍由 @edu 决定。

---

# 附录 F — v6.4：对 v6.3 复测实修清单（W1–W8＋次要项）的逐条回应

**审阅输入**：`memory/clones/058f4f16-edu/pickle/2026-12-06-2233/received/0-soundings-v64-fixlist.md`
（v6.3 独立复测 + 星驰 `gpt-6.1-sol` 15 段盲审，两轮裁决皆 HOLD；其结论是「引擎、测试、确定性、真网都站得住，
剩下的扣分只集中在生成句与界面上的一致性」）。
**本轮做法**：只改字符串、引用与一条 CLI 显示，不加新功能、不动度量口径、不领 key、不 push、不改线上部署；
每一条都钉进 `tests/test_v64.py`（19 条）。**W0 按清单留给 `@edu`**（部署 0.6.4、重截三张线上图、重录影片、
对齐送件文案三个数字）。
**本附录不放自评分数**：下面写的全部是可复跑的改动、命令和产物。

## F.1 逐条对照

| # | 清单原话（归纳） | 改动 | 证据（文件 / 测试） |
|---|---|---|---|
| **W1** | 没量到 depth 的 token 也被写「Exit depth is still measured」 | `pipeline._measure_token`：pool-snapshot 警告的尾句改为在 depth 算完之后按实际结果追加——有 depth 写 `Exit depth is still measured.`，没有写 `No exit depth could be sized for this token either (see the warnings).`；`report.py` 桌下说明改为「where a price and decimals let the ladder be sized … still shown; where they do not, the depth cell says `not measured`」；警告串接器改为句末有句号时另起一句（不再出现 `.;`） | `pipeline.py`、`report.py`；`test_a_token_without_depth_is_not_called_measured`、`test_a_token_with_pools_unreadable_but_a_ladder_still_says_measured` |
| **W2** | churn 的 `§` 说明把分子分母讲反 | 改为「A churn marked `§` divides a **floor volume** by the measured depth, so the churn is a **lower bound**, not a ceiling.」 | `report.py`；`test_the_churn_footnote_names_the_numerator` |
| **W3** | 「Where each interpolated depth sits」的说明句对下界／估计也是错的 | 只描述 `interpolated between two quotes` 行，另外两句说明 `lower bound` 行与 `estimate` 行各自是什么；句尾不再带审阅编号 | `report.py`；`test_the_safe_table_sentence_covers_every_kind` |
| **W4** | `--position` 的 desk 格没有引用 | `position_cell` 尾端加 `ledger.cite_many([f"depth.{slug}", f"vol.{slug}"])` | `report.py`；`test_a_position_cell_carries_a_reference` |
| **W5** | CLI 摘要抹掉边界标记，且把量到的 0 印成 n/a | 新增 `format.depth_mark` / `depth_figure` / `yield_mark` / `yield_figure`，Markdown 表、SVG 卡与 CLI 摘要共用；CLI 的 churn 改 `if token.churn is not None`（量到的 0 印 `0x`，深度部分是 floor 时带 `§`） | `format.py`、`report.py`、`cli.py`；`test_the_cli_keeps_the_bound_marks`、`test_a_measured_zero_churn_is_not_printed_as_unavailable`、`test_the_format_helpers_agree_with_the_page` |
| **W6** | README 的 ANT churn 少 `§` | `32×` → `32× §` | `README.md`；`test_the_readme_table_marks_every_floor_churn` |
| **W7** | Fresh launches 的 DEX 栏永远空白、`venue="unknown"` | `providers/pools.py::_rel_id` 改为「有前缀才去前缀」：`raw.split("_", 1)[1] if "_" in raw else raw` | `providers/pools.py`；`test_a_dex_relationship_without_a_prefix_is_kept`、`test_the_fresh_launch_table_has_a_dex_for_every_row` |
| **W8** | 文件里的测试数仍是 415 | `Makefile:9`、`docs/JUDGE_QA.md` 的 415 与 `README.md` 的 436 统一改为 **455**（436 + 19） | `Makefile`、`docs/JUDGE_QA.md`、`README.md`；`test_the_documents_state_the_real_test_count` |
| 次要 | 单币 headline 文法 | `1 of 1 has`、`1 of 2 has`——动词跟主语里的计数走（`test_v5` 的那条断言同步改为 `has`） | `metrics.py`；`test_a_single_token_headline_agrees_with_its_verb` |
| 次要 | `/health` 在 `report.json` 被删后仍回 `{"ok":true}` | 缺 report 时回 **503** + `{"ok": false, "version": "0.6.4", "report": "missing"}` | `web.py`；`test_health_reports_503_when_the_report_is_gone` |
| 次要 | 钱包余额 `{amount:,.0f}` 把 0.4 颗印成「0 tokens」 | 新增 `format.token_amount`：`0.4 tokens`、`1,250 tokens`、`1.24M tokens` | `format.py`、`report.py`；`test_a_sub_unit_wallet_balance_is_not_printed_as_zero_tokens` |
| 次要 | 卡片最小条宽未揭露 | 卡片页脚注明「bars are scaled to the widest reported TVL, and the thinnest depth bar is drawn at the chart's minimum width, so a very small bar is not to scale」 | `report.py`；`test_the_card_discloses_the_minimum_bar_width` |
| 次要 | `decimals` 越界值不触发 Jupiter 回退 | `token_from_mint` 先验 `0 <= decimals <= 18`，不合格才去问 router；合格的值不再二次猜 | `pipeline.py`；`test_the_decimals_fallback_runs_on_an_out_of_range_value`、`test_a_plausible_indexer_value_is_not_second_guessed`、`test_an_unknown_value_from_both_sources_stays_unknown` |

## F.2 验证数据

```text
$ python3 -m unittest discover -s tests -t .
Ran 455 tests in 16.6s
OK

$ python3 -m coverage run --source=soundings -m unittest discover -s tests -t .
$ python3 -m coverage report
TOTAL   3057   228    93%

$ ./run.sh demo   （连跑两次；两次三档 md5 完全一致，且等于仓库内的 demo_output/）
demo_output/report.md    8e7247fb7e362ebe2c10631e4c8093db
demo_output/report.json  34311363687fcc756aa5fc344b768b72
demo_output/card.svg     ba0657b8a97e8da22252abafe6f496c8

$ python3 -m soundings diff demo_output/report.json live_output/report.json
（出表：逐币深度与变化率）
```

- **新增测试 19 条**（`tests/test_v64.py`），旧测试 1 条按新口径更新（`test_v5` 的 `1 of 2 has`），
  其余 436 条全部保持原意通过。
- **`scan --live`（0.6.4，`2026-12-06T14:45:33Z`，写入 `live_output/`，未写 `demo_output/`）人工核对**：
  - **W1 正例**：STONK 的池子清单整段 429（`pool snapshot unavailable (429 rate limited; 429 rate limited)`），
    而它的 depth 仍量到 `$144,686`——报告写 `… not summed from a partial sample. Exit depth is still measured.`
  - **W1 反例（同一轮 14:42Z 探针）**：Qern 同时「池子清单读不到 + 没有任何价格」，报告改写成
    `… not summed from a partial sample. No exit depth could be sized for this token either (see the warnings). No price: ladder skipped`，
    标题仍是 `### Qern — depth not measured`，两处不再互相矛盾。
  - **W2**：同一份 `live_output/report.md` 第 35 行的 `§` 说明已是
    「A churn marked `§` divides a **floor volume** by the measured depth, so the churn is a **lower bound**, not a ceiling.」
- **CLI 现场**：同一轮 `scan --live` 的表格里 ANT 印 `$900,184` / `≤18.6%` / `5x §`，
  与报告表一致（0.6.3 时同样一行会印成裸百分比）。
- **W7 现场**：`demo_output/report.md` 的 Fresh launches 五列 DEX 现为 `pumpswap` / `pump-fun`，不再全空；
  `report.tokens[].token.venue` 不再是 `unknown`。
- **W5 现场**：`docs/assets/desk.png`（CLI stdout 的截图，由 `scripts/render_assets.py` 重绘）
  与 `demo_output/card.svg` 都已用 0.6.4 输出重生成；卡片的脚注因此变长，SVG 与 PIL 卡都把
  「最小条宽／§ floor／≥、~、≤」拆成两行（16px 下最长 1050px，仍在 1200px 画布内）。

## F.3 仍未做 / 待 `@edu`（W0，不进本轮树内实修）

- **部署 0.6.4**：本轮不动线上部署。部署后 `/health` 应为 `{"ok":true,"version":"0.6.4",…}`。
- **重截三张线上图**（`docs/assets/live-desk.png`、`live-cards.png`、`live-scan.png`）：脚本无法改写像素，
  仍是部署 0.6.3 之前的旧页面。
- **重录影片**：`scripts/make_demo_video.py` 的 1:15 段直接读 `live-scan.png`，重截后再跑一次；
  本轮只保证脚本里的字幕/字卡不含旧文案。
- **送件文案三个数字**：`submission/long-tail-analytics.md:102` 的 `$109,434 at ≤5% price impact`、
  `:21` 的 `$119M look-alike TVL`、`:15` 的 `six ways` → 必须等部署后那次 mint box 的即时值与新报告对齐，
  本轮不改（避免写成又一组对不上的数字）。
- **`live_output/` 的真网数字随节流变化**：本轮存的是 `14:45:33Z` 这一跑（STONK 池子清单 429、ANT 第 2 页 429），
  同日 `14:42Z` 的探针里 STONK 与 ANT 的角色正好相反——两次都没有用旧数字补。

# 附录 G — v6.5：对 v6.4 复测实修清单（Y1–Y8＋次要项）的逐条回应

**审阅输入**：`memory/clones/058f4f16-edu/pickle/2026-12-06-2333/received/1-soundings-v65-fixlist.md`
（v6.4 独立复测 ＋ 星驰 `gpt-6.1-sol` 15 段盲审；两次裁决皆 HOLD，分数与依据见复测报告；扣分集中在
「核心那句话的时态」与「三份界面各讲各的」）。
**本轮做法**：只改字串、一条图例、一个标记、一个比例尺、一个截断上限、两处文法与三句 README；
不加新功能、不动度量口径、不领 key、不 push、不部署、不重截 `live-*.png`、不重录影片、不改送件文案里
`$109,434`／`$119M`／`six ways` 三个数字。每条都钉进 `tests/test_v65.py`（18 条）。
**本附录不放自评分数**：下面写的全部是可复跑的改动、命令和产物。

## G.1 逐条对照

| # | 清单原话（归纳） | 改动 | 证据（文件 / 测试） |
|---|---|---|---|
| **Y1** | 「can be sold」把插值说成可执行量 | headline 两个分支（`metrics.py` 单币与多币）、SVG 卡（`report.py` 的 `total_reported_text`）、PIL 卡（`scripts/render_assets.py`）、METHOD 的提问句、送件文案 `:11` 与 `:99` 全部改成 `could be sold`（SVG 卡另加 `(estimated from measured quotes)`、PIL 卡加 `(an estimate, not a quote at that size)`）；`Depth.kind` 与 `desk_phrase` 的「interpolated between measured quotes」原样保留 | `metrics.py`、`report.py`、`scripts/render_assets.py`、`docs/METHOD.md`、`submission/long-tail-analytics.md`；`test_the_headline_does_not_promise_execution`、`test_the_card_says_estimated_not_executable`、`test_the_repo_copy_does_not_promise_execution`、`test_the_png_card_does_not_promise_execution` |
| **Y2** | Provenance 承诺了不存在的 note 栏与 headline 引用 | ①（改话）`report.py` 的两处图例改为描述实物：「Every desk-table cell carries a reference, and so does every ladder rung … the ladder table under each token lists the proceeds and route of every quoted rung, each row citing the one response all three of its columns come from.」；`note of the quote row` 全文 0 次。②（补引用）headline 段后新增一行「Components of that sentence, as rows a reader can check: cash-quoted TVL [E…]；exit depth [E…]」 | `report.py`；`test_the_provenance_legend_names_what_is_rendered`、`test_every_desk_and_ladder_cell_carries_a_reference`、`test_the_headline_names_the_rows_its_totals_come_from` |
| **Y3** | CLI 与 `desk.png` 漏掉页面标了的 `§` | 新增 `format.floor_mark(partial)`；CLI 的 reported／cash／24h vol／churn 都用它（churn 仍是 `volume_partial`），三列放宽到 14，有 floor 时表下印一行 `§ = floor: …`；Markdown 的 `partial`／`vol_partial` 改为调用同一函数 | `format.py`、`cli.py`、`report.py`；`test_the_cli_marks_a_floor_tvl_like_the_page`、`test_the_cli_and_the_page_agree_on_every_mark` |
| **Y4** | PNG 卡比例尺取 `max(cash or reported)`，两条最长条一样长、脚注却说「widest reported」 | `scale = max(reported_liquidity_usd)`（不含 cash）；现金条与深度条也按 600px 截断，并为截断时加「bars longer than the chart are cut at its edge」；重绘 `card.png`（ANT 条由 600px 缩到约 32px，STONK 620px） | `scripts/render_assets.py`、`docs/assets/card.png`；`test_the_card_images_share_one_scale_rule`、`test_the_card_footnote_matches_the_scale_it_uses` |
| **Y5** | SVG 深度条会画出画布（depth > 2× reported 时宽 1550） | `width_depth = min(620 * depth / max(max_reported, depth), 620)`，被截时页脚加「a depth bar longer than the chart is cut at its edge」 | `report.py`；`test_a_depth_above_the_reported_tvl_stays_inside_the_card`、`test_a_normal_card_does_not_claim_a_cut` |
| **Y6** | 单币 floor 句主谓不一致（「The TVL and volume for ANT is a floor」） | 改为「The TVL and volume of {names} are floors」（主语是两个量，动词恒为复数；单币不再用 `is a floor`） | `metrics.py`；`test_the_floor_sentence_agrees_with_its_two_subjects` |
| **Y7** | JUDGE_QA 说「two `--live` commands」，实际四个 | `two` → `four`；同一份文件里引用真网跑次的那句改为 0.6.5 的实测（ANT 第 1 页 200、第 2 页 429） | `docs/JUDGE_QA.md`；`test_the_judge_qa_counts_its_live_commands` |
| **Y8** | README 三处过度断言 | `:277` 改「answered NO_ROUTES_FOUND at every size the ladder asked and their reserves read `<$1` … (not proof the pool is gone)」；`:290` 改「may do better or worse，one ladder's estimate, not a bound in either direction」；`:299` 改「are activity ratios … do not establish either」；报告 Limitations 的同两句同步 | `README.md`、`report.py`；`test_the_readme_does_not_diagnose_the_pools`、`test_the_readme_keeps_its_flow_disclaimer_consistent` |
| 次要 | `models.py` 的 docstring 写「how much can be sold」 | 改为「The estimated size that could be sold …」，并注明该数不是 router 被问过的量 | `models.py` |
| 次要 | `metrics.py` 的近空池句可补 `<$1` | 两处改为「A near-empty pool is a measurement, not a missing one, and the desk prints it as `<$1`.」 | `metrics.py` |
| 次要 | METHOD 的插值步骤可补「the largest crossing the sampled ladder supports」 | 已补在第 3 节第 2 步 | `docs/METHOD.md` |

## G.2 验证数据

```text
$ python3 -m unittest discover -s tests -t .
Ran 473 tests in 15.4s
OK

$ python3 -m coverage run --source=soundings -m unittest discover -s tests -t .
$ python3 -m coverage report
TOTAL   3074   228    93%

$ ./run.sh demo   （连跑两次；两次三档 md5 完全一致，且等于仓库内的 demo_output/）
demo_output/report.md    19586500426cbb56c686b00007acd129
demo_output/report.json  b5ac83cdf9b1c45a671d5cd7b227abf5
demo_output/card.svg     1e9a5af70db583580dc329d301d25936

$ python3 scripts/render_assets.py
docs/assets/desk.png    9cd9968a46d21bf643a4ff08403c157d   (123 KB, 1114×793)
docs/assets/card.png    cf5915e0aad68357af2301ff6b01e740   (59 KB, 1200×630)
docs/assets/ladder.png  8e801c262dbd865c656764b4bb0152ce   (58 KB)
（三张 live-*.png 未动：27f30a6e… / 4b435d07… / 8df76c04… 与上版逐位元相同）

$ python3 -m soundings scan --live --out live_output     （未写 demo_output）
Soundings · 2026-12-06T15:45:52Z · live data · target ≤5% price impact
STONK   $2.95M §   $1.62M §   $134,650   ≤8.4%   $3.26M §   24x §
ANT     $5.60M §   $4.85M §   $808,301  ≤16.7%   $4.47M §    6x §
Solve / Buffett：reported `<$1`，8/8 rung `NO_ROUTES_FOUND`，depth `n/a`
Qern：池子清单 429 且无价格，全部 `n/a`
```

- **新增测试 18 条**（`tests/test_v65.py`），旧测试 1 处随版本号更新（`test_v62` 的 `0.6.4` → `0.6.5`），
  其余 455 条全部保持原意通过（其中 `test_v6`／`test_v61` 断言的 `a price impact of ≤5%, interpolated
  between measured quotes` 一句在 Y1 里刻意保持原样，只把 `can` 换成 `could`）。
- **三份界面一致性人工核对（同一跑 `15:45:52Z`）**：
  - CLI：`STONK $2.95M § $1.62M § $134,650 ≤8.4% $3.26M § 24x §`；报告 desk 行：
    `$2.95M § [E59] ‡` / `$1.62M § [E60] [E61]` / `$134,650 [E75]` / `≤8.4% [E75][E60]` /
    `$3.26M § [E62]` / `24× § [E75][E62]`——`§`／`≤` 逐格一致。
  - 全文扫 `can be sold`：`demo_output/`、`live_output/`、`README.md`、`docs/`、`submission/` 合计 **0** 次；
    `before a 5% drop`／`before −5`／`dead pools`／`note of the quote row` 亦为 0。
- **`docs/assets/desk.png` 顺带重排**：headline 是一整段，旧图宽 6928px，在 README 宽度下几乎不可读；
  `terminal()` 现在按 118 列折行（只折显示，不删字），图为 1114×793，图上注明「wrapped at 118 columns」。
- **README 新增 `card.png`**：这张卡此前没有被任何页面引用（盲审以为它是 hero 图）；现放在第 3 节，
  图下一行说明它由 `scripts/render_assets.py` 从 `demo_output/report.json` 画出、不是截屏。

## G.3 仍未做 / 待 `@edu`（Y0，不进本轮树内实修）

- **部署 0.6.5**：本轮不动线上部署。部署后 `/soundings/health` 应为 `{"ok":true,"version":"0.6.5",…}`，
  首页与卡片不得再出现 `before a 5% drop`／`before −X%`。
- **重截三张线上图**（`live-desk.png`、`live-cards.png`、`live-scan.png`）：仍是从旧页面截的，本轮按红线未动。
- **重录影片**：`scripts/make_demo_video.py` 的 1:15 段直接读 `live-scan.png`，重截后再跑一次。
- **送件文案三个数字**：`submission/long-tail-analytics.md` 的 `$109,434 at ≤5% price impact`、
  `$119M`、`six ways`（表实际 7 列）——必须等部署后那次 mint box 的即时值与新报告对齐，本轮不改。
- **`live_output/` 的真网数字随节流变化**：本轮存的是 `15:45:52Z` 这一跑（STONK 与 ANT 的第 2 页都 429、
  Qern 全 `n/a`），与 `14:45Z` 那跑的角色不同；两次都没有用旧数字补。

# 附录 H — v6.6：对 v6.5 复测实修清单（Z1–Z7）的逐条回应

**审阅输入**：`memory/clones/058f4f16-edu/pickle/2026-12-07-0423/received/1-soundings-v66-fixlist.md`
（v6.5 独立复测 ＋ 星驰 `gpt-6.1-sol` 15 段冷读、45 条回审、两次独立裁决）。
**本轮做法**：只改「句子能不能由手上的数字推出来」这件事 —— 一个 `cash=0` 判断、一个 `_yield_bound`
分支、一组缺测摘要、几处 `estimated` 与两处图例；不加新功能、不动度量口径、不领 key、不 push、
不部署、不重截 `live-*.png`、不重录影片、不改送件文案里 `$109,434`／`$119M`／`six ways` 三个数字。
每条都钉进 `tests/test_v66.py`（16 条）。**本附录不放自评分数**。

## H.1 逐条对照

| # | 清单原话（归纳） | 改动 | 证据（文件 / 测试） |
|---|---|---|---|
| **Z1** | 完整池清单、零个现金池 → 必须是量到的 `$0` | `pipeline.py`：`cash = 0.0` 当清单读完且 `cash_pools` 为空；`None` 只剩两种情形（清单未读完、有现金池但没报 reserve）。`cash_note` 三分支（measured zero／reported no reserve／list not read to its end）；`reserve_notes` 不再把 `$0` 说成「unknown」，资金缺口句、findings 的最深退出句、headline 都新增「measured $0 / no ratio claimed」；`off_quote` 因此算得出来，`‡` 与 100% look-alike 警示回归 | `pipeline.py`、`metrics.py`、`report.py`；`test_a_complete_list_with_no_cash_pool_is_a_measured_zero`、`test_that_zero_is_not_called_unreadable`、`test_an_unread_page_still_makes_cash_unknown`、`test_a_cash_pool_without_a_reserve_is_still_unknown` |
| **Z2** | 缺测摘要要分开「没有深度」与「什么都没读到」 | `report.py` 把摘要拆成两行（`no exit-depth figure this run (their TVL and volume are still shown)` / `nothing readable this run`）；`metrics.py` 的 ladder 承诺按 `agg.count == agg.tokens_total` 分支（`Each token's …` / `Every token with a measured ladder …`）；headline 里点名不在现金总额内的币改为点名量（`The cash-quoted TVL of Qern could not be read this run …`） | `report.py`、`metrics.py`；`test_missing_depth_is_not_called_unmeasured`、`test_the_ladder_promise_is_scoped_to_tokens_with_a_ladder` |
| **Z3** | 分子是插值，就不能写「the true ratio can only be lower」 | `_yield_bound()` 把 `interpolated` 并入 `unknown-direction`（`upper` 只对 measured depth 成立）；desk 走 `format.yield_figure` → `4.8% (direction unknown)`；`_headline_qualifiers()` 由 ratio 里实际的 kind 生成新句（「divides an interpolated depth by a cash-quoted TVL that is a floor … the ratio may lie on either side of the figure printed」）；churn 图例改为「divides a **floor volume** by the depth printed in the desk — an interpolation, not a quoted size」；`_ratio_clause()` 让括注读得通；README §3、METHOD §4、JUDGE_QA 同步 | `metrics.py`、`report.py`、`docs/METHOD.md`、`README.md`、`docs/JUDGE_QA.md`；`test_an_interpolated_depth_over_a_floor_denominator_has_no_direction`、`test_a_measured_depth_over_a_floor_is_still_an_upper_bound`、`test_no_generated_sentence_claims_the_true_ratio`、`test_the_churn_footnote_names_the_depth_it_divides` |
| **Z4** | 插值金额要写 `estimated`，median 句要写样本数 | 单币 headline：`that is an estimated $X of its $Y cash-quoted liquidity that could be sold`；多币：`only an estimated $X of that $Y could be sold`；median：`the median of the {n} tokens with a depth is an estimated $X`；币别标题：`### Solve — an estimated $4,400 at a ≤5% price impact`；findings 的 median 句同样改；METHOD §1、送件文案改成估计语气（数字不动） | `metrics.py`、`report.py`、`docs/METHOD.md`、`submission/long-tail-analytics.md`；`test_the_headline_calls_the_interpolated_size_an_estimate`、`test_the_token_heading_calls_the_size_an_estimate`、`test_the_median_sentence_names_its_sample` |
| **Z5** | provenance 的「every cell」承诺要与实物相符 | 两处改为 `Every desk-table cell that carries a figure names the evidence row it was read from; a cell with no figure (n/a, not measured) says why in that token's warnings.` | `report.py`；`test_the_citation_promise_is_scoped_to_cells_with_a_figure` |
| **Z6** | 三处小不一致 | ①`render_assets.py` 的 PNG footnote 补 `§ a floor or a total containing one`，并重生成 `card.png`／`desk.png`（card 的 yield 列改为右边对齐、`(direction unknown)` 用小一号字，避免出界）；②CLI 的缺测深度印 `not measured`（与页面、Markdown 同字）；CLI 表格改为按实际内容算列宽，长 yield 不再挤歪后面两列；③`models.py` 与 `_yield_bound` docstring 同步 Z3 语义 | `scripts/render_assets.py`、`docs/assets/card.png`、`docs/assets/desk.png`、`cli.py`、`web.py`、`models.py`；`test_the_png_card_explains_the_floor_mark`、`test_the_cli_and_the_page_use_one_word_for_a_missing_depth` |
| **Z7** | METHOD §4 的现金池／Reported TVL 定义与程式对不上 | Cash-quoted TVL 改为「quoted **in** SOL/USDC/USDT **or** base side is one of them and quote side is this token」；Reported TVL 改为「sum over the listed pools after removing self-quoted pairs」；§1 的提问后补一句「Its answer is an **estimate**」；§5 增一列「清单完整但没有现金池 → measured $0」 | `docs/METHOD.md`；§4 定义与 `pipeline.py` 的 `cash_pools` 条件逐字一致（`test_v62` 的 base-side 测试仍钉住程式行为） |

## H.2 随语义改写的既有测试（spec change, not a relaxation）

| 文件 | 原断言 | 现断言 | 理由 |
|---|---|---|---|
| `test_v6` | `depth_yield_bound == "upper"`（measured 深度） | 保留原断言，并注明 `upper` 只对 measured depth 成立 | measured 深度的上界仍成立 |
| `test_v6` | `at most` / `upper bound`（measured 深度） | 保留 | 同上 |
| `test_v61` | `test_an_upper_bound_percentage_is_rounded_outward`：ANT 列含 `≤22.9%` | 改为 `test_an_interpolated_yield_over_a_floor_prints_no_direction`：`pct_ceil` 仍 22.9%，但 desk 是 `(direction unknown)`、不含 `≤` | demo 的深度是插值 |
| `test_v61` | findings 对 插值＋floor 断言 `at most` | 改为 `with the direction unknown` ＋ `an interpolation between measured quotes` | Z3 |
| `test_v62` | `test_unknown_cash_tvl_does_not_print_zero_off_quote`：整份清单都是别币计价 → `cash is None` | 改为 `test_an_off_quote_only_list_is_a_measured_zero_not_an_unknown`：`cash == 0.0`、`off_quote == reported`、note 含 measured zero、desk 有 `‡` | **Z1 正是本条旧断言的反面** |
| `test_v62` | README 含 `≤4.8%` | 改为 `4.8% (direction unknown)` | Z3 |
| `test_v62` | provenance 前言含 `desk-table cell carries a reference` | 改为 `desk-table cell that carries a figure` ＋ `says why in that token's warnings` | Z5 |
| `test_v63` | `test_a_ratio_upper_bound_rounds_up`：partial＋默认（插值）深度 → `upper` | 改为构造 measured 深度 → `upper`；另加 `test_an_interpolated_ratio_over_a_floor_has_no_direction` | Z3 |
| `test_v63` | `only $3,000` | `only an estimated $3,000` | Z4 |
| `test_v64` | churn 图例含 `divides a **floor volume** by the measured depth` | 改为 `by the depth printed in the desk` ＋ `an interpolation, not a quoted size` | Z3 |
| `test_v64` | CLI 以 partial＋插值断言 `≤10.0%` | 新增 measured-bracketed 情形保留 `≤10.0%`，插值情形断言 `(direction unknown)` | Z3 |
| `test_v65` | provenance 图例同 v62 | 同 v62 | Z5 |
| `test_pipeline` | `could not be measured` | `have no exit-depth figure this run` | Z2 |
| `test_metrics` | `not measurable` | `The cash-quoted TVL of B could not be read this run` | Z2 |
| `test_v62`／`test_v65` | 版本号 `0.6.5` | `0.6.6` | 升版 |

## H.3 验证数据

```text
$ python3 -m unittest discover -s tests -t .
Ran 490 tests in 18.6s
OK

$ python3 -m coverage run --source=soundings -m unittest discover -s tests -t .
$ python3 -m coverage report
TOTAL   3124   231    93%

$ ./run.sh demo   （连跑两次；两次三档 md5 完全一致，且等于仓库内的 demo_output/）
demo_output/report.md    7222e88fcd8b0efbecbbe7992781b8b8
demo_output/report.json  031dc3418a619a464b27b5fd60e614df
demo_output/card.svg     8cdd782fd2ab54b5acaf8a2f88b97cd7

$ python3 scripts/render_assets.py
docs/assets/card.png    08e19b9e48e5a9d845874cc1781a8709   (1200×630)
docs/assets/desk.png    f417e5fa6d11a2fbaa5fd94bc2903428   (1114×835)
docs/assets/ladder.png  8e801c262dbd865c656764b4bb0152ce   (900×560)
（三张 live-*.png 未动：本轮红线）

$ python3 -m soundings scan --live --out live_output     （未写 demo_output）
Soundings · 2026-12-06T20:42:58Z · live data · target ≤5% price impact
STONK   $3.01M §   $1.65M §   $132,395   8.0% (direction unknown)   $3.16M §  24x §
ANT     $5.56M §   $4.82M §   $858,762  17.8% (direction unknown)   $4.79M §   6x §
Solve / Buffett：reported `<$1`，8/8 rung `NO_ROUTES_FOUND`，depth `not measured`
Qern：池子清单 429 且无价格，全部 `n/a`
```

- **全文扫描（`demo_output/`、`live_output/`、`README.md`、`docs/`、`submission/`）**：
  `could not be measured` 0 次（报告内）、`lets you out with` 0 次、`true ratio can only be lower` 0 次
  （METHOD 只在描述「v6.5 的错误」时引用了这句，不是断言）。
- **三份界面一致性（`20:42:58Z` 同一跑）**：CLI `STONK $3.01M § $1.65M § $132,395 8.0% (direction unknown) $3.16M § 24x §`
  与报告 desk 行 `$3.01M § [E59] ‡ / $1.65M § [E60] [E61] / $132,395 [E75] / 8.0% (direction unknown) [E75][E60]
  / $3.16M § [E62] / 24× § [E75][E62]` 逐格一致；页面卡片同。
- **CLI 表格对齐**：yield 列宽按内容计算（`(direction unknown)` 23 字符），后续 `24h vol`／`churn` 列不再错位。

## H.4 仍未做 / 待 `@edu`（Y0，不进本轮树内实修）

- **部署 0.6.6**：`/soundings/health` 应为 `{"ok":true,"version":"0.6.6",…}`。
- **重截三张线上图**、**重录影片**（1:15 段读 `live-scan.png`）、**送件文案三个数字**（`$109,434`／`$119M`／`six ways`）。
- `live_output/` 的数字随节流变化：本轮存的是 `20:42:58Z` 这一跑（STONK、ANT 第 2 页 429，Qern 整份 429），
  与 `20:32:01Z`、`20:35:55Z` 两跑的数字不同；三次都没有用旧数字补。

# 附录 I — v6.7：对 v6.6 复测实修清单（W1–W13）的逐条回应

**审阅输入**：`memory/clones/058f4f16-edu/pickle/2026-12-07-0502/received/1-soundings-v67-fixlist.md`
（v6.6 独立复测 ＋ 星驰 `gpt-6.1-sol` 15 段＋6 段冷读、D1–D23 回审、两次独立裁决）。
**本轮做法**：把上一轮只修到 Markdown 的缺测摘要修到页面（W13），再修「零的理由」、「插值的界」、
「真比率」、TVL／volume 地板分开追踪这一组（W1–W4），然后是 provenance／文案／署名／精度
（W5–W12）。不加新功能、不动度量口径、不领 key、不 push、不部署、不重截 `live-*.png`、不重录影片、
不改送件文案里 `$109,434`／`$119M` 两个数字（`six ways` 的正确写法 `seven ways` 属 W9，已改）。
每条都钉进 `tests/test_v67.py`（27 条）。**本附录不放自评分数**。

## I.1 逐条对照

| # | 清单原话（归纳） | 改动 | 证据（文件 / 测试） |
|---|---|---|---|
| **W13**（P1，页面层） | `web.py` 仍在印上一轮 P1 的「Not measured (shown as n/a…)」；卡片对没量到的深度写「interpolated between measured quotes」；churn 挂 `§` 却四舍五入 | ①`report.gap_sentences()` 成为唯一的缺测摘要生成器，`render_markdown` 与 `render_dashboard` 都调它（两句分开：`no exit-depth figure this run (their TVL and volume are still shown)` / `nothing readable this run`）；②`impact_note` 只在有 depth 时生成；③`math.floor` 用在页面／CLI／Markdown 的 churn，并同步 CLI 警示与 findings 句里的同一个量；④缺 depth 的卡片 `largest quoted inside the target`／churn／`$10k exit` 印 `n/a`，reported／cash／volume／churn 四个格子带 `§`，fragility 脚注改成「its volume may be a floor and its depth an interpolation」 | `web.py`、`report.py`、`cli.py`、`pipeline.py`；`test_the_dashboard_reports_depth_only_and_nothing_readable_separately`、`test_a_card_for_a_depth_less_token_does_not_describe_an_interpolation`、`test_a_floor_marked_churn_is_not_rounded_up`、`test_the_page_and_the_markdown_agree_on_floor_marks` |
| **W1**（P2） | 量到的 `$0` 不得给一个没发生的理由 | `TokenReport.cash_zero_reason`（`no_cash_pool` / `zero_reserve_cash_pool`；未读完时 `cash = None`，不新增 `incomplete_list`）；`pipeline` 在算 `cash` 的同一处判定；`headline` 单／多币零句按原因分支；`cash_note` 第四分支 | `models.py`、`pipeline.py`、`metrics.py`；`test_a_zero_reserve_cash_pool_is_not_called_an_absent_pool`、`test_the_zero_headline_only_claims_completeness_when_known`、`test_the_cash_note_explains_a_zero_reserve_pool` |
| **W2**（P2） | JSON 不得把插值比率标成 `measured` | `_yield_bound`：完整分母＋`interpolated` → `None`（JSON `null`）；`models.py` 栏位注释改为「the direction of the bound, or `None`」；METHOD §4 列出 `upper｜lower｜estimate｜unknown-direction｜null` | `metrics.py`、`models.py`、`docs/METHOD.md`；`test_an_interpolated_ratio_on_a_complete_denominator_has_no_bound`、`test_a_measured_size_still_reports_upper_over_a_floor`、`test_no_token_ships_the_word_measured_as_a_bound` |
| **W3**（P3） | 「分母误差把比率往下压」是反话 | 七处（README §3、METHOD §4、JUDGE_QA、`_yield_bound` docstring／注释、生成句、报告图例）改成 `pushes the true ratio down` / `lowers the true ratio`；全树 `pushes the ratio down` 0 次 | `metrics.py`、`report.py`、`README.md`、`docs/METHOD.md`、`docs/JUDGE_QA.md`；`test_the_denominator_sentence_names_the_quantity_it_moves` |
| **W4**（P3） | 「TVL and volume of X are floors」要分开追踪 | `Aggregate.tvl_floor_symbols` / `volume_floor_symbols`（JSON 同步）；`_headline_qualifiers` 三句：both／TVL only／volume only，动词随句主词 | `metrics.py`、`models.py`；`test_a_missing_reserve_does_not_make_a_complete_volume_a_floor`、`test_a_missing_volume_does_not_make_a_complete_tvl_a_floor`（`test_v65` 的 Y6 两条改成两旗都置的真情形） |
| **W5**（P3） | 失败的读取不得在 provenance 印成 `0` | `pools.<slug>` 在 `not have_list` 时 `value=None`；前页样本数留在 note（`N pool(s) sighted in the … front-page sample`） | `pipeline.py`；`test_a_failed_pool_list_is_not_reported_as_zero_pools`、`test_a_read_pool_list_still_reports_its_count` |
| **W6**（P3） | 「没有 row」与「row 不可用」要分开 | `row_present = token.mint in prices`；三段 fallback 共用 `price_warning` 字符串生成器（`has no row for this mint` / `returned a row without a usable price`） | `pipeline.py`；`test_a_missing_price_row_is_not_called_an_unusable_row`、`test_an_unusable_price_row_is_named_as_such`（本轮 live 的 Solve／Qern 就印了「row 不可用」，是真的 row 不可用） |
| **W7**（P3） | off-quote／cash 注记要指向真正缺的量 | off-quote 未知原因按 `cash is None`／`not known_reserves`／否则 三分；`cash_note` 的 floor 分支只在 `missing_cash_reserves` 时成立，非现金池缺栏位只进 `reserve_notes` | `pipeline.py`；`test_off_quote_unknown_blames_the_reserves_that_are_missing`、`test_a_complete_cash_total_is_not_called_a_floor_for_a_noncash_gap` |
| **W8**（P3） | 终端 churn 的 `§` | 采方案 B：保留 `§`，图例改成 `§ = floor, or a floor input`；Markdown 脚注改成「the mark says its volume input is a floor, not that the churn is one … the churn's direction is unknown」；页面卡片注记同步；三处 churn 一律地板计 | `cli.py`、`report.py`、`web.py`；`test_the_churn_mark_describes_its_inputs_not_its_direction` |
| **W9**（P3） | 评审会读到的文案与文件 | `seven ways`（七列逐列核对）；删 `S-P2-18`；字幕 `An estimated …`／`an estimated $109,434 …`／`the TVL its read pools report`；JUDGE_QA 的「`≥` or `~`」改成「the mark its kind carries — `≥` … `~` … interpolated …」；METHOD §5 的「每个总额都是 § 且叫 floor」改成「a total with no readable field at all is `n/a`, not a floor」；`one page load`；一句话改成「absorb at a stated price impact … an estimate from live router quotes」 | `submission/long-tail-analytics.md`、`docs/JUDGE_QA.md`、`docs/METHOD.md`、`cli.py` 的 description；`test_the_counter_audit_count_matches_its_rows`、`test_no_internal_review_id_in_judge_facing_files`、`test_the_caption_calls_the_depth_an_estimate` |
| **W10**（P3） | `measured` 这种 Depth 在真梯子上不存在 | METHOD §4 改成条件式并写明 `depth_at()` 只回插值／下界／估计；`models.Depth` 的 `"measured"` 注释改成「a two-quote bracket a caller certifies; `depth_at()` never emits it」 | `docs/METHOD.md`、`models.py`；`test_the_upper_bound_path_is_only_documented_for_a_hand_built_crossing`（同时验证三种 ladder kind 集合里没有 `measured`） |
| **W11**（P3） | 署名与价格精度 | 署名段改成「CoinGecko when a key answers, otherwise GeckoTerminal; price fallbacks and routing: Jupiter; on-chain reads: Solana JSON-RPC」；新增 `format.price_value()`（7 位有效数字），只用在 provenance 的 `price.{slug}` 列 | `report.py`、`format.py`；`test_the_attribution_names_the_source_the_run_actually_used`、`test_the_provenance_price_keeps_its_significant_digits` |
| **W12**（P3） | 两个小冗语 | `--mint` 单币 headline 改成「This token could sell an estimated $X of its $Y cash-quoted liquidity …」（图只出现一次，`an estimated` 保留）；mint box 的测量写成「one page load」 | `metrics.py`、`submission/long-tail-analytics.md`；`test_the_single_token_headline_does_not_repeat_its_figure` |

## I.2 随语义改写的既有测试（spec change, not a relaxation）

| 文件 | 原断言 | 现断言 | 理由 |
|---|---|---|---|
| `test_web` | 页面含 `Not measured` | 页面含 `no exit-depth figure this run`，不含 `Not measured (shown as n/a` | **W13 正是这条旧断言的用户** |
| `test_v5` | 单币 headline 含 `exit-depth figure` | 含 `at least $500`，且不含 `exit-depth figure is` | W12 去掉了重复句；下界仍带 `at least` |
| `test_v65` | 单币 headline 含 `could be sold` | 含 `could sell`（`can be sold` 仍为 0） | W12 的句子主语变了，语气未变 |
| `test_v65` | Y6 用只置 `liquidity_partial` 的币断言 `TVL and volume … are floors` | 两个旗都置再断言 | W4：只有 volume 也是地板时才说「volue 是地板」 |
| `test_v64` | churn 脚注含 `lower bound**, not a ceiling` | 含 `the churn's direction is unknown`，且不含旧句 | W8：churn＝地板 volume ÷ 插值深度，方向本身不成立 |
| `test_v62` | JUDGE_QA 含 `printed \`≥\` or \`~\`` | 含 `printed with the mark its kind carries` | W9 |
| `test_v62`／`test_v65` | 版本 `0.6.6` | `0.6.7` | 升版 |

## I.3 验证数据

```text
$ python3 -m unittest discover -s tests -t .
Ran 517 tests in 18.9s
OK

$ python3 -m coverage run --source=soundings -m unittest discover -s tests -t .
$ python3 -m coverage report
TOTAL   3211   238    93%

$ ./run.sh demo   （连跑两次；三档 md5 两次一致，且等于仓库内 demo_output/）
demo_output/report.md    cca375313f0db5e3d9c26d27e11f6d29
demo_output/report.json  f7285dc4c39381f228b340230eeb1b6b
demo_output/card.svg     5843af97467c0960c720f252c430c675

$ python3 scripts/render_assets.py
docs/assets/card.png     08e19b9e48e5a9d845874cc1781a8709   （卡片不含 churn，未变）
docs/assets/desk.png     a439257e90c93de78dae981ff9a488dc   （churn 改地板计、图例改句）
docs/assets/ladder.png   8e801c262dbd865c656764b4bb0152ce
（三张 live-*.png 未动：本轮红线）

$ python3 -m soundings scan --live --out live_output     （2026-12-06T21:23:53Z，exit 0，未写 demo_output）
token    reported  cash-quoted     depth@≤5%                      yield    24h vol  churn
Solve         <$1          <$1  not measured                        n/a        $0    n/a
Buffett       <$1          <$1  not measured                        n/a        $0    n/a
Qern          <$1          <$1  not measured                        n/a        $0    n/a
STONK    $3.00M §     $1.64M §      $147,660   9.0% (direction unknown)   $3.16M §  21x §
ANT      $5.53M §     $4.79M §      $816,899  17.1% (direction unknown)   $5.35M §   6x §
```

- **页面层复核（用本轮 `live_output/report.json` 实渲染）**：`Not measured (shown as n/a` 0 次；
  `not measured at a price impact` 0 次；无 depth 的三张卡片里 `interpolated between measured quotes` 0 次、
  空 `<dd>` 0 个、`n/a` ≥3 格；STONK／ANT 卡片的 reported／cash／volume／churn 四格带 `§` 且与 CLI、Markdown 逐格一致；
  缺测摘要为「3 of 5 tokens have no exit-depth figure this run (their TVL and volume are still shown): Solve, Buffett, Qern」。
- **churn 地板计**：ANT 6.547 → `6×`（四舍五入会印 `7×`，即把地板印到界外；这正是上一轮 STONK 23.9011 → `24×` 的同一类缺陷），
  STONK 21.3709 → `21×`；CLI 警示句与 findings 句用同一个截断值（Solve 5,668×／Buffett 9,769×），
  不再出现「表格 5,668×、旁边句子 5,669×」两种写法。
- **`depth_yield_bound`**：`demo_output` 与 `live_output` 的 `Solve／Buffett／Qern` 为 `null`，
  STONK／ANT 为 `unknown-direction`；全树无 `"measured"` 作为界值。
- **探针 S1／S2／S4**：`scratch/soundings-v67-probe.py` 3/3 PASS（S1 量到的 `$0` 有正确理由；
  S2 缺 reserve 不会把完整 volume 说成地板；S4 off-quote 未知指向缺的 reserve）。
- **全树扫描**：`pushes the ratio down` 0 次；`six ways` 0 次；`S-P\d` 在 `submission/`／`README`／
  `JUDGE_QA`／`DEPLOY` 0 次；`Not measured (shown as n/a` 0 次。

## I.4 仍未做 / 待 `@edu`（Y0，不进本轮树内实修）

- **部署 0.6.7**：`/soundings/health` 应为 `{"ok":true,"version":"0.6.7",…}`；首页应无「before a 5% drop」。
- **重截 `live-desk.png`／`live-cards.png`／`live-scan.png`**（三张仍是 12-06 15:25 的旧图）。
- **重录影片**（`docs/assets/soundings-demo.mp4` 仍是上一版；字幕文字本轮已改，画面未重录）。
- **送件文案三个数字**：`$109,434` 换成部署后那次 mint box 的实测值；`$119M` 换成当次值（`seven ways` 已按 W9 改为字面正确）。
- `live_output/` 的数字随节流变化：本轮存的是 `21:23:53Z` 这一跑（STONK／ANT 第 2 页 429；Solve／Buffett／Qern
  8/8 rung `NO_ROUTES_FOUND`，depth `not measured`，TVL 与 volume 仍在 desk 上）；没有用旧数字补。

# 附录 J — v6.8：对 v6.7 复测实修清单（S1–S13）的逐条回应

**审阅输入**：`memory/clones/058f4f16-edu/pickle/2026-12-07-0601/received/1-soundings-v68-fixlist.md`
（v6.7 独立复测 ＋ 星驰 `gpt-6.1-sol` 16 段＋6 段冷读、R1–R13 回审、两次独立裁决）。
**本轮做法**：按清单给定顺序 S1 → S2 → S3 → S5 → S6 → S8 → S4 → S7 → S13 → S10 → S9 → S11 → S12
逐条实修；不加新功能、不动度量口径、不领 key、不 push、不部署、不重截 `live-*.png`、不重录影片、
不改送件文案里 `$109,434`／`$119M` 两个数字（Y0）。每条都钉进 `tests/test_v68.py`（32 条），
另修 `test_v67.py` 的三条断言（S10 点名）。**本附录不放自评分数**。

## J.1 逐条对照

| # | 清单原话（归纳） | 改动 | 证据（文件 / 测试） |
|---|---|---|---|
| **S1**（P2，方案 A） | 部分现金池缺 reserve、其余报 `$0` 时不得说「a measured zero, not a missing read」 | `pipeline.py` 先算 `missing_cash_reserves`；`cash == 0.0 and missing_cash_reserves` → `cash = None`（不设 `cash_zero_reason`）；`cash_note` 新增前置分支「the cash-quoted pool(s) that answered report $0 and N reported no reserve, so the total is unknown (not zero)」；`reserve_notes` 的「cash-quoted TVL is a floor」只在 `cash is not None` 时成立（否则另说明 unknown）。W1 主案例（全池读到且均 `$0`）仍为 `zero_reserve_cash_pool` | `pipeline.py`；`test_a_zero_sum_with_an_unread_cash_reserve_is_not_a_measured_zero`、`test_a_zero_sum_from_pools_that_all_answered_is_still_a_measured_zero`、`test_an_unread_cash_reserve_beside_a_readable_one_is_a_floor` |
| **S2**（P2） | 两张公开卡片要用同一个分母 | SVG 的 headline 分母改成 `total_basis_with_depth_usd`（比率自己的分母），句子由 `report.card_cash_basis_text()` 生成，`scripts/render_assets.py` 直接 import 同一函数，PNG 与 SVG 逐字同句（`of $8,066,991 § cash-quoted liquidity could be sold at that impact (an estimate, not a quote at that size)`）；SVG 脚注与 PNG 副标加 `cash-quoted basis; bars are scaled to reported TVL`。PNG 改成 `(an estimate, not a quote at that size)`，与 SVG 同句 | `report.py`、`scripts/render_assets.py`、`demo_output/card.svg`、`docs/assets/card.png`；`test_the_two_cards_quote_the_same_denominator`、`test_the_card_headline_denominator_is_the_ratio_denominator` |
| **S3**（P3） | 全树去除 `measured exit depth` / `measured exit door` | JSON 定义改 `sum of exit depth at the target (interpolated between quoted rungs where no size was quoted)…`；`models.Aggregate` 注释 `Σ exit depth ÷ Σ cash-quoted TVL`；README finding 2／4 改 `exit depth`；页面 footer 改 `Bars compare each token's exit depth (an estimate wherever it is interpolated)…`；CLI 警示改 `the exit depth at the 5% target`；METHOD §7 改 `exit depth` 并注明「the depth is an interpolation between two quotes wherever no size was quoted」；`report.py` 的 wallet 行改 `of the exit depth`；`metrics.headline` docstring 改 `readable exit-depth figure` | `models.py`、`pipeline.py`、`web.py`、`report.py`、`metrics.py`、`README.md`、`docs/METHOD.md`；`test_no_interface_calls_an_interpolated_depth_measured`、`test_no_product_file_still_carries_the_phrase`、`test_the_json_metric_definition_names_the_interpolation` |
| **S4**（P3） | 多币 headline 不得写 `at least an estimated`；中位数要随样本判界 | 方向词与名词合成片语：全下界 → `at least $30,000 (a lower bound)`；全插值／全 measured → `only an estimated $X`（与 0.6.7 逐字相同）；其余（含 estimate 或混合）→ `an estimated $X`。`Aggregate.median_depth_kinds` 取中位数样本的 kind：全下界 → `is at least $15,000`。`The depths for A and B are lower bounds`。`_ratio_text` 对「下界＋插值」的混合和改印 `about`，不再继承 `at least` | `models.py`、`metrics.py`；`test_a_lower_bound_numerator_never_reads_at_least_an_estimated`、`test_the_median_of_lower_bounds_is_at_least`、`test_a_mixed_numerator_still_says_estimated` |
| **S5**（P3） | 送件文案与影片脚本的 `9,770×` → `9,769×` | 三处改 `9,769`；`grep -r "9,770"` 于 `tests/` 负断言以外 0 次 | `submission/long-tail-analytics.md`、`scripts/make_demo_video.py`；`test_the_submission_churn_matches_the_desk` |
| **S6**（P3） | README 两句比方法更硬 | `:109` 改 `a $2,060 sale is the interpolated size at which … — a figure between two quotes, not a quote`；`:17` 改 `three of the five tokens … each; the two deepest absorb $90,401 and $1.29M` | `README.md`；`test_the_readme_does_not_state_an_interpolated_size_as_a_quoted_threshold`、`test_the_readme_range_names_its_subset` |
| **S8**（P3） | `ladder.png` 标题依 `depth.kind` 加 `estimated` / `at least` | 新增 `ladder_title(token)`：`interpolated`／`estimate`／`estimated-below` → `estimated `；`lower-bound`／`above-ladder` → `at least ` ＋ `money_floor()`；副标改 `estimated from Jupiter quotes on Solana`。重跑后标题逐字为 `Buffett — estimated $2,060 at a price impact of ≤5%` | `scripts/render_assets.py`、`docs/assets/ladder.png`；`test_the_ladder_image_title_carries_the_depth_kind`、`test_the_ladder_subtitle_names_the_quotes_not_a_measurement` |
| **S7**（P3） | 页面层三处没跟上 Markdown | ①`_evidence_details()` 接收 `liq_mark`／`vol_mark`，`liq.*`／`cash.*` 与 `vol.*` 列补 `§`；②`price.*` 列走 `price_value()`；③`pipeline._collect_warnings` 的集中度改一位小数，`liquidity_partial` 时挂 `(pools read)`（与卡片 `top pool 97.2% (pools read)` 同一字符串）。W13 的页面三件事未动 | `web.py`、`pipeline.py`；`test_the_page_evidence_table_carries_the_floor_mark`、`test_the_concentration_warning_names_the_pools_it_read`、`test_the_page_and_the_card_agree_on_the_share` |
| **S13**（P3） | off-quote 金额是地板却印成精确值 | 非现金池有缺 reserve 或清单未读完 → 金额后加 ` §`；两侧完整时不加 | `pipeline.py`；`test_an_off_quote_total_with_a_missing_reserve_is_marked`、`test_a_fully_read_off_quote_total_carries_no_mark` |
| **S10**（P3，测试质量） | `test_v67.py` 的 W8 断言是空的 | 断言改成「churn cell 是 `23x`，其后一格是 `§`，且它是最后一个数据格」；新增 `test_the_churn_assertion_notices_a_rounded_up_cell`（同一个断言在四舍五入的 `24x` 上必须红）。`test_the_page_and_the_markdown_agree_on_floor_marks` 改成逐格比对标记位置（page／desk／CLI 三套）；`test_the_provenance_price_keeps_its_significant_digits` 改成与 `price_value(item.value)` 逐字比对 | `tests/test_v67.py`；本附录 J.3 的变异检查 |
| **S9**（P3，方案 A） | JSON 的 `unknown_yield_symbols` 与 `depth_yield_bound: null` 说清楚 | JSON 栏位改名 `yield_without_direction_symbols`，并新增 `yield_without_direction_method` 明写 `null` vs `unknown-direction`（前者＝无可宣称的界：完整分母＋插值；后者＝界线相消）；`models.py` 注释与 README「Reading `report.json`」段同步列出 `upper｜lower｜estimate｜unknown-direction｜null`；旧属性名保留为 deprecated alias，`test_v61`／`test_v62` 的读取不必改 | `models.py`、`README.md`；`test_the_directionless_list_is_not_the_unknown_direction_cells`、`test_the_deprecated_attribute_still_answers` |
| **S11**（P3） | METHOD 的字面 | `measured cash-quoted TVL` → `readable cash-quoted TVL`，与 `metrics.headline` 的 `basis_cover` 同字 | `docs/METHOD.md`；`test_the_spec_quotes_the_headline_it_prints` |
| **S12**（P3） | provenance 的时间戳跨了两个请求 | 失败池清单的 `pools_stamp` 改取该 token 清单请求的 `listed.stamp`（`gt.token_pools.<slug>` 那次请求的时间）；只有该请求没有时间戳（`unknown`）时才退回 universe 样本的 stamp，universe 样本的时间仍留在 note 的「sighted in the … sample」里 | `pipeline.py`；`test_a_failed_pool_list_keeps_its_own_timestamp` |

## J.2 随语义改写的既有测试（spec change, not a relaxation）

| 文件 | 原断言 | 现断言 | 理由 |
|---|---|---|---|
| `test_v67` | W8 的空断言（永远通过） | churn cell 与其后一格逐格比对 | **S10 点名**：原断言把「§」和空列表比，行为没有测试钉住 |
| `test_v67` | 页面／desk／CLI 的 `§` 只数数量 | 逐格比对四个量的位置 | **S10 点名**：数量相等不保证位置正确 |
| `test_v67` | 价格列只找 `$0.`／`e-` | 与 `price_value(item.value)` 逐字比对 | **S10 点名**：`$0.0` 也能通过旧检查 |
| `test_v61` | 未知 TVL 卡片含 `unknown reported TVL` | 含 `unknown cash-quoted TVL (not zero)` | **S2 改了卡片分母**，旧字符串只属于旧句；「未知不是 $0」的语义未变 |
| `test_v61` | 空样本卡片含 `unknown reported TVL` | 同上 | 同上 |
| `test_v63` | 含 `§ reported liquidity` | 含 `§ cash-quoted liquidity` | **S2**：headline 的分母改现金计价 |
| `test_v65` | 卡片含 `estimated from measured quotes` | 含 `an estimate, not a quote at that size` | **S2**：与 PNG 同句 |
| `test_v65` | PNG 脚本含 `could leave` | 脚本含 `card_cash_basis_text(`，句子本身含 `could be sold` | **S2**：句子移到一个函数里，脚本只剩调用 |
| `test_v62`／`test_v65` | 版本 `0.6.7` | `0.6.8` | 升版（机械替换） |
| `Makefile`／`README`／`JUDGE_QA` | `517 tests` | `550 tests` | 测试数（含 `test_v68` 32 条与 `test_v67` 新增 1 条） |

## J.3 验证数据

```text
$ python3 -m unittest discover -s tests -t .
Ran 550 tests in 17.6s
OK                    （0 skipped，0 xfail）

$ python3 -m coverage run --source=soundings -m unittest discover -s tests -t .
$ python3 -m coverage report --precision=1
TOTAL   3246   227   93.0%

$ ./run.sh demo   （连跑两次；三档 md5 两次一致，且等于仓库内 demo_output/）
demo_output/report.md    4dcfeaf094386cb2dba029847cf984d1
demo_output/report.json  f9492d74f56d556889678866dc857ee7
demo_output/card.svg     43a065b89c8894fdb802f23279221ba5

$ python3 scripts/render_assets.py
docs/assets/card.png     ad5de5b751c09509f4f173d9499199c2   （S2：headline 句子与分母变了）
docs/assets/ladder.png   91a08f5d032022d61bbb65ccf7ad2bf5   （S8：标题带 estimated、副标改句）
docs/assets/desk.png     4e4e580a43eb89998ddf67b902488c1d   （CLI 输出随之变了措辞）
（三张 live-*.png 未动：本轮红线）

$ python3 -m soundings scan --live --out live_output     （2026-12-06T22:19:32Z，exit 0，未写 demo_output）
token    reported  cash-quoted     depth@≤5%                      yield   24h vol  churn
Solve         <$1          <$1  not measured                        n/a        $0    n/a
Buffett       <$1          <$1  not measured                        n/a        $0    n/a
Qern          n/a          n/a  not measured                        n/a       n/a    n/a
STONK         n/a          n/a      $116,612                        n/a       n/a    n/a
ANT      $5.53M §     $4.79M §      $835,333  17.4% (direction unknown)  $5.55M §   6x §
```

- **demo 输出**：`report.md` 与 0.6.7 相比只有版本行（`0.6.7` → `0.6.8`）不同；headline 与 desk 五币逐字未变。
  `report.json` 的差异只有本轮点名的四类：S9 栏位名＋`yield_without_direction_method`、S4 `median_depth_kinds`、
  S3 定义句与三句 CLI 警示措辞、S7 `97.2% (pools read)`，以及 S13 对 STONK／ANT 两行的 `§`
  （这两币的清单未读完，正落在 S13 的 `(not complete)` 分支上——清单原写「demo 五币逐字不变」，实际应加 `§`；
  以规则为准，并在此说明）。
- **变异检查（S10）**：把 `cli.py` 的 churn 格临时改回 `f"{token.churn:,.0f}x"`，`test_the_churn_assertion_notices_a_rounded_up_cell`
  与 `test_the_churn_mark_describes_its_inputs_not_its_direction` 皆变红；改回 `math.floor` 后全绿。
- **全树扫描**：`measured exit depth`／`measured exit door` 在 `soundings/`、`scripts/`、`README`、`docs/METHOD`、
  `submission/`、`demo_output/`、`live_output/` 0 次（`tests/` 只作为负断言）；`9,770` 在 `tests/` 负断言外 0 次；
  产品与文档中 `0.6.7` 0 次（`CHANGELOG` 与审计附录为历史记录，保留）。
- **`cmp` 校验**：`AUDIT_UPGRADE_95.md` 与压缩包内同名文件逐字节一致（见交付说明，包内路径 `soundings-95/AUDIT_UPGRADE_95.md`）。
- **探针**：本工作区没有 `build/soundings-v67-review/`（`probe_w.py`／`probe_v67.py` 不存在），
  无法按清单第 5 步运行；对应的行为改由 `tests/test_v68.py` 的 S1／S2／S4 三组测试钉住。

## J.4 仍未做 / 待 `@edu`（Y0，不进本轮树内实修）

- **部署 0.6.8**：`/soundings/health` 应为 `{"ok":true,"version":"0.6.8",…}`。
- **重截 `live-desk.png`／`live-cards.png`／`live-scan.png`**（三张仍是 12-06 15:25 的旧图；本轮红线不动）。
- **重录影片**（`docs/assets/soundings-demo.mp4` 仍是上一版；字幕文字本轮已改 `9,769×`，画面未重录）。
- **送件文案三个数字**：`$109,434` 换成部署后那次 mint box 的实测值；`$119M` 换成当次值。
- `live_output/` 的数字随节流变化：本轮存的是 `22:19:32Z` 这一跑（ANT 第 2 页 429；STONK／Qern 的池清单
  没有可读页，TVL／volume／yield 为 `n/a`，STONK 的梯子仍量到 `$116,612`）；没有用旧数字补。

---

## K. v6.9 附录（U1–U11，2026-12-07 07:2x HKT）

**审阅输入**：`memory/clones/058f4f16-edu/pickle/2026-12-07-0700/received/1-soundings-v69-fixlist.md`
（依据 `build/soundings-v68-review/REPORT-v68-review.md`：本轮独立复测＋星驰 `gpt-6.1-sol` 16 段＋6 段冷读
（effort=high）＋T1–T17 回审＋两次独立裁决：A 88／92、B 86／91，四次全 HOLD）。
**本轮做法**：按清单给定顺序 U1 → U2 → U3 → U4 → U5 → U6 → U7 → U8 → U9 → U10 → U11 逐条实修。
不动演算法（ladder、log-log 插值、分页、429／401 降级都不变）、不加新功能、不领 key、不 push、不部署、
不重截 `live-*.png`、不重录影片、不花錢、不把 `scan --live` 写进 `demo_output/`。
每条都钉进 `tests/test_v69.py`（20 条）；另按 spec change 改写 6 条既有断言（见 K.2）。**本附录不放自评分数**。

## K.1 逐条对照

| # | 清单原话（归纳） | 改动 | 证据（文件 / 测试） |
|---|---|---|---|
| **U1**（P2，两位裁决官共同的阻碍项） | 卡片 headline 的分子与分母不是同一批币 | `card_cash_basis_text()` 新增 `numerator`／`both`／`extra`：有币「有梯子、没现金」时分子改取 `total_depth_on_cash_basis_usd`（与 `depth_to_cash_yield` 同一个交集），句子写 `$X of $Y cash-quoted liquidity — over the N tokens with both readings — could be sold …`；大数字仍是 `total_depth_usd`（`all tokens with a depth`），`card_basis_note()` 在下方点名被排掉的币与原因（`… is not part of this comparison — its cash-quoted total could not be read`）。SVG 这种情况下句／注各占一行（16px／15px，行尾 1164px／967px，均在 1200 内），行由 250 下移到 292；PNG 同句同注（16px／15px，y=236／260），`scripts/render_assets.py` 走同一函数。顺带修掉 PNG 两个同源缺陷：没现金的币把 reported TVL 画成现金条、yield 印 `0.0%`（SVG 印 `n/a`）→ 现在无条、`n/a` | `report.py`、`scripts/render_assets.py`、`demo_output/card.svg`、`docs/assets/card.png`；`test_the_card_pairs_one_numerator_with_one_denominator`、`test_the_card_ratio_matches_the_desk_ratio`（全交集／缺现金／缺深度三种样本）、`test_the_demo_card_keeps_its_verbatim_pair`；既有 `test_the_card_headline_denominator_is_the_ratio_denominator` 保留 |
| **U2**（P2/P3） | 缺测摘要把 3 说成 2 | `gap_sentences()` 合并 `depth_only + nothing`：一句、数字是**全部**没有深度的币数，每个币挂自己的原因（`B (its TVL and volume are still shown)`／`C (no TVL, volume or exit depth readable this run)`）。页面与 Markdown 共用 | `report.py`；`test_the_gap_count_counts_every_token_without_a_depth`、`test_the_gap_sentence_matches_the_desk`、`test_the_live_page_counts_every_not_measured_row`（读 committed `live_output/report.json`，断言 `3 of 5` 出现、`2 of 5` 不出现、三币都点名） |
| **U3**（P3） | `nothing readable this run` 超出了实际缺的资料 | 改成 `no TVL, volume or exit depth readable this run`（live Qern 的 `getTokenSupply` 其实是 `200 ok`） | `report.py`；`test_the_nothing_readable_sentence_names_what_is_missing` |
| **U4**（P3） | 逐格引注的承诺与 flow 表不符 | `report.md` 第 44 行的承诺改成与第 146 行同一约定（`every desk-table cell … ; each flow-table row cites the rows its figures are taken from`）；页面 footer 改 `Every figure in the desk and flow tables is cited by its row` | `report.py`、`web.py`；`test_the_citation_promise_matches_the_tables`（两句话＋flow 表每列至少一个 `[E`） |
| **U5**（P3） | `(direction unknown)` 的解释对 lower bound 是错的 | 脚注与 `docs/METHOD.md` §4：地板分母把真比率往下压；lower bound 的分子 `sits at or above the printed figure`，插值／界／估计 `need not` → 两个方向都不宣称。插值脚注的 `either side` 保留（对插值是对的） | `report.py`、`docs/METHOD.md`；`test_the_direction_unknown_note_does_not_call_a_lower_bound_two_sided`、`test_the_method_doc_says_the_same_thing` |
| **U6**（P3） | 衍生深度穿成一次成功的量测 | `depth.*` 列在页面证据表与 Markdown §Gaps 都印 `derived`（不印裸 `200 ok`）；`pipeline` 的 note 改成 `interpolated between [E17] and [E18]; this size was never quoted`（引注用真实的两个 rung 行号） | `web.py`（新增 `_evidence_status`）、`report.py`、`pipeline.py`；`test_a_derived_depth_row_is_not_shown_as_a_request_status` |
| **U7**（P3） | `JUDGE_QA.md` 还引用旧 headline | 逐字换成现行输出：`4 of 5 tokens have a readable cash-quoted TVL — $6,177,001 in all — and 5 of 5 have an exit-depth figure …`＋`The cash-quoted TVL of STONK could not be read this run, so it is excluded from the cash total, not filled in.`（该句由 `rm fixtures/recorded/gt.token_pools.stonk.json` 的范例实跑抄回） | `docs/JUDGE_QA.md`；`test_every_doc_quotes_the_headline_it_prints`（三份文件都不含 `measured cash-quoted TVL`，都含 `readable cash-quoted TVL`） |
| **U8**（P3） | `(pools read)` 挂在已读完的清单上 | 三处（卡片 `top pool`、flow 表、集中度警示）改判 `not pools_complete`；`§` 仍标地板输入 | `web.py`、`report.py`、`pipeline.py`；`test_pools_read_only_when_the_list_was_not_read_to_its_end`（完整短页＋一池缺 reserve → `99.7%`，无 `(pools read)`） |
| **U9**（P3） | 同一冲击 Markdown 9.87%、页面 986 bps | 新增 `format.bps()`：由两位小数百分比反算 bps（`986.5` → `9.87%` → `987 bps`），页面改用它 | `format.py`、`web.py`；`test_the_bps_and_the_percentage_agree`（每个 rung：`bps == round(pct*100)`；Solve `987 bps` 对 `9.87%`） |
| **U10**（P3） | 全 measured 的分子仍叫 estimate | `metrics.headline()` 增 `ratio_kinds <= {"measured"}` 分支（`only $60,000`，不冠 estimated）；`desk_phrase()` 增 `bracketed by measured quotes` | `metrics.py`；`test_an_all_measured_numerator_is_not_called_an_estimate` |
| **U11**（P3 文件批次） | T7／T10–T14／T17 字面 | ①`METHOD.md` §9：`A shape assumption is used in exactly two places: the log-log interpolation … and the below-ladder estimate …`；②`>100%` 的两处改成 `a sign that the two populations differ — the indexer's pool set and the router's routes — most often a pool set that is not fully covered`（README／METHOD）；③README 设定表 `COINGECKO_API_KEY` 改 `adds the keyed Coingecko path; without it the pool list is still asked of Coingecko first, then GeckoTerminal`；④README §10 加 `where a price and decimals let the ladder be sized`；⑤送件稿 `Only this track is being entered`，`measured depth` → `exit depth`（送件稿、影片字幕、JUDGE_QA、README）；⑥`format.FLOOR_LEGEND` 成为 CLI／SVG／PNG 唯一一份 `§` 定义（`§ = floor, a floor input, or a total containing one: a pool field or a pool-list page was missing this run`） | `docs/METHOD.md`、`README.md`、`submission/long-tail-analytics.md`、`scripts/make_demo_video.py`、`docs/JUDGE_QA.md`、`format.py`、`report.py`、`cli.py`、`scripts/render_assets.py`；`test_the_two_shape_assumptions_are_both_named`、`test_the_yield_above_100_names_both_populations`、`test_the_settings_table_says_what_the_key_adds`、`test_the_submission_names_one_track_and_exit_depth`、`test_one_definition_of_the_floor_mark` |

## K.2 随语义改写的既有测试（spec change, not a relaxation）

| 文件 | 原断言 | 现断言 | 理由 |
|---|---|---|---|
| `test_v66` | `1 of 3 tokens has no exit-depth figure this run (its TVL and volume are still shown): B` ＋ 另一句 `1 of 3 … nothing readable` | 一句 `2 of 3 tokens have no exit-depth figure this run: B (…); C (no TVL, volume or exit depth readable this run)`；复数样本 `B, C (their TVL and volume are still shown)` | **U2 点名**：旧字符串就是被点名的那两句、各自只数自己那一组；「页面与 Markdown 同一句」的意图改由新字符串断言 |
| `test_v67` | 同上两句（页面版） | 同上新句（页面版） | 同上 |
| `test_v63` | SVG 含 `or a total that includes a floor` | 含 `a total containing one` | **U11/T17**：三个界面改用同一个 `FLOOR_LEGEND` 常数；「合计含地板」的语义仍在同一句话里 |
| `test_v63` | METHOD 含 `The one place a shape assumption is used is the below-ladder estimate` | 含 `A shape assumption is used in exactly two places` | **U11/T7**：清单明确要求把那句改成「两处」 |
| `test_v66` | `render_assets.py` 含字面 `§ a floor or a total containing one` | 含 `FLOOR_LEGEND`（脚本改用常数） | **U11/T17**：同一常数，不再各写一句 |
| `test_v62`／`test_v65` | 版本 `0.6.8` | `0.6.9` | 升版（机械替换） |
| `Makefile`／`README`／`JUDGE_QA` | `550 tests` | `570 tests` | 测试数（含 `test_v69` 20 条） |

## K.3 验证数据

```text
$ python3 -m unittest discover -s tests -t .
Ran 570 tests in 17.6s
OK                    （0 skipped，0 xfail；本轮 550 → 570）

$ python3 -m coverage run --source=soundings -m unittest discover -s tests -t .
$ python3 -m coverage report --precision=2
TOTAL   3300   226   93.15%

$ ./run.sh demo   （连跑两次；三档 md5 两次一致，且等于仓库内 demo_output/）
demo_output/report.md    3105d2cdbe07b7e4df21f521266a4ac0
demo_output/report.json  65f91879e7eef4a05d39f097ae94c86e
demo_output/card.svg     4f3929678123475aca1422a65826edce

$ python3 scripts/render_assets.py
docs/assets/card.png     da12a2dd722fc09151fe01cd93097dcf   （U1：句子带交集；T17：脚注改常数）
docs/assets/desk.png     799fdea43db3bce300bc860870a94c05   （T17：CLI 图例改常数）
docs/assets/ladder.png   91a08f5d032022d61bbb65ccf7ad2bf5   （未变）
（三张 live-*.png 未动：本轮红线）

$ python3 -m soundings scan --live --out live_output     （2026-12-06T23:19:53Z，exit 0，未写 demo_output）
token    reported  cash-quoted     depth@≤5%                      yield   24h vol  churn
Solve         <$1          <$1  not measured                        n/a        $0    n/a
Buffett       <$1          <$1  not measured                        n/a        $0    n/a
Qern          <$1          <$1  not measured                        n/a        $0    n/a
STONK    $2.91M §     $1.59M §       $95,741   6.0% (direction unknown)  $3.19M §  33x §
ANT      $5.52M §     $4.78M §      $822,887  17.2% (direction unknown)  $5.65M §   6x §
```

- **U1 的真网验收**：新 `live_output/card.svg` 的句对是 `~$918,628 of $6,365,674 §` = 14.43%，
  `report.json` 的 `depth_to_cash_yield` = 14.42%（差一个四舍五入），五个币都有现金计价，所以两句同批；
  这正是「全交集」样本。真正会分岔的分支用离线重现钉住：删掉 `gt.token_pools.stonk.json` 重跑 demo，
  卡片句变成 `$1,302,525 of $6,177,001 … — over the 4 tokens with both readings —`，注
  `the figure on the left is every token with a depth; the depth of STONK is not part of this comparison —
  its cash-quoted total could not be read`；X/Y = 21.09%，desk ratio 21.087%（`test_the_card_ratio_matches_the_desk_ratio`
  的第二个样本即此结构）。PNG 同一情形已目视：句 1164px、注 967px，均未截字；STONK 行无现金条、yield `n/a`。
- **U2 的真网验收**：`live_output/report.md:9` 现为 `3 of 5 tokens have no exit-depth figure this run:
  Solve, Buffett, Qern (their TVL and volume are still shown).`；desk 上 `not measured` 的 depth 格正好 3 格
  （`test_the_live_page_counts_every_not_measured_row` 从同一个 JSON 数出来，页面 `3 of 5` 出现、`2 of 5` 不出现）。
- **demo 输出**：与 0.6.8 相比，headline 与 desk 五币的数字逐字未变；文字另有 U4 的引注句、U5 的脚注、
  U6 的 `derived` 列与注、U11 的「two populations」句与新增衍生列清单，以及版本行（`0.6.8` → `0.6.9`）与图例
  （`§ = a floor…` → 常数句）；`card.svg` 的 `~$1.39M` ＋ `of $8,066,991 §` 逐字保留，
  `card.png` 的 `$1,392,926 of $8,066,991` 逐字保留（PNG 直接取 `total_depth_usd` 的完整美元数字）。
- **今天真网的一个观察**：Solve／Buffett／Qern 的池清单这次只读到 1 个池、reserve `<$1`、volume `$0`、
  `/price/v3` 没有可用价格，梯子 8 个 rung 全部 `NO_ROUTES_FOUND`（HTTP 400）；STONK 第 2 页 `429`。
  报告照实记录（`not measured`／`n/a`／`$0`／`<$1`），没有用旧数字补。与 22:19Z 那一跑的差别来自市场与节流，
  不是本轮代码（同一份代码在 demo fixture 上的五币数字逐字未变）。
- **`cmp` 校验**：`AUDIT_UPGRADE_95.md` 与压缩包内同名文件逐字节一致（包内路径 `soundings-95/AUDIT_UPGRADE_95.md`）。
- **探针**：本工作区同样没有 `build/soundings-v68-review/`（整个 `build/` 下无 `soundings-v68-review` 目录），
  清单第 5 步的 `probe_v68.py` 无法运行；对应行为改由 `tests/test_v69.py` 的 U1／U2／U3 三组测试钉住。

## K.4 仍未做 / 待 `@edu`（Y0，不进本轮树内实修）

- **部署 0.6.9**：`/soundings/health` 应为 `{"ok":true,"version":"0.6.9",…}`。
- **重截 `live-desk.png`／`live-cards.png`／`live-scan.png`**（三张仍是旧图；本轮红线不动）。若部署后重截，
  建议用一次池数据完整时的跑（今天 23:19Z 这一跑三币的池子只剩 1 个、`<$1`，画面会比 12-06 的旧图单薄）。
- **重录影片**（`docs/assets/soundings-demo.mp4` 仍是上一版；本轮字幕只改了 `share of the exit depth` 一句）。
- **送件文案三个数字**：`$109,434` 换成部署后那次 mint box 的实测值；`$119M` 换成当次值。

---

## L. v6.10 附录（N1 必修＋N2–N17，2026-12-07 08:0x HKT）

**审阅输入**：`memory/clones/058f4f16-edu/pickle/2026-12-07-0743/received/1-soundings-v610-fixlist.md`
（依据同目录 `0-REPORT-v69-review.md`：v6.9 独立复测＋星驰 `gpt-6.1-sol` 22 段冷读，A 87／90、B 93／93，
四次全 HOLD；两位裁决官都把 N1 列为唯一放行阻挡，并说修完 N1 即到 95）。
**本轮做法**：按清单给定顺序 N1 → N2、N3＋N7、N16 → N4、N10、N11 → N5、N6、N9、N12、N13、N14、N15、N8、N17 逐条实修。
不动演算法（ladder、log-log 插值、分页、429／401 降级都不变）、不加新功能、不领 key、不 push、不部署、
不重截 `live-*.png`、不重录影片、不花錢、不把 `scan --live` 写进 `demo_output/`。
每条都钉进 `tests/test_v610.py`（19 条）；另按 spec change 改写 3 条既有断言（见 L.2）。**本附录不放自评分数**。

## L.1 逐条对照

| # | 清单原话（归纳） | 改动 | 证据（文件 / 测试） |
|---|---|---|---|
| **N1**（P2，唯一放行阻挡） | 未读完的池清单＋读到的现金池全报 `$0` 不得说「a measured zero, not a missing read」 | `pipeline.py` 的现金彙總新增 `cash == 0.0 and not complete → cash = None, cash_zero_reason = None`；`cash_note` 的 `cash is None` 分支加上 `page(s) of this token's pool list were not read, so the total is unknown (not zero)`；`measured zero` 分支只在 `complete` 时可达。`report.py` 的现金格经 `_money_cell` 印 `n/a §`；`metrics` 的 `cash_measured_count` 自动跟着 `cash_liquidity_usd` 走，headline 变成 `4 of 5 … could not be read this run` 并点名 STONK | `soundings/pipeline.py`、`soundings/report.py`、`soundings/metrics.py`；`test_an_unread_page_beside_a_zero_reserve_pool_is_not_a_measured_zero`、`test_a_complete_list_of_zero_reserve_cash_pools_is_still_a_measured_zero`、`test_a_zero_sum_with_one_unread_reserve_stays_unknown`；N1 前后对照见 L.4 |
| **N2**（P3，建议） | JSON 的衍生深度列不可带 `"status": 200` | `Evidence.status` 改 `int | None`，衍生列存 `None`，`to_dict()` 输出 `"derived"`；`ok`／`failures()` 把衍生列视为既非成功也非拒绝，`report.py` 的 gaps 表排除它；METHOD §2 与 README 补 JSON 字段说明 | `provenance.py`、`pipeline.py`、`report.py`、`docs/METHOD.md`、`README.md`；`test_a_derived_depth_row_has_no_http_status`、`test_a_real_request_keeps_its_status` |
| **N3**（P3，建议） | JSON 的 `yield_without_direction_method` 与脚注同一说法 | 改成 `unknown-direction = no direction is claimed (… a lower bound sits at or above the printed figure and an interpolation or an estimate need not …)`；README 的同段说明一并改 | `models.py`、`README.md`；`test_the_json_method_agrees_with_the_footnote` |
| **N4**（P3，建议） | flow 表每列要引到它自己的「TVL / supply value」栏 | 引用清单改为 `vol, pools, supply, liq, price, trades, wallets`；Provenance 前言改成「其 TVL / supply value 也引它除的 TVL 与 price 列」 | `report.py`；`test_every_flow_row_cites_the_rows_its_ratio_divides`（五币逐一检查七个引注） |
| **N5**（P3） | 池快照失败的尾句要看 depth 的 kind | `depth is None` → 原句；`estimate` → `Its exit depth is still an estimate from the smallest quote's curve.`；`lower-bound` → `Its exit depth is still a lower bound from the largest quoted sale.`；其馀 → `Exit depth is still measured.` | `pipeline.py`；`test_a_pool_failure_on_an_estimated_depth_does_not_call_it_measured` |
| **N6**（P3） | 「the only quote asset found …」要有 depth 守衛 | `depth is not None` 才说「this depth is measured in that token's terms」；`depth is None` 改说 `no cash-quoted exit exists`；`only` 改为 `the quote asset recorded for this token` | `pipeline.py`；`test_a_token_without_a_ladder_does_not_get_a_sentence_about_its_depth` |
| **N7**（P3） | METHOD §4 的「opposite ways」要与 N3 同步 | 拆成 lower bound 与 estimate／interpolation 两句：前者「direction depends on which effect is larger and is not claimed」，后者「an interpolation or an estimate need not sit on either side」 | `docs/METHOD.md`；`test_the_method_doc_matches_the_footnote` |
| **N8**（P3） | README 测试表把 `≥` 改成 `≈` | 改 `≈ on a position past the ladder (an extrapolation, not a floor)` | `README.md`；`test_the_readme_describes_the_position_mark_it_prints` |
| **N9**（P3） | CLI 不要印「under the desk」那句 | `metrics.for_cli()` 把该尾句换成 `(per-token detail is in the Markdown report.)`，`cli.py` 印 headline 时使用；Markdown 的字未动 | `metrics.py`、`cli.py`；`test_the_cli_does_not_promise_a_table_it_does_not_print` |
| **N10**（P3） | 把「reported-TVL ceiling」改成不做界的主张 | 改 `how much smaller than the reported TVL the measured number is (a comparison, not a bound: a yield above 100% is allowed and is discussed above)` | `report.py`；`test_the_report_does_not_call_reported_tvl_a_ceiling` |
| **N11**（P3） | desk 的 Depth 定义句不要说 measured impact | 改 `the largest sale estimated to stay at or below the target price impact` | `report.py`；`test_the_depth_definition_does_not_call_the_interpolated_impact_measured` |
| **N12**（P3） | 卡片在交集为空时也要交代 | `card_cash_basis_text()`：`total_cash is None` 且 `extra` 非空时回 `no token in this run has both a readable cash-quoted TVL and an exit depth, so no share is claimed; the depth of X is shown separately` | `report.py`；`test_a_card_with_no_intersection_states_it` |
| **N13**（P3） | headline 的 `desk_phrase` 要用交集样本的 kind | `claim`／`opening` 改用 `agg.ratio_depth_kinds or agg.depth_kinds`；全 measured 与全插值的情形逐字不变 | `metrics.py`；`test_the_headline_describes_the_intersection_with_its_own_kinds` |
| **N14**（P3） | `_ratio_text` 的约定与实作对齐 | 保留裸百分比，docstring 改成「an interpolation over a complete denominator → the plain figure; an estimated-below depth gets `~`」 | `metrics.py`；`test_the_ratio_helpers_docstring_matches_its_branches` |
| **N15**（P3） | 测试注解不要说 PNG 被检查 | 注解改成 `the drawn PNG uses the same function, in full dollars (its bytes are not opened here — the PNG is checked in test_v610)`；`test_v610` 真的开图：PNG 格式、1200×630、文件 >20 KB | `tests/test_v69.py`、`tests/test_v610.py`；`test_the_committed_card_is_the_drawn_png` |
| **N16**（P3，建议） | 送件稿的「conservative」与报告一致 | 送件稿改 `Each rung is one route, so the figure is one ladder's estimate, not a bound in either direction; a real order would be routed again and could do better or worse`；JUDGE_QA 同一句一起改 | `submission/long-tail-analytics.md`、`docs/JUDGE_QA.md`；`test_the_submission_does_not_claim_a_direction` |
| **N17**（P3，文件自述） | 附録 K 的 diff 描述 | K.3 改成「headline 与 desk 五币的数字逐字未变；文字另有 U4／U5／U6／U11 的改写」，不再说「只多了版本行与图例」 | `AUDIT_UPGRADE_95.md`（K.3） |

## L.2 随语义改写的既有测试（spec change, not a relaxation）

| 文件 | 原断言 | 现断言 | 理由 |
|---|---|---|---|
| `test_v67` | 未读完的 STONK 现金池全 `$0` → `cash == 0.0`、`zero_reserve_cash_pool`、headline 含 `report a $0 reserve` | `cash is None`、`cash_zero_reason is None`、note 含 `unknown (not zero)`、headline 不再说 `measured $0` | **N1** 点名：旧断言就是被修掉的那个缺陷（清单未读完却叫 measured zero） |
| `test_v61` | 卡片在无交集时印 `of an unknown cash-quoted TVL (not zero)` | 印 `no token in this run has both a readable cash-quoted TVL` | **N12**：同一情形改由交集句交代；「不印 $0」的意图仍由新断言守住 |
| `test_v62`／`test_v65` | 版本 `0.6.9` | `0.6.10` | 升版（机械替换） |

## L.3 验证数据

```text
$ python3 -m unittest discover -s tests -t .
Ran 589 tests in 19.5s
OK                    （0 skipped；本轮 570 → 589，`tests/test_v610.py` 19 条）

$ python3 -m coverage run --source=soundings -m unittest discover -s tests -t .
$ python3 -m coverage report --precision=2
TOTAL   3333   229   93.13%

$ ./run.sh demo   （连跑两次；三档 md5 两次一致）
demo_output/report.md    b8fd8dfcf9727a090591e6dc90795e5e
demo_output/report.json  431e438c60a4416c8d986cd8aa8a9e66
demo_output/card.svg     df4d3c5db8e3325c19c9da62fa151dad

$ python3 scripts/render_assets.py
docs/assets/card.png     da12a2dd722fc09151fe01cd93097dcf   （句子与数字未变，逐位元同 v6.9）
docs/assets/desk.png     9e775b6b9809d9dd3cf81146598bc0d7   （CLI headline 改「per-token detail…」）
docs/assets/ladder.png   91a08f5d032022d61bbb65ccf7ad2bf5   （未变）

$ python3 -m soundings scan --live --out /tmp/soundings-live-v610   （2026-12-06T23:55:53Z，exit 0；未写 demo_output）
token    reported  cash-quoted     depth@≤5%                      yield   24h vol  churn
Solve         <$1          <$1  not measured                        n/a        $0    n/a
Buffett       <$1          <$1  not measured                        n/a        $0    n/a
Qern          <$1          <$1  not measured                        n/a        $0    n/a
STONK    $2.93M §     $1.60M §      $132,636   8.3% (direction unknown)  $2.95M §  22x §
ANT      $5.51M §     $4.78M §      $810,640  17.0% (direction unknown)  $5.68M §   7x §
```

- **CLI 摘要**：`5 of 5 tokens have a readable cash-quoted TVL — $6,373,158 in all — and 2 of 5 have an exit-depth
  figure; … only an estimated $943,276 of that $6,373,158 … The TVL and volume of STONK and ANT are floors …`；
  `(per-token detail is in the Markdown report.)` 来自 N9；desk 三格 `not measured` 与缺测句一致。
- **demo 与 0.6.9 的差异**：headline 与 desk 五币的数字逐字未变；变化只有版本行、flow 表每列新增 `liq`／`price` 引注
  （N4）、Depth 定义句（N11）、`compared with reported TVL` 句（N10）与 Provenance 前言（N4）。`card.svg` 未变。
- **`cmp` 校验**：`AUDIT_UPGRADE_95.md` 与压缩包内同名文件逐字节一致（包内路径 `soundings-95/AUDIT_UPGRADE_95.md`）。
- **旧包**：0.6.9 包（SHA `3f23c3bc…`）已另存 `downloads/soundings-v95-v0.6.9.tar.gz`，sha256 与原件相同。

## L.4 N1 离线重现前后对照（demo fixture，STONK 第 2 页 not recorded，第 1 页 20 个池 reserve 全改 0.0）

**修前（0.6.9）**：

```text
| **STONK** | $0 § [E67] | $0 § [E68] | $90,401 [E82] | n/a | $23.24M § [E69] | 257× § | n/a |
cash_liquidity_usd = 0.0, cash_zero_reason = "zero_reserve_cash_pool", pools_complete = false
cash.stonk note = "… the cash-quoted pool(s) in this list report a $0 reserve — a measured zero, not a missing read"
headline = "5 of 5 tokens have a readable cash-quoted TVL — $6,177,001 in all — …"
```

**修后（0.6.10）**：

```text
| **STONK** | $0 § [E67] | n/a § [E68] | $90,401 [E82] | n/a | $23.24M § [E69] | 257× § | n/a |
cash_liquidity_usd = null, cash_zero_reason = null, pools_complete = false
cash.stonk note = "… the cash-quoted pool(s) that answered report $0, and page(s) of this token's pool list were not read, so the total is unknown (not zero)"
headline = "4 of 5 tokens have a readable cash-quoted TVL — $6,177,001 in all — … The cash-quoted TVL of STONK could not be read this run, so it is excluded from the cash total, not filled in."
```

同一份 fixture 在 0.6.10 上另跑出 `1 of 5 tokens (STONK) had no measurable cash-quoted TVL this run…` 的缺测摘要；
desk 的现金格是 `n/a §`（`cells[3]`），不是 `$0 §`，`test_v610` 的 N1 组把这两点钉住。

## L.5 仍未做 / 待 `@edu`（Y0，不进本轮树内实修）

- **部署 0.6.10**：`/soundings/health` 应为 `{"ok":true,"version":"0.6.10",…}`。
- **重截 `live-desk.png`／`live-cards.png`／`live-scan.png`**（三张仍是 12-06 15:25 的旧图；本轮红线不动）。
- **重录影片**（`docs/assets/soundings-demo.mp4` 仍是上一版；本轮字幕未改）。
- **送件文案三个数字**：`$109,434` 换成部署后那次 mint box 的实测值；`$119M` 换成当次值。

