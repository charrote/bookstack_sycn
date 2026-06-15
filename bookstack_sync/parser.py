import re
from bs4 import BeautifulSoup, Tag


class ContentParser:
    def html_to_markdown(self, html: str) -> str:
        soup = BeautifulSoup(html, "html.parser")
        return self._convert_node(soup.body or soup)

    def _convert_node(self, node: Tag) -> str:
        parts = []
        for child in node.children:
            if isinstance(child, Tag):
                parts.append(self._convert_tag(child))
            elif child.string:
                text = child.string.strip()
                if text:
                    parts.append(text)
        return "\n".join(self._clean_lines("\n".join(parts)))

    def _convert_tag(self, tag: Tag) -> str:
        tag_name = tag.name.lower() if tag.name else ""

        if tag_name in ("h1", "h2", "h3", "h4", "h5", "h6"):
            level = int(tag_name[1])
            prefix = "#" * level
            return f"\n\n{prefix} {tag.get_text(strip=True)}\n\n"

        if tag_name == "p":
            return f"\n\n{tag.get_text(strip=True)}\n\n"

        if tag_name in ("ul", "ol"):
            items = []
            for li in tag.find_all("li", recursive=False):
                items.append(f"- {li.get_text(strip=True)}")
            return "\n" + "\n".join(items) + "\n"

        if tag_name == "li":
            return f"- {tag.get_text(strip=True)}"

        if tag_name in ("pre", "code"):
            code = tag.get_text()
            if tag_name == "pre":
                return f"\n\n```\n{code}\n```\n\n"
            return f"`{code.strip()}`"

        if tag_name in ("strong", "b"):
            return f"**{tag.get_text(strip=True)}**"

        if tag_name in ("em", "i"):
            return f"*{tag.get_text(strip=True)}*"

        if tag_name == "a":
            href = tag.get("href", "")
            text = tag.get_text(strip=True)
            if href:
                return f"[{text}]({href})"
            return text

        if tag_name == "br":
            return "\n"

        if tag_name in ("blockquote",):
            text = tag.get_text(strip=True)
            return f"\n\n> {text}\n\n"

        if tag_name in ("hr",):
            return "\n\n---\n\n"

        if tag_name in ("table",):
            return self._convert_table(tag)

        return self._convert_node(tag)

    def _convert_table(self, table: Tag) -> str:
        rows = table.find_all("tr")
        if not rows:
            return ""
        lines = []
        for row in rows:
            cells = [cell.get_text(strip=True) for cell in row.find_all(["td", "th"])]
            lines.append("| " + " | ".join(cells) + " |")
        for i, cell in enumerate(rows[0].find_all(["td", "th"])):
            header_sep = ["---"] * (i + 1)
        if len(lines) > 0:
            header_tag = rows[0].find_all("th")
            if header_tag:
                sep = "| " + " | ".join(["---"] * len(header_tag)) + " |"
                lines.insert(1, sep)
        return "\n" + "\n".join(lines) + "\n"

    def _clean_lines(self, text: str) -> list[str]:
        lines = text.split("\n")
        result = []
        for line in lines:
            cleaned = line.strip()
            if cleaned:
                result.append(cleaned)
            elif result and result[-1] != "":
                result.append("")
        while result and result[-1] == "":
            result.pop()
        return result

    def extract_title(self, html: str) -> str:
        soup = BeautifulSoup(html, "html.parser")
        h1 = soup.find("h1")
        if h1:
            return h1.get_text(strip=True)
        return ""

    def extract_plain_text(self, html: str) -> str:
        soup = BeautifulSoup(html, "html.parser")
        return soup.get_text(separator=" ", strip=True)
