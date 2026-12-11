import frappe

from osduo_studio.compat import DESK_PATH, FRAPPE_MAJOR, SUPPORTED_MAJORS, is_supported
from osduo_studio.install import DEFAULT_LAYOUT, SETTINGS, retire_standard_layouts
from osduo_studio.tests.utils import IntegrationTestCase


class TestInstall(IntegrationTestCase):
	def test_app_is_installed(self):
		self.assertIn("osduo_studio", frappe.get_installed_apps())

	def test_app_metadata(self):
		hooks = frappe.get_hooks(app_name="osduo_studio")
		self.assertIn("OSDuo Studio", hooks["app_title"])
		self.assertIn("OSDuo Tech", hooks["app_publisher"])

	def test_running_on_supported_frappe_version(self):
		self.assertTrue(is_supported(), f"Frappe v{FRAPPE_MAJOR} is not in {SUPPORTED_MAJORS}")


class TestLayoutRetirement(IntegrationTestCase):
	def setUp(self):
		frappe.db.savepoint("layout_retirement")

	def tearDown(self):
		frappe.db.rollback(save_point="layout_retirement")
		frappe.clear_document_cache(SETTINGS, SETTINGS)
		frappe.db.value_cache.pop(SETTINGS, None)

	def make_layout(self, name, **fields):
		layout = frappe.get_doc(
			{
				"doctype": "Login Layout",
				"layout_name": name,
				"title": name,
				"source": "Standard",
				"source_app": "osduo_studio",
				"template": "{{ login_form }}",
				**fields,
			}
		)
		layout.flags.from_file_sync = True
		return layout.insert(ignore_permissions=True)

	def test_retired_active_layout_falls_back_and_custom_copies_survive(self):
		self.make_layout("split_hero", draft_template="<div>{{ login_form }}</div>")
		self.make_layout("split_hero_custom", source="Custom", source_app=None, based_on="split_hero")
		self.make_layout("minimal", source="Plugin", source_app="example")
		frappe.db.set_single_value(SETTINGS, "active_layout", "split_hero")

		retire_standard_layouts()
		retire_standard_layouts()

		self.assertEqual(frappe.db.get_single_value(SETTINGS, "active_layout"), DEFAULT_LAYOUT)
		self.assertFalse(frappe.db.exists("Login Layout", "split_hero"))
		copy = frappe.get_doc("Login Layout", "split_hero_custom")
		self.assertEqual(copy.source, "Custom")
		self.assertFalse(copy.based_on)
		draft = frappe.get_doc("Login Layout", "split_hero_draft")
		self.assertEqual(draft.template, "<div>{{ login_form }}</div>")
		self.assertFalse(draft.enabled)
		self.assertEqual(frappe.db.get_value("Login Layout", "minimal", "source"), "Plugin")

	def test_published_override_stays_active_and_other_revisions_are_archived(self):
		self.make_layout(
			"centered_card",
			published_template="<div>Live {{ login_form }}</div>",
			published_css=".live { color: navy; }",
			draft_template="<div>Draft {{ login_form }}</div>",
			previous_template="<div>Previous {{ login_form }}</div>",
			can_rollback=1,
		)
		self.make_layout("centered_card_draft", source="Custom", source_app=None)
		frappe.db.set_single_value(SETTINGS, "active_layout", "centered_card")

		retire_standard_layouts()
		retire_standard_layouts()

		self.assertEqual(frappe.db.get_single_value(SETTINGS, "active_layout"), "centered_card")
		live = frappe.get_doc("Login Layout", "centered_card")
		self.assertEqual(live.source, "Custom")
		self.assertIn("Live", live.template)
		self.assertEqual(live.css, ".live { color: navy; }")
		self.assertFalse(live.published_template)
		self.assertFalse(live.can_rollback)
		self.assertIn("Draft", frappe.db.get_value("Login Layout", "centered_card_draft_2", "template"))
		self.assertIn("Previous", frappe.db.get_value("Login Layout", "centered_card_previous", "template"))

	def test_fallback_to_glass_and_then_stock_if_corporate_is_disabled(self):
		self.make_layout("editorial")
		frappe.db.set_value("Login Layout", DEFAULT_LAYOUT, "enabled", 0)
		frappe.db.set_single_value(SETTINGS, "active_layout", "editorial")
		retire_standard_layouts()
		self.assertEqual(frappe.db.get_single_value(SETTINGS, "active_layout"), "glass")

		self.make_layout("high_contrast")
		frappe.db.set_value("Login Layout", "glass", "enabled", 0)
		frappe.db.set_single_value(SETTINGS, "active_layout", "high_contrast")
		retire_standard_layouts()
		self.assertFalse(frappe.db.get_single_value(SETTINGS, "active_layout"))
		self.assertFalse(frappe.db.get_single_value(SETTINGS, "enabled"))


class TestAppsScreen(IntegrationTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def osduo_studio_tile(self):
		from frappe.apps import get_apps

		# v16 caches get_apps per request, which would outlive frappe.set_user here
		getattr(frappe.local, "request_cache", {}).clear()
		return next((app for app in get_apps() if app["name"] == "osduo_studio"), None)

	def test_tile_opens_the_osduo_studio_workspace(self):
		tile = self.osduo_studio_tile()
		self.assertIsNotNone(tile)
		self.assertEqual(tile["route"], f"{DESK_PATH}/osduo-studio")
		self.assertEqual(tile["logo"], "/assets/osduo_studio/images/osduo-studio-logo.svg")

	def test_tile_hidden_from_users_without_system_manager(self):
		frappe.set_user("Guest")
		self.assertIsNone(self.osduo_studio_tile())
