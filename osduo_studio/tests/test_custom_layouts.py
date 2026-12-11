import importlib.util
import os

import frappe

from osduo_studio import render
from osduo_studio.layouts import get_standard_layout_names, sync_standard_layouts
from osduo_studio.osduo_studio.doctype.login_layout.login_layout import (
	DRAFT_FIELDS,
	REVISION_FIELDS,
	change_revision,
	duplicate_layout,
)
from osduo_studio.tests.utils import IntegrationTestCase

COPY = "test_custom_copy"


def load_preview_module():
	# The route folder is "osduo-studio", which is not an importable package name
	# (get_app_path would also scrub the hyphen, so join it by hand)
	path = os.path.join(frappe.get_app_path("osduo_studio", "www"), "osduo-studio", "preview.py")
	spec = importlib.util.spec_from_file_location("osduo_studio_preview_page", path)
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


class TestCustomLayouts(IntegrationTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.form_dict.pop("layout", None)
		settings = frappe.get_single("OSDuo Studio Settings")
		if settings.active_layout == COPY or settings.custom_css:
			settings.active_layout = "corporate_sidebar"
			settings.custom_css = ""
			settings.save()
		if frappe.db.exists("Login Layout", COPY):
			frappe.delete_doc("Login Layout", COPY, force=True)

	def new_layout(self, template="{{ login_form }}", css="", name=COPY):
		return frappe.get_doc(
			{
				"doctype": "Login Layout",
				"layout_name": name,
				"title": "Copy",
				"template": template,
				"css": css,
			}
		)

	def test_duplicate_creates_editable_custom_copy(self):
		name = duplicate_layout("corporate_sidebar", COPY, "My Corporate Sidebar")
		copy = frappe.get_doc("Login Layout", name)
		self.assertEqual(copy.source, "Custom")
		self.assertIsNone(copy.source_app)
		self.assertEqual(copy.based_on, "corporate_sidebar")
		self.assertEqual(copy.template, frappe.db.get_value("Login Layout", "corporate_sidebar", "template"))

		copy.css += "\n.ls-sidebar { outline: 1px solid red; }"
		copy.save()

	def test_layouts_made_in_desk_are_always_custom(self):
		layout = self.new_layout()
		layout.source = "Standard"
		layout.source_app = "osduo_studio"
		layout.insert()
		self.assertEqual(layout.source, "Custom")
		self.assertIsNone(layout.source_app)

	def test_rejects_broken_templates(self):
		cases = {
			"syntax error": "{{ login_form }}{% if %}",
			"render error": "{{ login_form }}{{ 1 / 0 }}",
			"no form": "{# login_form #}<div></div>",
			"form twice": "{{ login_form }}{{ login_form }}",
			"form inside an attribute": '<div title="{{ login_form }}"></div>',
			"form inside hidden content": "<div hidden>{{ login_form }}</div>",
			"form inside a link": '<a href="/">{{ login_form }}</a>',
			"error in optional branch": "{{ login_form }}{% if ls.versions %}{{ 1 / 0 }}{% endif %}",
			"sandbox escape": "{{ login_form }}{{ ls.__class__ }}",
			"script element": "{{ login_form }}<script>/* not allowed */</script>",
			"inline handler": '{{ login_form }}<img src="/logo.png" onload="">',
		}
		for label, template in cases.items():
			with self.subTest(label):
				self.assertRaises(frappe.ValidationError, self.new_layout(template).insert)

	def test_rejects_css_that_closes_the_style_tag(self):
		layout = self.new_layout(css="a{color:red}</style><script>alert(1)</script>")
		self.assertRaises(frappe.ValidationError, layout.insert)

	def test_size_limits(self):
		big_template = "{{ login_form }}" + "<p></p>" * (render.MAX_TEMPLATE_SIZE // 7 + 1)
		self.assertRaises(frappe.ValidationError, self.new_layout(big_template).insert)
		big_css = "a{}" * (render.MAX_CSS_SIZE // 3 + 1)
		self.assertRaises(frappe.ValidationError, self.new_layout(css=big_css).insert)

	def test_layout_name_format(self):
		for bad in ("Has Space", "UPPER", "_underscore_first", "dash-name"):
			with self.subTest(bad):
				self.assertRaises(frappe.ValidationError, self.new_layout(name=bad).insert)

	def test_active_layout_cannot_be_deleted(self):
		self.new_layout().insert()
		settings = frappe.get_single("OSDuo Studio Settings")
		settings.active_layout = COPY
		settings.save()
		self.assertRaises(frappe.ValidationError, frappe.delete_doc, "Login Layout", COPY)

	def test_standard_layout_cannot_be_deleted(self):
		self.assertRaises(frappe.ValidationError, frappe.delete_doc, "Login Layout", "glass")

	def test_custom_css_is_appended_and_checked(self):
		settings = frappe.get_single("OSDuo Studio Settings")
		settings.custom_css = ".ls-root { letter-spacing: 0.01em; }"
		settings.save()
		css = render.build_css(settings, frappe.get_doc("Login Layout", "corporate_sidebar"))
		self.assertTrue(css.rstrip().endswith(".ls-root { letter-spacing: 0.01em; }"))

		settings.custom_css = "</style><script>x()</script>"
		self.assertRaises(frappe.ValidationError, settings.save)

	def test_css_cannot_close_style_tag_even_if_stored(self):
		settings = frappe.get_single("OSDuo Studio Settings")
		settings.custom_css = "a{}</style><script>x()</script>"
		css = render.build_css(settings, frappe.get_doc("Login Layout", "corporate_sidebar"))
		self.assertNotIn("</style", css)


class TestPreviewPage(IntegrationTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.form_dict.pop("layout", None)
		frappe.form_dict.pop("draft", None)

	def test_guest_cannot_preview(self):
		frappe.set_user("Guest")
		frappe.form_dict.layout = "corporate_sidebar"
		self.assertRaises(frappe.PermissionError, load_preview_module().get_context, frappe._dict())

	def test_preview_renders_any_layout_even_when_disabled(self):
		frappe.db.set_value("Login Layout", "glass", "enabled", 0)
		try:
			frappe.form_dict.layout = "glass"
			context = load_preview_module().get_context(frappe._dict())
			self.assertIn("ls-glass", context.ls["before"])
		finally:
			frappe.db.set_value("Login Layout", "glass", "enabled", 1)

	def test_preview_shows_render_errors(self):
		frappe.get_doc(
			{"doctype": "Login Layout", "layout_name": COPY, "title": "Copy", "template": "{{ login_form }}"}
		).insert()
		frappe.db.set_value("Login Layout", COPY, "template", "{{ login_form }}{{ 1 / 0 }}")
		try:
			frappe.form_dict.layout = COPY
			context = load_preview_module().get_context(frappe._dict())
			self.assertIsNone(context.ls)
			self.assertIn("division by zero", context.preview_error)
		finally:
			frappe.delete_doc("Login Layout", COPY, force=True)


class TestStandardLayoutRevisions(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.name = "corporate_sidebar"
		self.layout = frappe.get_doc("Login Layout", self.name)
		self.original = {field: self.layout.get(field) for field in DRAFT_FIELDS + REVISION_FIELDS}
		self.settings = frappe.get_single("OSDuo Studio Settings")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.form_dict.pop("layout", None)
		frappe.form_dict.pop("draft", None)
		frappe.db.set_value("Login Layout", self.name, self.original)
		frappe.clear_document_cache("Login Layout", self.name)

	def draft(self, text="Site override", css=""):
		self.layout.draft_template = f'<div class="ls-root">{text}{{{{ login_form }}}}</div>'
		self.layout.draft_css = css
		self.layout.save()

	def action(self, action):
		change_revision(self.name, action, str(self.layout.modified))
		self.layout.reload()

	def test_draft_preview_and_publish_are_separate_and_sync_preserves_them(self):
		self.draft(css=".probe { color: red; }")
		frappe.form_dict.update(layout=self.name, draft="1")
		preview = load_preview_module().get_context(frappe._dict())
		self.assertIn("Site override", preview.ls["before"])
		self.assertNotIn("Site override", render.build_page(self.settings, self.layout)["before"])
		self.action("publish")
		sync_standard_layouts()
		self.layout.reload()
		page = render.build_page(self.settings, self.layout)
		self.assertIn("Site override", page["before"])
		self.assertIn(".probe { color: red; }", page["css"])
		self.assertIn("ls-sidebar", self.layout.template)
		self.assertEqual(self.layout.draft_template, self.layout.published_template)

	def test_reset_and_rollback_keep_one_previous_revision(self):
		self.draft("First revision")
		self.action("publish")
		self.draft("Second revision")
		self.action("publish")
		self.action("rollback")
		self.assertIn("First revision", self.layout.published_template)
		self.action("reset")
		self.assertFalse(self.layout.published_template)
		self.action("rollback")
		self.assertIn("First revision", self.layout.published_template)

	def test_cannot_change_source_or_publish_with_normal_save(self):
		self.layout.source = "Custom"
		self.assertRaises(frappe.ValidationError, self.layout.save)
		self.layout.reload()
		self.layout.published_template = "{{ login_form }}"
		self.assertRaises(frappe.ValidationError, self.layout.save)

	def test_cannot_publish_stale_draft_or_publish_as_guest(self):
		self.draft()
		self.assertRaises(frappe.TimestampMismatchError, change_revision, self.name, "publish", "stale")
		frappe.set_user("Guest")
		self.assertRaises(
			frappe.PermissionError, change_revision, self.name, "publish", str(self.layout.modified)
		)

	def test_customizing_each_shipped_layout_passes_the_html_policy(self):
		for name in get_standard_layout_names():
			with self.subTest(layout=name):
				template, css = render.get_layout_content(frappe.get_doc("Login Layout", name))
				render.validate_layout(template, css)
