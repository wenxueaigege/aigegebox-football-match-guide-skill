# 中国大陆转播数据规范

每场比赛的 `broadcasts` 为数组，允许多个平台：

```json
[
  {
    "region": "CN-mainland",
      "platform": "咪咕视频",
      "mediaType": "video",
      "channel": "足球频道",
      "status": "confirmed",
      "source": "https://example.com/official-broadcast",
      "sourceKind": "official-rights",
      "updatedAt": "2026-08-08",
      "note": ""
  }
]
```

允许的状态：`confirmed`、`scheduled`、`recheck`、`pending`、`tbd`、`changed`。

允许的 `mediaType`：`video`、`audio`、`text`、`interactive`、`unknown`。只有 `video` 可以进入海报展示层。

可选的 `sourceKind` 用于区分来源层级：

- `official-rights`：版权平台、央视或赛事组织方公布的赛事/地区版权信息或逐场安排。
- `official-club`：俱乐部官方直播、PPV 或明确指向该场比赛的官方页面。
- `listing-reference`：直播吧等第三方赛事排期参考，只能配合 `scheduled` 使用。
- `user-reference`：用户提供的海报或人工整理，只能作为辅助参考。

新增字段：

- `sourceTier`：`official-schedule`、`official-rights`、`official-club` 或 `reference-listing`。
- `sourceUrl`：可回查的节目单、赛事页或参考页；旧字段 `source` 继续兼容。
- `evidence`：简短记录该渠道为何与本场比赛有关。
- `checkedAt`：本条渠道最后复核时间。

海报展示前必须先过滤媒体类型。含有“互动直播”“图文直播”“文字直播”“比分直播”“数据直播”等标识的记录，即使来源可靠，也只保留在原始资料和覆盖报告中，不作为视频渠道显示。

- `confirmed`：官方或版权平台已明确确认。
- `scheduled`：已知版权平台、平台节目单或可靠排期页面已经列出，但具体场次仍可能变化；如果只是赛事版权平台信息，必须在 `note` 中写明“赛事版权平台，具体场次节目排期仍需赛前复核”；如果来源是第三方排期页面，必须在 `note` 中写明“排期参考，不等于版权确认，赛前复核”。
- `recheck`：已有明确视频渠道参考，但尚未取得本场官方最终节目单。海报显示为“平台名（赛前复核）”。
- `pending`：新数据推荐使用；语义等同旧数据中的 `tbd`，均不显示具体平台。
- `tbd`：尚未公布。
- `changed`：原安排发生变化，需在 `note` 说明。

只有版权平台、节目排期和可信人工核验都没有任何可靠来源时才使用 `tbd`。已知赛事版权平台可以先以 `scheduled` 展示；如果只有第三方排期参考，只有明确属于视频观看的渠道才可以进入海报，并标记为非官方视频参考。海报必须注明：`视频渠道以中国大陆当地实际播出安排为准；非官方参考渠道的稳定性和合法性请自行判断`。
