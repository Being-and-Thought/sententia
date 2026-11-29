"""The site builds from the repo's Markdown: python3 -m tests.test_web (or pytest)."""
import re

from web import build


def test_markdown_subset():
    html = build.markdown("# T\n\nSee [the research](RESEARCH.md) and `a<b>`.\n\n"
                          "| A | B |\n|---|---|\n| **x** | *y* |\n\n```\nkeep <this>\n```\n- one\n- two")
    assert "<h1>T</h1>" in html and 'href="../research/"' in html and "<code>a&lt;b&gt;</code>" in html
    assert "<td><strong>x</strong></td><td><em>y</em></td>" in html and "---" not in html
    assert "<pre><code>keep &lt;this&gt;</code></pre>" in html and "<li>two</li>" in html
    assert '<a href="https://doi.org/1/a(1)b">' in build.markdown("- see https://doi.org/1/a(1)b")
    assert '<a href="https://doi.org/1/a(1)b">DOI</a>' in build.markdown("[DOI](https://doi.org/1/a(1)b)")
    assert "<ol><li>first</li><li>second</li></ol>" in build.markdown("1. first\n2. second"), "numbered lists"
    assert '<img src="x.png" alt="">' in build.markdown('<p>\n  <img src="x.png" alt="">\n</p>'), "raw HTML passes"


def test_site_builds_with_every_page():
    out = build.build()
    for name, _ in build.PAGES.values():
        text = (out / name / "index.html").read_text()
        local_md = re.search(r'href="(?!https://)[^"]*\.md"', text)
        assert not local_md, f"{name} links to a Markdown file in the repo: {local_md.group()}"
        assert ".html\"" not in text.replace('"index.html"', ""), f"{name} links to an address ending in .html"
        assert f'url={name}/' in (out / f"{name}.html").read_text(), "the old address forwards to the new one"
    assert "sen install" in (out / "index.html").read_text()


if __name__ == "__main__":
    test_markdown_subset()
    test_site_builds_with_every_page()
    print("ok")
