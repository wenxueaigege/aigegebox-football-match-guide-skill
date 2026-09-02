---
name: aigegebox-football-match-guide
description: 整理成年男子一线足球队的完整赛季赛程、赛事分类和中国大陆转播渠道，校验官方来源与待定信息，并生成球队定制的看球赛程长图和覆盖报告。Use when a user asks for a football team's season schedule, match viewing guide, broadcast guide, or fixture poster.
---

# 球迷看球赛程

将球队赛程整理成球迷可以直接保存和分享的看球指南。重点是信息完整、来源清楚和中国大陆观看渠道，不是让用户自己研究排版。

本 Skill 只在当前 Agent 能读取本目录、运行 Python、写入输出文件时承诺完整海报结果。普通聊天窗口如果不能执行脚本，应退化为整理结构化赛程和输出生成步骤，不要声称已经生成 SVG/PNG。

## 工作流程

1. 先只确认两个用户选择：`球队`（必填）和`是否挂链接`（是 / 否）。球队未明确时先追问，不开始抓取或排版；默认地区为 `CN-mainland`，默认对象为男子成年一线队。
2. 如果用户选择“是”，再询问二维码要打开的完整网址、海报底部显示的网址和署名；用户只给一个网址时，二维码和底部默认使用同一网址。用户选择“否”时使用 `--no-qr`，不放二维码，但保留正常的海报信息和底部说明。
3. 获取赛程。每次正式生成都必须重新检查俱乐部赛程页、赛事组织方赛程页、近期改期公告和中国大陆视频版权/节目排期，不得直接拿上次 JSON 重画。没有联网能力时只能生成明确标记的离线草稿，不能作为“最新海报”交付。转播信息先运行 `scripts/refresh_broadcasts.py` 生成本地候选快照，再检查当前可访问的赛事排期页面，不能只依赖赛季初的版权公告。
4. 汇总所有可确认的成年队赛事：联赛、国内杯赛、联赛杯、洲际赛事、超级杯、世俱杯、资格赛、附加赛和官方友谊赛。
5. 规范化比赛数据。先运行 `scripts/normalize_fixtures.py`，再运行 `scripts/validate_fixtures.py`。正式渲染前必须运行 `scripts/check_fixture_freshness.py`；数据超过 7 天、72 小时内比赛超过 24 小时未复核、缺少四类来源或仍残留已结束抽签的占位信息时停止生成。
6. 对日期、对手、赛事或转播渠道不确定的项目使用 `tbd`，显示“待定”，绝不凭常识补全；用户提供的既有海报、对话记录或结构化数据可以作为辅助来源。若其中明确包含视频渠道和可回查证据，使用 `recheck` 并在海报标记“赛前复核”，不能冒充官方确认。互动、图文、文字、比分和数据直播保留在覆盖报告中，不进入海报。
7. 运行 `scripts/check_coverage.py`，输出已发现赛事、未覆盖赛事、转播确认数和最后检查时间。
8. 先按 `references/data-cache-policy.md` 运行 `scripts/sync_data_cache.py` 尝试读取独立资料库。缓存先读、来源后核验；资料库不可访问时回退到 `examples/` 和 `teams/`，并在输出中标明回退来源。同步只写本地缓存，不修改 Skill 或 GitHub。
9. 读取球队配置并检查队徽库：先按 `teamId` 检查 `assets/` 中是否已有经过核验的官方队徽；已有就直接复用，不重复下载。库中没有时，必须从该俱乐部官网获取官方队徽资源，保存到 `assets/<teamId>-crest-official.<ext>`，并填写 `crest`、`crestSource`、`crestSourcePage` 和 `crestRightsNote`。官网无法访问或无法确认资源时暂停正式海报生成，向用户说明，不得用文字盾牌代替。
10. 以 `asOfDate` 或最后检查日期为基准，排除已经结束、已取消和已过去的比赛，再运行 `scripts/render_poster.py`，生成面向未来看球的完整赛季长图。长图默认以月份为唯一主线，同月混排联赛、杯赛、欧战、超级杯和友谊赛；赛事分类保留为比赛卡标签。原始 JSON 和覆盖报告保留完整历史记录，不删除已结束比赛。根据第 2 步选择传入 `--qr-url`、`--footer-url`、`--footer-label` 或 `--no-qr`。
11. 输出来源、更新时间、待确认项目和覆盖报告。
12. 海报完成后，如用户明确同意，才运行 `scripts/prepare_contribution.py` 生成脱敏候选包；可选地提交受控接口。未同意、不联网或接口失败都不影响正常生成。候选包进入人工审核，不直接提交 GitHub。

## 渲染模块边界

- `scripts/render_poster.py` 是稳定的命令行兼容入口，不直接承担所有布局规则。
- `scripts/poster/registry.py` 负责赛事注册、类型和比赛卡短标签；`expectedCompetitions` 只用于覆盖检查，不参与海报主体排序。
- `scripts/poster/classic_layout.py` 负责从准确日期或 `dateLabel` 日期窗口解析月份、统一排序和归组；同时保留旧赛事分区面板供 `competition` 兼容模式使用。
- `scripts/poster/output.py` 负责 HTML、SVG 尺寸和 PNG 栅格化；输出层不读取球队赛事逻辑。
- `scripts/sync_data_cache.py` 只负责公共资料库读取和本地缓存，不修改渲染器。
- `scripts/prepare_contribution.py` 只负责明确同意后的脱敏候选包和可选受控提交，不保存用户网址或身份。
- `scripts/validate_dataset.py` 只负责独立资料库结构、来源、队徽和敏感字段校验。
- 球队配置可使用 `competitionSpecs` 声明赛事名称、类型、区域、布局和待定显示策略；旧的 `competitionOrder` 继续兼容。

## 数据来源规则

- 赛程优先使用俱乐部、联赛、杯赛或赛事组织方的官方来源。
- 中国大陆转播分两层记录：先记录赛事在中国大陆的已知版权平台，再记录具体比赛的节目排期；即使逐场节目单尚未公布，也不能因此把已知版权平台全部写成“没有渠道”。每条记录增加 `mediaType`，只有 `video` 进入海报展示。
- 赛事版权公告可以把平台写为 `scheduled`，并注明“赛事版权平台，具体场次节目排期仍需赛前复核”；只有具体节目单或直播页面明确列出该场比赛时，才可进一步标记为 `confirmed`。
- 直播吧（`https://m.zhibo8.com`）属于第三方排期参考，不是版权确认来源。其显示的“互动直播、图文直播、文字直播或比分直播”只能保留在原始来源记录中，不进入海报；只有明确属于视频观看的第三方渠道，才可标记为 `scheduled` 的非官方视频参考。
- 如果国内官方和可靠排期参考都没有结果，再检查俱乐部官方直播、PPV 或官方比赛直播/文字直播页面；只有页面明确覆盖该场比赛时才能写入，不能把俱乐部首页或通用链接批量套用到整个赛季。
- 官方版权确认、俱乐部官方直播和第三方视频排期参考必须在海报数据与覆盖报告中分层显示；任何来源都不能为了减少“待定”而伪装成官方确认。海报每场优先显示 1 个官方视频渠道，必要时再显示 1-2 个明确的视频参考渠道。
- 用户提供的 WorkBuddy 参考海报可以补充视觉上已经确认的北京时间、场地和渠道展示；这类字段要保留来源说明，并在海报中提示赛前复核。
- 队徽按“本地官方资源优先、缺失时官网获取”执行：先查 `assets/` 和球队配置；库中已有合规资源直接复用，库中没有才访问俱乐部官网下载。不得使用搜索引擎缩略图、维基、第三方球队资料站、AI 重绘或文字盾牌作为正式队徽。
- 同一场比赛可以有多个转播渠道；每个渠道单独保存平台、频道、状态、来源和更新时间。
- 重新生成意味着重新检查当前官方信息，不做后台同步，也不假装数据永远有效。

## 输出规则

- 输出完整赛季赛程长图的 SVG 矢量母版和 HTML 预览版。
- 默认使用 `rsvg-convert` 或 CairoSVG 生成 4 倍 PNG：`season-poster-4x.png`。
- 本机缺少 SVG 栅格化工具时仍保留 SVG/HTML，并明确提示 macOS 可运行 `brew install librsvg`。
- 队徽优先使用俱乐部官网提供的 SVG/PNG，必须保持原始宽高比；队徽文件嵌入 SVG/HTML 前先核对本地资产与官网来源，公开或商业传播前确认商标使用许可。
- 海报底部必须显示生成时间和“视频渠道以中国大陆当地实际播出安排为准；非官方参考渠道的稳定性和合法性请自行判断”。
- 输出覆盖检查报告，明确哪些赛事或渠道仍未确认。
- 不使用 AI 生图处理文字、日期、队徽或赛程；使用确定性 SVG/HTML 排版。

## 脚本入口

在本 Skill 目录下运行：

```bash
python3 scripts/normalize_fixtures.py input.json -o normalized.json
python3 scripts/validate_fixtures.py normalized.json -o validation.json
python3 scripts/check_coverage.py normalized.json -o coverage.json
python3 scripts/check_fixture_freshness.py normalized.json -o freshness.json
# 刷新直播来源；默认检查央视、咪咕等登记来源，但只写本地候选快照
python3 scripts/refresh_broadcasts.py normalized.json -o broadcast-candidate.json
# 无网络时，仍可整理已有的用户参考和历史证据
python3 scripts/refresh_broadcasts.py normalized.json -o broadcast-candidate.json --offline
python3 scripts/render_poster.py normalized.json --output-dir output
# 仅用于离线排版回归；不得把跳过新鲜度门禁的结果作为最新海报交付
python3 scripts/render_poster.py old-example.json --output-dir output --allow-stale-data
# 临时使用旧版赛事分区布局，便于对照或回滚
python3 scripts/render_poster.py normalized.json --output-dir output --layout competition
# 仅保留矢量母版和 HTML，不生成 PNG
python3 scripts/render_poster.py normalized.json --output-dir output --no-png
# 使用用户自己的网址和二维码目标
python3 scripts/render_poster.py normalized.json --output-dir output \
  --qr-url "https://example.com/your-page" \
  --footer-url "https://example.com" \
  --footer-label "我的主页"
# 只替换二维码目标；未单独指定底部网址时，底部同步显示该二维码网址
python3 scripts/render_poster.py normalized.json --output-dir output --qr-url "https://example.com/your-page"
# 明确不生成二维码，但保留默认底部网址
python3 scripts/render_poster.py normalized.json --output-dir output --no-qr
```

详细字段规则见：

- `references/fixture-schema.md`
- `references/broadcast-schema.md`
- `references/broadcast-source-adapters.md`
- `references/validation-rules.md`
- `references/team-profile-schema.md`
- `references/data-cache-policy.md`
- `references/contribution-policy.md`
- `references/poster-layout.md`
- `scripts/qr_code.py`（标准库二维码编码器，供海报渲染脚本调用）

## 失败处理

- 找不到官方赛程时，不编造比赛；要求用户提供来源或输入文件。
- 只有在赛事版权平台、具体节目排期和可信人工核验都没有结果时才显示“转播待定”；不能因为缺少逐场节目单就把已知赛事版权平台抹掉。若只找到赛事版权平台或第三方排期参考，则显示平台并保留“赛前复核”说明。
- 队徽缺失、来源不是官网或本地文件无法读取时，正式渲染必须失败并提示补齐队徽；只有明确使用 `--allow-text-crest` 的内部排版草稿才允许文字占位，草稿不得作为正式交付。
- 脚本无法运行时至少交付结构化 JSON 和可复制的 SVG/HTML 方案。
- 对来源冲突保留两个来源并标记“需要人工确认”，不擅自选择一个作为事实。
