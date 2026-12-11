"""HTML policy for Desk-authored layouts (installed app code is a separate trust boundary)."""

from html import unescape
from urllib.parse import urlsplit
from xml.etree.ElementTree import Comment

import html5lib

FORM_TOKEN = "<!--osduo-studio:login-form-->"
FORM_CONTAINERS = {"article", "aside", "div", "footer", "header", "main", "section"}
HIDDEN_CLASSES = {"d-none", "hide", "hidden", "sr-only", "visually-hidden"}
HTML_TAGS = FORM_CONTAINERS | set(
	"a b blockquote br code dd details dl dt em figure figcaption h1 h2 h3 h4 h5 h6 hr i img li "
	"nav ol p picture pre small source span strong summary time ul".split()
)
SVG_NS = "{http://www.w3.org/2000/svg}"
SVG_TAGS = set(
	"svg defs pattern circle radialGradient stop rect g path ellipse line polygon polyline".split()
)
SVG_ATTRIBUTES = set(
	"viewBox preserveAspectRatio focusable width height x y cx cy r rx ry x1 y1 x2 y2 points d "
	"fill opacity stroke stroke-width transform patternUnits offset stop-color stop-opacity".split()
) | {"{http://www.w3.org/2000/xmlns/}xmlns"}
HTML_ATTRIBUTES = {"class", "id", "title", "dir", "lang", "role", "hidden"}
TAG_ATTRIBUTES = {
	"a": {"href", "target", "rel", "hreflang"},
	"img": {"src", "alt", "width", "height", "loading", "decoding"},
	"source": {"media", "type"},
	"time": {"datetime"},
	"details": {"open"},
}


def is_layout_url(value: str) -> bool:
	# HTML5 parsing has already decoded references; don't allow ambiguous separators or control bytes.
	if "\\" in value or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
		return False
	value = value.strip()
	try:
		url = urlsplit(value)
	except ValueError:
		return False
	return (url.scheme in {"http", "https"} and bool(url.hostname)) or (
		not url.scheme and not value.startswith("//")
	)


def check_layout_html(html: str, trusted_slots: dict[str, str]) -> str:
	"""Validate the HTML5 fragment, then serialize it so the browser gets the tree we checked."""
	parser = html5lib.HTMLParser(namespaceHTMLElements=False)
	tree = parser.parseFragment(html)
	if parser.errors:
		raise ValueError("Layout HTML is malformed.")

	form_count = 0
	slot_counts = dict.fromkeys(trusted_slots, 0)

	def visit(element, form_container=True):
		nonlocal form_count
		for child in element:
			if child.tag is Comment:
				token = f"<!--{child.text}-->"
				if token == FORM_TOKEN:
					if not form_container:
						raise ValueError(
							"Put the login form in visible page content, outside links and hidden elements."
						)
					form_count += 1
				if token in slot_counts:
					slot_counts[token] += 1
				continue

			tag = child.tag
			is_svg = tag.startswith(SVG_NS)
			name = tag.removeprefix(SVG_NS)
			if name not in (SVG_TAGS if is_svg else HTML_TAGS):
				raise ValueError(f"Layout HTML does not allow the <{name}> element.")
			allowed = SVG_ATTRIBUTES if is_svg else TAG_ATTRIBUTES.get(name, set())
			for attr, value in child.attrib.items():
				if (
					attr not in HTML_ATTRIBUTES
					and attr not in allowed
					and not attr.startswith(("aria-", "data-"))
				):
					raise ValueError(f"Layout HTML does not allow the {attr} attribute.")
				if attr in {"href", "src"} and not is_layout_url(value):
					raise ValueError("Layout links and images must use HTTP(S) or a same-site URL.")
			visit(
				child,
				form_container
				and not is_svg
				and name in FORM_CONTAINERS
				and "hidden" not in child.attrib
				and child.get("aria-hidden", "").strip().lower() != "true"
				and HIDDEN_CLASSES.isdisjoint(child.get("class", "").split()),
			)

	visit(tree)
	if form_count != 1:
		raise ValueError("The layout must output {{ login_form }} exactly once in visible page content.")

	result = html5lib.serialize(tree, quote_attr_values="always", omit_optional_tags=False)
	# Trusted plugin HTML is inserted only at validated comment nodes, never inside attributes or text.
	for token, markup in trusted_slots.items():
		if token in unescape(result) and result.count(token) != slot_counts[token]:
			raise ValueError("Plugin slots must be placed in page content.")
		if slot_counts[token]:
			result = result.replace(token, markup)
	return result
