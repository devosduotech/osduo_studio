"""Builds the OSDuo Studio part of the /login page.

The layout is rendered here, in Python, with a placeholder where the stock
Frappe login form goes. The HTML is split at the placeholder and
``www/login.html`` outputs ``before``, the upstream form (``super()``) and
``after``, so the form itself is never copied.

Any failure returns ``None`` and the page falls back to the stock login.
"""

import os
from urllib.parse import urlencode
from uuid import uuid4

import frappe
from frappe import _
from frappe.utils.jinja import get_jenv, safe_render_flags
from jinja2 import TemplateSyntaxError
from markupsafe import Markup, escape

from osduo_studio import branding
from osduo_studio.layouts import STANDARD_LAYOUTS_PATH
from osduo_studio.layouts.html_policy import FORM_TOKEN, check_layout_html

MAX_TEMPLATE_SIZE = 100_000
MAX_CSS_SIZE = 200_000

# Places a layout offers to plugins (osduo_studio_slots hook), rendered with {{ ls_slot("name") }}
SLOT_NAMES = ("hero", "above_form", "below_form", "footer")

ERROR_LOG_CACHE_KEY = "osduo_studio:last_render_error"
ERROR_LOG_INTERVAL = 300  # seconds; a broken layout must not flood Error Log on every visit


def get_page_context(context) -> dict | None:
	"""OSDuo Studio context for the page, or None to render the stock login."""
	if frappe.conf.get("osduo_studio_disabled"):
		return None

	try:
		settings = frappe.get_cached_doc("OSDuo Studio Settings")
		if not settings.enabled or not settings.active_layout:
			return None

		layout = frappe.get_cached_doc("Login Layout", settings.active_layout)
		if not layout.enabled:
			return None

		return build_page(settings, layout, stock_logo=context.get("logo"))
	except Exception:
		log_render_error()
		return None


def get_layout_content(layout, *, draft=False) -> tuple[str, str | None]:
	if layout.source == "Standard":
		if draft and layout.draft_template:
			return layout.draft_template, layout.draft_css
		if layout.published_template:
			return layout.published_template, layout.published_css
	return layout.template, layout.css


def build_page(settings, layout, stock_logo: str | None = None, *, draft=False) -> dict:
	"""Render ``layout`` with ``settings``. Raises on any error; callers decide how to fail."""
	template, css = get_layout_content(layout, draft=draft)
	editor_authored = layout.source == "Custom" or (
		layout.source == "Standard" and (layout.published_template or (draft and layout.draft_template))
	)
	ls = build_layout_context(settings, stock_logo=stock_logo)
	html = render_layout(template, ls, enforce_html=bool(editor_authored))
	if html.count(FORM_TOKEN) != 1:
		raise ValueError(_("The template must output {0} exactly once.").format("{{ login_form }}"))
	before, after = html.split(FORM_TOKEN)

	return {
		"before": Markup(before),
		"after": Markup(after),
		"css": Markup(build_css(settings, layout, layout_css=css or "")),
		"logo": ls["brand"]["logo"],
		"assets": get_plugin_assets(),
	}


def check_css(css: str | None, label: str) -> None:
	"""CSS is placed inside a <style> element, so it must not be able to close it."""
	if css and "</" in css:
		frappe.throw(_("{0} cannot contain {1}.").format(label, "<code>&lt;/</code>"))


def validate_layout(template: str, css: str | None) -> None:
	"""Save-time checks for a custom layout: size, CSS, and a real render with the current settings."""
	if len(template or "") > MAX_TEMPLATE_SIZE:
		frappe.throw(_("The template is larger than {0} KB.").format(MAX_TEMPLATE_SIZE // 1000))
	if len(css or "") > MAX_CSS_SIZE:
		frappe.throw(_("The CSS is larger than {0} KB.").format(MAX_CSS_SIZE // 1000))
	check_css(css, _("CSS"))

	settings = frappe.get_single("OSDuo Studio Settings")
	# Exercise the optional branches too, so a typo inside {% if ls.versions %} is caught now
	settings.tagline = settings.tagline or "Tagline"
	settings.show_versions = 1
	try:
		html = render_layout(template, build_layout_context(settings), enforce_html=True)
	except TemplateSyntaxError as e:
		frappe.throw(_("Template syntax error on line {0}: {1}").format(e.lineno, escape(e.message)))
	except Exception as e:
		frappe.throw(_("The template failed to render: {0}").format(escape(str(e))))

	if html.count(FORM_TOKEN) != 1:
		frappe.throw(_("The template must output {0} exactly once.").format("<code>{{ login_form }}</code>"))


def build_layout_context(settings, stock_logo: str | None = None) -> dict:
	"""The ``ls`` object available to layout templates. String values are HTML-escaped.

	Plugin ``osduo_studio_context`` hooks may then change it in place (``ls["extra"]`` is
	theirs), and ``osduo_studio_slots`` hooks fill ``ls["slots"]``.
	"""
	lang = frappe.local.lang or "en"
	logo = settings.logo or stock_logo
	show_powered_by = bool(settings.show_powered_by and settings.powered_by_text)
	powered_by_url = settings.powered_by_url if branding.is_http_url(settings.powered_by_url) else None

	ls = {
		"brand": {
			"name": escape(branding.get_brand_name(settings)),
			"tagline": escape(settings.tagline or ""),
			"logo": escape(logo) if logo else "",
			"background": escape(settings.background_image or ""),
		},
		"powered_by": {
			"show": show_powered_by,
			"text": escape(settings.powered_by_text or ""),
			"url": escape(powered_by_url) if powered_by_url else "",
		},
		"versions": [
			{key: escape(value) for key, value in row.items()}
			for row in (branding.get_app_versions(settings.version_apps) if settings.show_versions else [])
		],
		"lang": escape(lang),
		"dir": branding.text_direction(lang),
		"languages": get_switcher_languages(settings, lang),
		"extra": {},
		"slots": {},
	}

	for path in frappe.get_hooks("osduo_studio_context") or []:
		call_plugin_hook(path, ls)
	ls["slots"] = build_slots(ls)
	return ls


def get_switcher_languages(settings, current: str) -> list[dict]:
	"""Languages for the switcher: [{code, name, url, current}], empty when the switcher is off."""
	if not settings.show_language_switcher:
		return []
	codes = [row.language for row in settings.languages if row.language]
	if not codes:
		return []
	names = dict(
		frappe.get_all(
			"Language",
			filters={"name": ("in", codes), "enabled": 1},
			fields=["name", "language_name"],
			as_list=True,
		)
	)
	query = {}
	if getattr(frappe.local, "request", None):
		redirect_to = frappe.local.request.args.get("redirect-to")
		if redirect_to:
			query["redirect-to"] = redirect_to
	return [
		{
			"code": escape(code),
			"name": escape(names[code] or code),
			"url": escape("?" + urlencode({**query, "_lang": code})),
			"current": code == current,
		}
		for code in codes
		if code in names
	]


def remember_language() -> None:
	"""Keep a language picked in the switcher (?_lang=xx) for later visits, as Frappe's own picker does."""
	lang = frappe.form_dict.get("_lang")
	if not lang or not getattr(frappe.local, "cookie_manager", None):
		return
	try:
		settings = frappe.get_cached_doc("OSDuo Studio Settings")
		if settings.show_language_switcher and lang in [row.language for row in settings.languages]:
			frappe.local.cookie_manager.set_cookie("preferred_language", lang)
	except Exception:
		# Not worth failing the login page over
		log_render_error()


def build_slots(ls: dict) -> dict:
	"""HTML from ``osduo_studio_slots`` hooks, by slot name. Plugin HTML is trusted: it is app code."""
	slots = {}
	for name, paths in (frappe.get_hooks("osduo_studio_slots") or {}).items():
		if name not in SLOT_NAMES:
			continue
		parts = [call_plugin_hook(path, ls) for path in (paths if isinstance(paths, list) else [paths])]
		html = Markup("").join(Markup(str(part)) for part in parts if part)
		if html:
			slots[name] = html
	return slots


def get_plugin_assets() -> dict:
	"""CSS / JS URLs from ``osduo_studio_assets`` hooks. Only same-site paths and https URLs."""
	hooks = frappe.get_hooks("osduo_studio_assets") or {}
	return {kind: [escape(url) for url in hooks.get(kind, []) if is_asset_url(url)] for kind in ("css", "js")}


def is_asset_url(url) -> bool:
	if not isinstance(url, str):
		return False
	return (url.startswith("/") and not url.startswith("//")) or url.startswith("https://")


def call_plugin_hook(path: str, *args):
	"""Run one plugin hook; a failing plugin is logged and skipped so the page still renders."""
	try:
		return frappe.get_attr(path)(*args)
	except Exception:
		cache_key = f"osduo_studio:hook_error:{path}"
		if not frappe.cache.get_value(cache_key, expires=True):
			frappe.cache.set_value(cache_key, 1, expires_in_sec=ERROR_LOG_INTERVAL)
			frappe.log_error(title=f"OSDuo Studio: plugin hook {path} failed")
		return None


def render_layout(template: str, ls: dict, *, enforce_html=False) -> str:
	"""Render a layout in Frappe's Jinja sandbox.

	Not ``frappe.render_template``: on error it calls ``frappe.throw`` with the
	template source and traceback, which must never reach a guest page.
	"""
	if ".__" in template:
		raise ValueError("Illegal template")

	trusted_slots = {}
	if enforce_html:
		slots = {}
		for name, html in ls["slots"].items():
			token = f"<!--osduo-studio:slot-{uuid4().hex}-->"
			slots[name] = Markup(token)
			trusted_slots[token] = str(html)
		ls = {**ls, "slots": slots}
	partials = Partials(ls)
	template_context = {
		"ls": ls,
		"login_form": Markup(FORM_TOKEN),
		"ls_logo": partials.logo,
		"ls_brand_header": partials.brand_header,
		"ls_powered_by": partials.powered_by,
		"ls_versions": partials.versions,
		"ls_background": partials.background,
		"ls_slot": partials.slot,
		"ls_language_switcher": partials.language_switcher,
	}
	with safe_render_flags():
		html = get_jenv().from_string(template).render(template_context)
	return check_layout_html(html, trusted_slots) if enforce_html else html


class Partials:
	"""Ready-made HTML pieces that layout templates call as ``{{ ls_logo() }}`` etc."""

	def __init__(self, ls: dict):
		self.ls = ls

	def logo(self, css_class: str = "ls-logo") -> Markup:
		brand = self.ls["brand"]
		if not brand["logo"]:
			return Markup("")
		return Markup('<img class="{}" src="{}" alt="{}">').format(css_class, brand["logo"], brand["name"])

	def brand_header(self) -> Markup:
		"""Logo, name and optional tagline immediately before the sign-in form."""
		brand = self.ls["brand"]
		parts = []
		if brand["logo"]:
			# The visible name follows the image, so repeating it as alt text is unnecessary.
			parts.append(
				Markup(
					'<div class="ls-signin-brand__logo"><img class="ls-logo" src="{}" alt=""></div>'
				).format(brand["logo"])
			)
		if brand["name"]:
			parts.append(Markup('<p class="ls-signin-brand__name">{}</p>').format(brand["name"]))
		if brand["tagline"]:
			parts.append(Markup('<p class="ls-signin-brand__tagline">{}</p>').format(brand["tagline"]))
		return (
			Markup('<header class="ls-signin-brand">{}</header>').format(Markup("").join(parts))
			if parts
			else Markup("")
		)

	def powered_by(self) -> Markup:
		powered_by = self.ls["powered_by"]
		if not powered_by["show"]:
			return Markup("")
		text = powered_by["text"]
		if powered_by["url"]:
			text = Markup('<a href="{}" target="_blank" rel="noopener">{}</a>').format(
				powered_by["url"], text
			)
		return Markup('<p class="ls-powered-by">{} {}</p>').format(frappe._("Powered by"), text)

	def versions(self) -> Markup:
		if not self.ls["versions"]:
			return Markup("")
		items = Markup("").join(
			Markup(
				'<li><span class="ls-version__app">{}</span> <span class="ls-version__number">v{}</span></li>'
			).format(row["label"], row["version"])
			for row in self.ls["versions"]
		)
		return Markup('<ul class="ls-versions" aria-label="{}">{}</ul>').format(
			frappe._("App versions"), items
		)

	def language_switcher(self) -> Markup:
		if not self.ls["languages"]:
			return Markup("")
		links = Markup("").join(
			Markup('<li><a href="{}" hreflang="{}" lang="{}"{}>{}</a></li>').format(
				row["url"],
				row["code"],
				row["code"],
				Markup(' aria-current="true"') if row["current"] else "",
				row["name"],
			)
			for row in self.ls["languages"]
		)
		return Markup('<nav class="ls-lang" aria-label="{}"><ul>{}</ul></nav>').format(
			frappe._("Language"), links
		)

	def slot(self, name: str) -> Markup:
		html = self.ls["slots"].get(name)
		if not html:
			return Markup("")
		return Markup('<div class="ls-slot ls-slot--{}">{}</div>').format(name, html)

	def background(self, configurable: bool = False) -> Markup:
		if self.ls["brand"]["background"]:
			modifier = " ls-bg--configurable" if configurable else ""
			return Markup('<img class="ls-bg ls-bg--photo{}" src="{}" alt="" aria-hidden="true">').format(
				modifier, self.ls["brand"]["background"]
			)
		return Markup(read_asset("background.svg"))


def build_css(settings, layout, *, layout_css: str | None = None) -> str:
	primary = branding.normalize_hex(settings.primary_color, branding.DEFAULT_COLORS["primary"])
	secondary = branding.normalize_hex(settings.secondary_color, branding.DEFAULT_COLORS["secondary"])
	accent = branding.normalize_hex(settings.accent_color, branding.DEFAULT_COLORS["accent"])
	image_fit = branding.IMAGE_FITS.get(settings.get("image_fit"), "cover")
	focal_point = branding.FOCAL_POINTS.get(settings.get("focal_point"), "center")
	variables = {
		"--ls-primary": primary,
		"--ls-secondary": secondary,
		"--ls-accent": accent,
		"--ls-on-primary": branding.readable_text_on(primary),
		"--ls-radius": branding.RADIUS.get(settings.corner_radius, branding.RADIUS["Medium"]),
		"--ls-logo-position": branding.LOGO_POSITIONS.get(settings.get("logo_position"), "center"),
		"--ls-image-fit": image_fit,
		"--ls-image-position": focal_point if image_fit == "cover" else "center",
		"--ls-font": branding.FONTS.get(settings.font_family, branding.FONTS["Inter"]),
		"--ls-heading-font": branding.HEADING_FONTS.get(
			settings.heading_font, branding.HEADING_FONTS["Same as Font"]
		),
	}
	root = ":root{" + "".join(f"{name}:{value};" for name, value in variables.items()) + "}"
	# </ is rejected on save; dropping it here too keeps a hand-edited DB value from closing <style>
	if layout_css is None:
		_, layout_css = get_layout_content(layout)
	parts = [root, read_asset("base.css"), layout_css or "", settings.custom_css or ""]
	return "\n".join(part.replace("</", "<\\/") for part in parts)


SHARED_ASSETS = ("base.css", "background.svg")


def read_asset(filename: str) -> str:
	"""Shared files next to the layout folders. Small, read per request."""
	if filename not in SHARED_ASSETS:
		raise ValueError(f"Unknown OSDuo Studio asset: {filename}")
	return frappe.read_file(os.path.join(STANDARD_LAYOUTS_PATH, filename), raise_not_found=True)


def log_render_error() -> None:
	# expires=True: on v15 a plain get_value caches the miss in frappe.local.cache, hiding the setex below
	if frappe.cache.get_value(ERROR_LOG_CACHE_KEY, expires=True):
		return
	frappe.cache.set_value(ERROR_LOG_CACHE_KEY, 1, expires_in_sec=ERROR_LOG_INTERVAL)
	frappe.log_error(title="OSDuo Studio: layout render failed")
