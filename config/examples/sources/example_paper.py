"""Example Paper: RSS feeds.

TEMPLATE for a source's scraper: how to read it. See example_paper.toml.
"""

from __future__ import annotations

from mynews.scrapers.rss import RssScraper


class ExamplePaper(RssScraper):

    description = "RSS feeds, in the feed's own order."    # shown by: python -m mynews --list
    drop_query = False             # True = cut everything after "?" from links (tracking codes)

    # That's all a paper with RSS feeds needs.
    #
    # No feed for the front page? Use type = "homepage" in the TOML file and read the page here.
    # Yield the stories in the page's own order; cleaning, limits and ranking are done for you:
    #
    #     def read_homepage(self, feed):
    #         page = self.get(feed.url).text
    #         for ... in ...:
    #             yield self.story(feed, title, url, summary, image=image)
    #
    # A complete example: mynews/scrapers/folha.py
