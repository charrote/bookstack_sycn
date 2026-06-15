import pytest
from bookstack_sync.parser import ContentParser


def test_html_to_markdown_headings():
    parser = ContentParser()
    html = "<h1>Title</h1><p>Paragraph</p><h2>Subtitle</h2><p>Content</p>"
    result = parser.html_to_markdown(html)
    assert "# Title" in result
    assert "## Subtitle" in result
    assert "Paragraph" in result
    assert "Content" in result


def test_html_to_markdown_lists():
    parser = ContentParser()
    html = "<ul><li>Item 1</li><li>Item 2</li></ul>"
    result = parser.html_to_markdown(html)
    assert "- Item 1" in result
    assert "- Item 2" in result


def test_html_to_markdown_links():
    parser = ContentParser()
    html = '<a href="https://example.com">Example</a>'
    result = parser.html_to_markdown(html)
    assert "[Example](https://example.com)" in result


def test_html_to_markdown_code():
    parser = ContentParser()
    html = "<pre><code>print('hello')</code></pre>"
    result = parser.html_to_markdown(html)
    assert "```" in result
    assert "print('hello')" in result


def test_extract_title():
    parser = ContentParser()
    html = "<h1>My Title</h1><p>Content</p>"
    assert parser.extract_title(html) == "My Title"


def test_extract_plain_text():
    parser = ContentParser()
    html = "<p>Hello <b>world</b></p>"
    result = parser.extract_plain_text(html)
    assert "Hello world" in result
