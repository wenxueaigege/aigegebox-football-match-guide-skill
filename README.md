# aigegebox-football-match-guide

> 格格的工具箱公开 Skill：把球队赛程整理成中国大陆球迷看得懂、找得到、可以保存的赛季看球指南。

**English summary:** An agent skill for organizing a men's first-team football season schedule, verifying mainland-China broadcast information, and rendering a team-branded fixture poster with a coverage report.

**先看一份实际输出**　[阿森纳赛季海报](skills/aigegebox-football-match-guide/examples/posters/arsenal-2026-27/poster-preview.png) · [赛事覆盖与核验记录](skills/aigegebox-football-match-guide/examples/posters/arsenal-2026-27/coverage.json)

这张图最后核验于 2026-09-02，只展示排版与当时已知的比赛。要看接下来的比赛，请按下方提示重新查询官方赛程和转播安排。旧快照未通过时效检查时，先补查来源；只改日期无法更新赛程。

## 它解决什么问题

一支球队的联赛、国内杯赛、欧战、超级杯和友谊赛往往分散在不同来源，转播渠道也不统一。这个 Skill 会根据球队、赛季和地区，整理可确认的比赛，标注赛事分类、比赛时间、场地、主客场和中国大陆转播信息，并按月份统一生成适合保存和分享的完整赛季长图。

它的重点不是用 AI 生成一张“看起来像赛程”的图片，而是：

> 先核对数据，再用确定性的 SVG/HTML 模板排版。

## 快速使用

安装后，在支持 Agent Skills 的智能体中输入：

```text
$aigegebox-football-match-guide
请生成阿森纳 2026/27 赛季中国大陆看球指南。
以当前日期为查询基准，保留所有未结束比赛；
没有官方确认的数据标记为待定，不要猜测。
```

也可以替换为其他球队，例如皇家马德里、拜仁慕尼黑或北京国安。

## 安装

如需复现特定版本，请查看 [v1.2.1 标签](https://github.com/wenxueaigege/aigegebox-football-match-guide-skill/tree/v1.2.1)。以下命令安装主分支。此前 `1.0.1` 使用的目录 `skills/football-match-guide/` 已迁移为下面的新路径；旧路径只保留迁移说明，不再作为可安装 Skill。

通过 Codex Skill Installer 安装：

```bash
python3 ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --url https://github.com/wenxueaigege/aigegebox-football-match-guide-skill/tree/main/skills/aigegebox-football-match-guide
```

安装后重新打开 Codex 会话，再使用 `$aigegebox-football-match-guide` 调用。

## 平台兼容与安装方式

这个项目是“Agent Skill”，不是所有聊天 App 都能直接安装的插件。要完整生成海报，平台至少需要能够读取 `SKILL.md`、运行随附的 Python 脚本、写入输出文件，并在允许时访问官方赛程来源。

| 平台或环境 | 使用方式 | 能力边界 |
| --- | --- | --- |
| Codex | 使用上面的 GitHub 安装命令 | 当前版本可完整运行 |
| 通义千问 / 阿里云百炼智能体 | 将 Skill 目录打包成 ZIP，在百炼“自定义 Skill”中上传，再添加到智能体 | 可完整运行，但以百炼的脚本执行、联网和文件权限为准 |
| 火山 ArkClaw 等 Agent 环境 | 按平台自己的 Skill/ClawHub 安装方式导入 | 不能直接套用 Codex 安装命令，需先验证脚本和依赖 |
| 普通千问、普通豆包聊天窗口 | 可粘贴 `SKILL.md` 或提供 JSON 让模型参考 | 不保证能运行脚本、生成 SVG/PNG 或自动下载队徽 |

### 百炼上传版

百炼自定义 Skill 要求 ZIP 根目录直接包含 `SKILL.md`。在本仓库中进入 Skill 目录后打包：

```bash
cd skills/aigegebox-football-match-guide
zip -r ~/Desktop/aigegebox-football-match-guide-qwen.zip \
  SKILL.md agents assets examples references scripts teams
```

然后在百炼控制台的“自定义 Skill”中上传这个 ZIP，审核通过后添加到智能体。ZIP 包不应包含 Git 历史、个人记忆、服务器配置、密钥或大体积试运行输出。

### 普通用户怎么用

对不熟悉 Agent 的球迷，最稳妥的路径仍然是后续提供网页生成器。Skill 主要服务于会使用 Codex、百炼智能体、ArkClaw 等 Agent 的用户；网页生成器则负责让普通用户选择球队后直接生成，不要求他们理解 Skill、Python 或 GitHub。

## 默认范围

- 默认地区：中国大陆（`CN-mainland`）。
- 默认对象：男子成年一线队。
- 默认覆盖：联赛、国内杯赛、联赛杯、洲际赛事、超级杯、世俱杯、资格赛、附加赛和官方友谊赛。
- 默认只展示查询基准日之后尚未结束的比赛；原始数据和覆盖报告仍保留完整历史记录。
- 女子队、预备队和青年队不会混入结果，除非用户明确指定。

## 数据与准确性规则

- 每次正式生成都重新检查俱乐部、赛事组织方、近期改期公告和中国大陆视频渠道；未通过新鲜度检查时不输出“最新海报”。
- 赛程优先使用俱乐部、联赛、杯赛或赛事组织方的官方来源。
- 中国大陆转播优先使用版权平台、央视及相关频道的官方节目安排。
- 未确认的对手、日期、时间、场地或转播渠道显示为“待定”，不凭常识补全。
- 每场转播信息保留来源、状态和更新时间；没有可靠来源时显示“转播待定”。
- 用户提供的海报或对话记录可以作为辅助参考，但不会冒充官方来源。
- 生成结果会附带赛事覆盖检查、待确认项目和最后检查时间。

## 队徽规则

- 队徽库已有经过核验的官方资源时直接复用。
- 队徽库没有资源时，必须从对应俱乐部官网获取，并登记资源来源页面。
- 不使用搜索引擎缩略图、第三方球队资料站、AI 重绘或文字盾牌作为正式队徽。
- 队徽保持原始宽高比，不拉伸变形；公开或商业传播前请自行确认商标使用许可。

## 输出内容

通常会生成：

- 完整赛季看球长图：SVG 矢量母版。
- HTML 预览版：方便在浏览器检查和保存。
- 4 倍高清 PNG：用于手机保存、打印或分享。
- 覆盖检查报告：已发现赛事、待覆盖赛事、转播确认数和待定项目。

本项目已取消独立分享卡片输出，避免维护两套重复的视觉结果。

## 示例入口

当前公开包中的结构化示例：

| 球队 | 示例状态 | 文件 |
| --- | --- | --- |
| 阿森纳 | 历史样例 · 2026-09-02 核验 | [`JSON`](skills/aigegebox-football-match-guide/examples/arsenal-2026-27-real-2026-08-09.normalized.json) · [`海报预览`](skills/aigegebox-football-match-guide/examples/posters/arsenal-2026-27/poster-preview.png) |
| 皇家马德里 | 历史样例 · 2026-08-08 核验 | [`JSON`](skills/aigegebox-football-match-guide/examples/real-madrid-2026-27-2026-08-08.json) · [`海报预览`](skills/aigegebox-football-match-guide/examples/posters/real-madrid-2026-27/poster-preview.png) |
| 拜仁慕尼黑 | 历史样例 · 2026-08-09 核验 | [`JSON`](skills/aigegebox-football-match-guide/examples/bayern-munich-2026-27-2026-08-09.json) · [`海报预览`](skills/aigegebox-football-match-guide/examples/posters/bayern-munich-2026-27/poster-preview.png) |

示例海报使用同一套确定性排版脚本生成；阿森纳和皇马复用已经验证过的输出，拜仁用于验证德甲、德国杯和超级杯等赛事配置。未公布的欧冠赛程和中国大陆转播信息会明确显示“待定”。

### 海报预览

<table>
  <tr>
    <td align="center"><img src="skills/aigegebox-football-match-guide/examples/posters/arsenal-2026-27/poster-preview.png" width="220" alt="阿森纳 2026/27 赛季看球指南海报"><br>阿森纳</td>
    <td align="center"><img src="skills/aigegebox-football-match-guide/examples/posters/real-madrid-2026-27/poster-preview.png" width="220" alt="皇家马德里 2026/27 赛季看球指南海报"><br>皇家马德里</td>
    <td align="center"><img src="skills/aigegebox-football-match-guide/examples/posters/bayern-munich-2026-27/poster-preview.png" width="220" alt="拜仁慕尼黑 2026/27 赛季看球指南海报"><br>拜仁慕尼黑</td>
  </tr>
</table>

每个预览目录同时保留 `season-poster.svg`、`season-poster.html`、4 倍 PNG 的渲染清单和覆盖报告，方便查看代码之外的实际成品。

## 目录结构

实际 Skill 位于 `skills/aigegebox-football-match-guide/`：

- `SKILL.md`：触发条件、工作流程和失败处理。
- `scripts/`：规范化、校验、覆盖检查和海报渲染脚本。
- `references/`：赛程、转播、队徽、校验和排版规则。
- `teams/`：球队名称、颜色、队徽和赛事配置。
- `examples/`：结构化赛程输入示例。
- `assets/`：官方队徽和确定性排版资源。

## 当前限制

- 不做后台实时同步；再次生成时才重新检查来源。
- 转播安排可能临时调整，海报底部仍以“中国大陆当地实际播出安排”为准。
- 不做 OCR，不承诺扫描版文件或复杂外部数据的自动恢复。
- 不包含服务器部署、API Key、付费体育数据接口或自动支付功能。

## 公共资料库与资料回流

Skill 规则、渲染器和球队资料分开维护。球队档案、官方队徽来源、赛季快照和来源索引存放在独立资料库：

<https://github.com/wenxueaigege/aigegebox-football-match-data>

生成时遵循“先读本地缓存，再读公共资料库，再核验官方来源”的顺序。缓存只用于减少重复工作，不能代替最新核验；公共资料库不可访问时，回退到 Skill 内置示例。

海报生成不会自动修改 Skill、GitHub 或公共资料库。只有用户明确同意后，才会生成脱敏候选资料包；候选包不包含二维码网址、署名、IP、本地路径、账号或聊天上下文，并且必须经过人工审核后才进入公开资料库。服务器受控提交接口由“格格的工具箱”主线程单独建设，本 Skill 不负责部署。

## 反馈与来源标记

注意：`--no-qr` 只关闭二维码，页脚仍有默认网址。要在不允许网址的平台分享，请先检查成图，不要直接发布。

欢迎通过 GitHub Issues 反馈数据遗漏、排版问题或新的球队需求。每次生成前，Skill 只先确认两件事：球队，以及是否挂链接。选择“是”后再填写二维码目标网址、底部显示网址和署名；只给一个网址时二维码和底部默认使用同一网址。选择“否”时使用 `--no-qr`，不放二维码。历史上带 `from=football-match-guide` 的链接继续兼容；当前默认二维码使用 `http://www.wenxueaigege.com`。脚本参数仍支持 `--qr-url`、`--footer-url` 和 `--footer-label` 分别控制细节。

仓库地址：<https://github.com/wenxueaigege/aigegebox-football-match-guide-skill>

### 版本迁移

- `1.0.1`：历史发布包，继续保留用于回滚和其他平台兼容。
- `1.1.0`：增加公共资料缓存读取、脱敏贡献候选包、数据集校验和完整回归测试，并统一 Skill 目录名。
- `1.2.0`：默认改为按月份统一展示全部赛事。
- `1.2.1`：增加正式生成前的数据新鲜度门禁、醒目赛事标签，并修正北京时间跨日与阿森纳欧冠联赛阶段数据。
- 从旧路径升级时，请先卸载或移出旧的 `football-match-guide` 安装目录，再安装新路径，避免同名 Skill 重复发现。
