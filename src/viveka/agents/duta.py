from __future__ import annotations

from abc import ABC, abstractmethod

from viveka.models import RawItem


class DutaAgent(ABC):
    @abstractmethod
    async def fetch(self) -> list[RawItem]:
        ...

    async def run(self) -> list[RawItem]:
        return await self.fetch()


class HNDuta(DutaAgent):
    async def fetch(self) -> list[RawItem]:
        from viveka.sources.hn import fetch_hn_items
        return await fetch_hn_items()


class ArxivDuta(DutaAgent):
    async def fetch(self) -> list[RawItem]:
        from viveka.sources.arxiv import fetch_arxiv_items
        return await fetch_arxiv_items()


class RSSBlogDuta(DutaAgent):
    def __init__(self, name: str, url: str) -> None:
        self._name = name
        self._url = url

    async def fetch(self) -> list[RawItem]:
        from viveka.sources.rss import fetch_rss_items
        return await fetch_rss_items(self._name, self._url)


class GithubTrendingDuta(DutaAgent):
    async def fetch(self) -> list[RawItem]:
        from viveka.sources.github import fetch_github_trending_items
        return await fetch_github_trending_items()


class HFPapersDuta(DutaAgent):
    async def fetch(self) -> list[RawItem]:
        from viveka.sources.hf_papers import fetch_hf_papers_items
        return await fetch_hf_papers_items()
