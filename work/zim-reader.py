from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
import tkinter as tk
from tkinter import filedialog, ttk

from libzim.reader import Archive
from libzim.search import Query, Searcher
from libzim.suggestion import SuggestionSearcher

LIBRARY = Path(__file__).resolve().parents[1] / "outputs" / "Books-and-Papers"


class Article(HTMLParser):
    blocks = {"article", "section", "div", "p", "br", "li", "blockquote", "tr", "h1", "h2", "h3", "h4"}
    hidden = {"head", "script", "style", "svg", "nav", "template", "figure"}

    def __init__(self):
        super().__init__()
        self.paragraphs = []
        self.buffer = []
        self.suppressed = []
        self.heading = False

    def flush(self):
        text = " ".join("".join(self.buffer).split())
        if text:
            self.paragraphs.append(("heading" if self.heading else "body", text))
        self.buffer.clear()

    def handle_starttag(self, tag, attrs):
        if tag in self.hidden:
            self.suppressed.append(tag)
        elif not self.suppressed and tag in self.blocks:
            self.flush()
            self.heading = tag in {"h1", "h2", "h3", "h4"}
            if tag == "li":
                self.buffer.append("• ")
        elif not self.suppressed and tag in {"td", "th"}:
            self.buffer.append("  ")

    def handle_endtag(self, tag):
        if self.suppressed:
            if tag == self.suppressed[-1]:
                self.suppressed.pop()
        elif tag in self.blocks:
            self.flush()
            self.heading = False

    def handle_data(self, data):
        if not self.suppressed:
            self.buffer.append(data)


def search(archive, query):
    paths = []
    if archive.has_entry_by_title(query):
        paths.append(archive.get_entry_by_title(query).path)
    suggestions = SuggestionSearcher(archive).suggest(query)
    paths.extend(suggestions.get_results(0, 12))
    if archive.has_fulltext_index:
        terms = " ".join(re.findall(r"[^\W_]+", query))
        if terms:
            matches = Searcher(archive).search(Query().set_query(terms)).get_results(0, 80)
            paths.extend(result.path for result in matches)
    return [(archive.get_entry_by_path(path).title, path) for path in dict.fromkeys(paths)]


def read_article(archive, path):
    entry = archive.get_entry_by_path(path)
    seen = set()
    while entry.is_redirect:
        if entry.path in seen:
            raise ValueError("This article has a circular redirect.")
        seen.add(entry.path)
        entry = entry.get_redirect_entry()
    item = entry.get_item()
    mime = item.mimetype.split(";", 1)[0]
    if mime not in {"text/html", "application/xhtml+xml", "text/plain"}:
        raise ValueError("This entry is not a text article.")
    text = bytes(item.content).decode("utf-8", "replace")
    if mime == "text/plain":
        return entry.title, [("body", block) for block in text.split("\n\n")]
    article = Article()
    article.feed(text)
    article.close()
    article.flush()
    return entry.title, article.paragraphs


class Reader:
    paper = "#fbfaf7"
    ink = "#232921"
    muted = "#59665c"
    sidebar = "#edf0e9"

    def __init__(self, root):
        self.root = root
        self.archive = None
        self.results = []
        self.generation = 0
        self.font_size = 18
        self.worker = ThreadPoolExecutor(max_workers=1)
        root.title("ZIM Reader")
        root.geometry("1120x760")
        root.minsize(700, 460)
        root.configure(bg=self.paper)

        bar = tk.Frame(root, bg="#243b31", padx=24, pady=14)
        bar.pack(fill="x")
        tk.Label(bar, text="ZIM Reader", font=("Helvetica Neue", 22, "bold"),
                 bg="#243b31", fg="#ffffff").pack(side="left")
        self.archives = sorted(LIBRARY.glob("*.zim"))
        self.archive_choice = ttk.Combobox(bar, state="readonly", width=36)
        self.archive_choice.pack(side="right", padx=(10, 0))
        self.archive_choice.bind("<<ComboboxSelected>>", lambda _: self.open_selected())
        ttk.Button(bar, text="Open ZIM…", command=self.choose_file).pack(side="right")

        panes = ttk.Panedwindow(root, orient="horizontal")
        panes.pack(fill="both", expand=True)
        side = tk.Frame(panes, bg=self.sidebar, width=292, padx=16, pady=20)
        view = tk.Frame(panes, bg=self.paper)
        panes.add(side, weight=0)
        panes.add(view, weight=1)
        tk.Label(side, text="Search articles", bg=self.sidebar, fg=self.ink,
                 font=("Helvetica Neue", 14, "bold")).pack(anchor="w", pady=(0, 8))
        row = tk.Frame(side, bg=self.sidebar)
        row.pack(fill="x")
        self.query = ttk.Entry(row, width=19, font=("Helvetica Neue", 14))
        self.query.pack(side="left", fill="x", expand=True)
        self.query.bind("<Return>", self.run_search)
        ttk.Button(row, text="Search", command=self.run_search).pack(side="right", padx=(5, 0))
        self.status = tk.StringVar()
        tk.Label(side, textvariable=self.status, wraplength=244, justify="left",
                 bg=self.sidebar, fg=self.muted).pack(anchor="w", pady=(12, 6))
        result_area = tk.Frame(side, bg=self.sidebar)
        result_area.pack(fill="both", expand=True)
        self.listing = tk.Listbox(result_area, width=25, bg=self.sidebar, fg=self.ink,
                                  selectbackground="#c5dccb", selectforeground=self.ink,
                                  font=("Helvetica Neue", 14), relief="flat", highlightthickness=0,
                                  exportselection=False, activestyle="none")
        self.listing.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(result_area, command=self.listing.yview)
        scrollbar.pack(side="right", fill="y")
        self.listing.configure(yscrollcommand=scrollbar.set)
        self.listing.bind("<<ListboxSelect>>", self.open_result)

        toolbar = tk.Frame(view, bg=self.paper, padx=22, pady=10)
        toolbar.pack(fill="x")
        ttk.Button(toolbar, text="A+", width=4, command=lambda: self.resize_text(1)).pack(side="right")
        ttk.Button(toolbar, text="A−", width=4, command=lambda: self.resize_text(-1)).pack(side="right")
        text_frame = tk.Frame(view, bg=self.paper)
        text_frame.pack(fill="both", expand=True)
        self.article = tk.Text(text_frame, wrap="word", padx=40, pady=10, bg=self.paper,
                               fg=self.ink, relief="flat", highlightthickness=0, cursor="arrow")
        self.article.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(text_frame, command=self.article.yview)
        scroll.pack(side="right", fill="y")
        self.article.configure(yscrollcommand=scroll.set, state="disabled")
        self.article.tag_configure("title", font=("Georgia", 34, "bold"), spacing3=10)
        self.article.tag_configure("meta", font=("Helvetica Neue", 12), foreground=self.muted, spacing3=22)
        self.resize_text(0)
        self.render("Offline library", [("body", "Search for an article to begin.")])
        root.bind("<Command-f>", lambda _: self.query.focus_set())
        root.bind("<Command-o>", lambda _: self.choose_file())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh_choices()
        if self.archives:
            self.archive_choice.current(0)
            self.open_selected()
        else:
            self.status.set("Open a .zim archive to begin.")
        self.query.focus_set()

    def resize_text(self, delta):
        self.font_size = max(12, min(30, self.font_size + delta))
        self.article.tag_configure("body", font=("Georgia", self.font_size), spacing2=6, spacing3=13)
        self.article.tag_configure("heading", font=("Helvetica Neue", self.font_size + 5, "bold"),
                                   spacing1=10, spacing3=8)

    def refresh_choices(self):
        self.archive_choice.configure(values=[path.stem.replace("_", " ") for path in self.archives])

    def choose_file(self):
        path = filedialog.askopenfilename(initialdir=LIBRARY, filetypes=[("ZIM archives", "*.zim")])
        if path:
            source = Path(path)
            if source not in self.archives:
                self.archives.append(source)
                self.refresh_choices()
            self.archive_choice.current(self.archives.index(source))
            self.open_selected()

    def submit(self, operation, callback):
        self.generation += 1
        generation = self.generation
        future = self.worker.submit(operation)

        def finish():
            if generation != self.generation:
                return
            if not future.done():
                self.root.after(35, finish)
                return
            try:
                result = future.result()
            except (OSError, ValueError, RuntimeError, KeyError) as error:
                self.status.set(str(error))
                return
            callback(result)

        self.root.after(35, finish)

    def open_selected(self):
        self.archive = None
        path = self.archives[self.archive_choice.current()]
        self.listing.delete(0, "end")
        self.results = []
        self.status.set("Opening archive…")
        self.render(path.stem.replace("_", " "), [("body", "Search for an article to begin.")])

        def opened(archive):
            self.archive = archive
            self.status.set("Full-text search available" if archive.has_fulltext_index else "Search by article title")
            if self.query.get().strip():
                self.run_search()

        self.submit(lambda: Archive(str(path)), opened)

    def run_search(self, _event=None):
        archive = self.archive
        query = self.query.get().strip()
        if archive is None or not query:
            return
        self.listing.delete(0, "end")
        self.results = []
        self.status.set("Searching…")

        def show(results):
            self.results = results
            for title, _ in results:
                self.listing.insert("end", title)
            self.status.set(f"{len(results)} results" if results else "No articles found.")
            if results:
                self.listing.selection_set(0)
                self.open_result()

        self.submit(lambda: search(archive, query), show)

    def open_result(self, _event=None):
        selection = self.listing.curselection()
        archive = self.archive
        if not selection or archive is None:
            return
        _, path = self.results[selection[0]]
        source = self.archives[self.archive_choice.current()].name
        self.submit(lambda: read_article(archive, path), lambda result: self.render(*result, source))

    def render(self, title, paragraphs, source=""):
        self.article.configure(state="normal")
        self.article.delete("1.0", "end")
        self.article.insert("end", title + "\n", "title")
        if source:
            self.article.insert("end", source + "\n", "meta")
        for style, paragraph in paragraphs:
            if paragraph.strip() and paragraph.strip() != title:
                self.article.insert("end", paragraph + "\n", style)
        self.article.configure(state="disabled")
        self.article.yview_moveto(0)

    def close(self):
        self.worker.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    reader = Reader(root)
    if "--smoke-test" in sys.argv:
        def check():
            if reader.archive is None:
                root.after(50, check)
            elif not reader.query.get():
                reader.query.insert(0, "Photosynthesis")
                reader.run_search()
                root.after(50, check)
            elif "oxygenic photosynthesis" in reader.article.get("1.0", "end").lower():
                print("Rendered Photosynthesis from the offline archive", flush=True)
                reader.close()
            else:
                root.after(50, check)
        root.after(50, check)
        root.after(15000, lambda: (print("Reader smoke test timed out", file=sys.stderr), reader.close(), sys.exit(1)))
    root.mainloop()
