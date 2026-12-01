"""歌词库取词：给她一个「从歌词库挑歌」的工具。

背景：唱歌插件（dafeiyu_sing）只认旋律、歌词现编，她老是唱那几首。
歌词接龙插件（lyricnext）在 data/lyrics_data 里放了一个歌词库，
这个插件把「挑歌 → 读歌词」做成 LLM 工具，让她每次能换新歌。

工具：
  pick_lyrics(keyword)   挑一首歌，返回歌名 + 前 N 行歌词
  list_lyrics(keyword)   列出歌名（不返回歌词）
"""
from __future__ import annotations

import os
import random
import re

from astrbot.api import logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Context, Star, register

PLUGIN_NAME = "astrbot_plugin_lyric_pick"


def _default_lyrics_dir() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.dirname(os.path.dirname(here))  # ...\astrbot\data
    return os.path.join(data_dir, "lyrics_data")


@register(PLUGIN_NAME, "大肥鱼", "歌词库取词：给她挑歌用", "1.0.0")
class LyricPickPlugin(Star):
    def __init__(self, context: Context, config: dict | None = None) -> None:
        super().__init__(context)
        self.conf = config or {}

    # ---------- 内部 ----------

    def _lyrics_dir(self) -> str:
        explicit = str(self.conf.get("lyrics_dir") or "").strip()
        return explicit if explicit and os.path.isdir(explicit) else _default_lyrics_dir()

    def _songs(self) -> list[str]:
        d = self._lyrics_dir()
        if not os.path.isdir(d):
            return []
        try:
            return sorted(
                os.path.splitext(f)[0]
                for f in os.listdir(d)
                if f.lower().endswith(".txt")
            )
        except Exception as e:
            logger.debug(f"[lyric_pick] 读歌词目录失败: {e!r}")
            return []

    def _read(self, song: str) -> list[str]:
        d = self._lyrics_dir()
        path = os.path.join(d, f"{song}.txt")
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                raw = f.read()
        except Exception:
            return []
        lines = [ln.strip() for ln in raw.splitlines()]
        # 丢掉空行和纯标点行
        return [ln for ln in lines if ln and re.search(r"[\w\u4e00-\u9fff]", ln)]

    def _pick(self, keyword: str) -> str:
        songs = self._songs()
        if not songs:
            return ""
        kw = str(keyword or "").strip()
        if kw:
            hit = [s for s in songs if kw.lower() in s.lower()]
            if hit:
                return random.choice(hit)
        style = str(self.conf.get("default_style") or "").strip()
        if style and not kw:
            hit = [s for s in songs if style.lower() in s.lower()]
            if hit:
                return random.choice(hit)
        return random.choice(songs)

    # ---------- 工具 ----------

    @filter.llm_tool(name="pick_lyrics")
    async def pick_lyrics(self, event: AstrMessageEvent, keyword: str = ""):
        '''从歌词库挑一首歌的歌词。想唱歌、想换首歌、对方点歌时用它拿歌词，
        再用 sing_song 套进旋律里唱。别每次都唱同一首。

        Args:
            keyword(string): 歌名或歌手关键词，空着就随机挑一首
        '''
        songs = self._songs()
        if not songs:
            return "歌词库还是空的（data/lyrics_data 里没有 .txt）。可以让主人装一下歌词插件，或者你直接用现编的歌词唱。"
        name = self._pick(keyword)
        if not name:
            return "没找到匹配的歌，换个关键词试试。"
        lines = self._read(name)
        if not lines:
            return f"《{name}》这个文件读不出歌词，换一首吧。"
        try:
            n = max(6, min(60, int(self.conf.get("max_lines", 24) or 24)))
        except (TypeError, ValueError):
            n = 24
        body = "\n".join(lines[:n])
        more = f"（全曲共 {len(lines)} 行，这是前 {n} 行）" if len(lines) > n else "（全曲）"
        return (
            f"《{name}》{more}\n{body}\n\n"
            "—— 唱的时候把它套进旋律里：每句别太长（一句 4~11 个字），"
            "可以按旋律句数截断或改写；想换一首就再调一次 pick_lyrics。"
        )

    @filter.llm_tool(name="list_lyrics")
    async def list_lyrics(self, event: AstrMessageEvent, keyword: str = ""):
        '''列出歌词库里有哪些歌。想找某个风格的歌、或确认有没有某首歌时用。

        Args:
            keyword(string): 关键词过滤，空着就列全部（只返回前 60 个）
        '''
        songs = self._songs()
        if not songs:
            return "歌词库是空的。"
        kw = str(keyword or "").strip()
        if kw:
            songs = [s for s in songs if kw.lower() in s.lower()]
        if not songs:
            return f"歌词库里没有含「{kw}」的歌。"
        head = "、".join(f"《{s}》" for s in songs[:60])
        tail = f"\n（共 {len(songs)} 首，只列前 60 个）" if len(songs) > 60 else f"\n（共 {len(songs)} 首）"
        return head + tail

    # ---------- 命令 ----------

    @filter.command("歌词库", alias={"lyriclib"})
    async def cmd_lib(self, event: AstrMessageEvent):
        """看看歌词库里有多少首。"""
        songs = self._songs()
        if not songs:
            yield event.plain_result("歌词库是空的，先装歌词插件或往 data/lyrics_data 里放 .txt。")
            return
        sample = "、".join(f"《{s}》" for s in random.sample(songs, min(10, len(songs))))
        yield event.plain_result(f"歌词库共 {len(songs)} 首。随手挑几首：{sample}")
