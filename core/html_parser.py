"""Парсинг HTML → DOM-дерево та метадані."""

from bs4 import BeautifulSoup, Tag, NavigableString
from core.models import DOMNode, CSSBlock


def parse_html(html: str):
    """Парсить HTML, повертає (soup, dom_tree, metadata)."""
    soup = BeautifulSoup(html, "html.parser")

    # Метадані
    title_tag = soup.find("title")
    title = title_tag.string.strip() if title_tag and title_tag.string else ""
    meta_desc_tag = soup.find("meta", attrs={"name": "description"})
    meta_desc = meta_desc_tag.get("content", "") if meta_desc_tag else ""
    charset_tag = soup.find("meta", attrs={"charset": True})
    charset = charset_tag.get("charset", "UTF-8") if charset_tag else "UTF-8"

    # Meta-теги
    meta_tags = []
    for m in soup.find_all("meta"):
        attrs = dict(m.attrs)
        if attrs:
            meta_tags.append(attrs)

    # DOM-дерево
    root = soup.find("html")
    dom_tree = _build_tree(root, 0) if root else DOMNode(tag="html")

    # CSS-блоки
    css_blocks = []
    for i, style in enumerate(soup.find_all("style")):
        text = style.get_text().strip()
        if text:
            rule_count = text.count("{")
            css_blocks.append(CSSBlock(source=f"<style> #{i+1}", text=text[:3000], rule_count=rule_count))

    # Підрахунок тегів
    tag_counts = {}
    for tag in soup.find_all(True):
        name = tag.name.lower()
        tag_counts[name] = tag_counts.get(name, 0) + 1

    metadata = {
        "title": title, "meta_desc": meta_desc, "charset": charset,
        "meta_tags": meta_tags, "tag_counts": tag_counts,
    }
    return soup, dom_tree, css_blocks, metadata


def _build_tree(element, depth, max_depth=8, max_children=30):
    """Рекурсивно будує DOMNode дерево з BeautifulSoup тега."""
    if depth > max_depth:
        return None
    if isinstance(element, NavigableString):
        text = str(element).strip()
        if text:
            return DOMNode(tag="#text", text=text[:120], depth=depth)
        return None
    if not isinstance(element, Tag):
        return None

    attrs = {}
    for k, v in element.attrs.items():
        if isinstance(v, list):
            v = " ".join(v)
        attrs[k] = str(v)[:100]

    self_closing = element.name in ("meta", "link", "br", "hr", "img", "input", "source", "area", "base", "col", "embed", "track", "wbr")

    node = DOMNode(
        tag=element.name, attrs=attrs, depth=depth,
        self_closing=self_closing,
    )

    # Skip heavy elements
    if element.name in ("script", "style", "svg", "noscript"):
        text = element.get_text()[:80]
        node.text = f"[{len(text)} chars]" if text else ""
        return node

    child_count = 0
    for child in element.children:
        if child_count >= max_children:
            break
        child_node = _build_tree(child, depth + 1, max_depth, max_children)
        if child_node:
            node.children.append(child_node)
            child_count += 1

    # If only one text child, flatten
    if len(node.children) == 1 and node.children[0].tag == "#text":
        node.text = node.children[0].text
        node.children = []

    return node
