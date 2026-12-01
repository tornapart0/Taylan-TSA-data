"""Read candidate text from local ZIM articles without extracting the archive."""
import json
import sys
from html.parser import HTMLParser
from pathlib import Path

from libzim.reader import Archive
from libzim.search import Query, Searcher
from libzim.suggestion import SuggestionSearcher


class ArticleText(HTMLParser):
    hidden = {"head", "script", "style", "svg", "nav", "template"}
    blocks = {"article", "br", "dd", "div", "dt", "h1", "h2", "h3", "li", "p", "section", "td", "th"}

    def __init__(self):
        super().__init__()
        self.parts = []
        self.suppressed = []

    def handle_starttag(self, tag, attrs):
        if tag in self.hidden:
            self.suppressed.append(tag)
        elif not self.suppressed and tag in self.blocks:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if self.suppressed and tag == self.suppressed[-1]:
            self.suppressed.pop()
        elif not self.suppressed and tag in self.blocks:
            self.parts.append(" ")

    def handle_data(self, data):
        if not self.suppressed:
            self.parts.append(data)


def find_paths(archive, terms):
    query = " ".join(terms)
    if archive.has_fulltext_index:
        searcher = Searcher(archive)
        matches = list(searcher.search(Query().set_query(query)).get_results(0, 6))
        if len(matches) < 6 and len(terms) > 1:
            broad_query = " OR ".join(terms)
            matches.extend(searcher.search(Query().set_query(broad_query)).get_results(0, 6))
        return list(dict.fromkeys(result.path for result in matches))[:6]

    suggestions = SuggestionSearcher(archive)
    matches = {}
    for size in (3, 2, 1):
        for offset in range(len(terms) - size + 1):
            phrase = " ".join(terms[offset:offset + size])
            for path in suggestions.suggest(phrase).get_results(0, 2):
                matches[path] = max(size, matches.get(path, 0))
    return sorted(matches, key=matches.get, reverse=True)[:6]


def search_archive(filename, terms):
    archive = Archive(filename)
    articles = []
    seen = set()
    for path in find_paths(archive, terms):
        entry = archive.get_entry_by_path(path)
        for _ in range(10):
            if not entry.is_redirect:
                break
            entry = entry.get_redirect_entry()
        if entry.is_redirect:
            continue
        item = entry.get_item()
        if item.path in seen or item.size > 8_000_000:
            continue
        mime = item.mimetype.split(";", 1)[0]
        if mime not in {"text/html", "application/xhtml+xml", "text/plain"}:
            continue
        seen.add(item.path)
        text = bytes(item.content).decode("utf-8", errors="replace")
        if mime != "text/plain":
            parser = ArticleText()
            parser.feed(text)
            parser.close()
            text = "".join(parser.parts)
        text = " ".join(text.split())[:300_000]
        if text:
            articles.append({"title": item.title, "path": item.path, "text": text})
    return articles


def main():
    request = json.load(sys.stdin)
    results = []
    errors = []
    for filename in request["archives"]:
        name = Path(filename).name
        try:
            results.extend({"name": name, **article} for article in search_archive(filename, request["terms"]))
        except Exception as error:
            errors.append(f"Could not search {name}: {error}")
    json.dump({"articles": results, "errors": errors}, sys.stdout)


if __name__ == "__main__":
    main()
