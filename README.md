# astrbot_plugin_lyric_pick

给 AstrBot 的机器人一个「从歌词库挑歌」的工具——她唱歌时不用老是那几首。

配合唱歌插件（如 `astrbot_plugin_dafeiyu_sing`）和歌词库（如 `astrbot_plugin_lyricnext`）用。

## 为什么要有这个插件

`lyricnext` 把歌词放在 `data/lyrics_data` 里，但只提供聊天命令（`/lyrics view` 之类），
模型没法自己翻。这个插件把「挑歌 → 读歌词」做成 LLM 工具，她调一次就能拿到一首歌的歌词，
再套进旋律里唱，每次能换新的。

## 工具

| 工具 | 作用 |
|---|---|
| `pick_lyrics(keyword)` | 随机或按关键词挑一首，返回歌名 + 前 N 行歌词 |
| `list_lyrics(keyword)` | 列出歌词库里有哪些歌 |

## 命令

- `/歌词库`：看总数和随手几首

## 配置

| 键 | 默认 | 说明 |
|---|---|---|
| `lyrics_dir` | 空 | 留空用 `data/lyrics_data`（lyricnext 装好后自动生成） |
| `max_lines` | 24 | 每次返回多少行 |
| `default_style` | 空 | 随机挑时优先的关键词 |

## 安装

```bash
cd AstrBot/data/plugins
git clone https://github.com/lingchenyinmeng/astrbot_plugin_lyric_pick.git
```

重启或重载插件即可。歌词目录里放 `.txt`（一行一句）就会被认成歌词。

## 兼容

- AstrBot >= 4.18
- 不依赖任何第三方库
