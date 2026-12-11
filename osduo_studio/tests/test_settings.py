import frappe

from osduo_studio import branding
from osduo_studio.tests.utils import IntegrationTestCase


class TestOSDuoStudioSettings(IntegrationTestCase):
	def get_settings(self):
		return frappe.get_single("OSDuo Studio Settings")

	def test_install_defaults(self):
		settings = self.get_settings()
		self.assertEqual(settings.active_layout, "corporate_sidebar")
		self.assertEqual(settings.powered_by_text, "OSDuo Tech LLP")
		self.assertEqual(settings.powered_by_url, "https://www.osduotech.com")
		self.assertEqual(settings.show_versions, 0)

	def test_rejects_invalid_color(self):
		settings = self.get_settings()
		settings.primary_color = "blue"
		self.assertRaises(frappe.ValidationError, settings.save)

	def test_rejects_non_http_powered_by_url(self):
		settings = self.get_settings()
		settings.powered_by_url = "javascript:alert(1)"
		self.assertRaises(frappe.ValidationError, settings.save)

	def test_artwork_selects_match_renderer_choices(self):
		settings = self.get_settings()
		for field, default, choices in (
			("image_fit", "Fill", branding.IMAGE_FITS),
			("focal_point", "Center", branding.FOCAL_POINTS),
		):
			with self.subTest(field=field):
				df = settings.meta.get_field(field)
				self.assertEqual(df.default, default)
				self.assertEqual(set(df.options.splitlines()), set(choices))

	def test_logo_position_choices_and_default(self):
		settings = self.get_settings()
		field = settings.meta.get_field("logo_position")
		self.assertEqual(field.default, "Center")
		self.assertEqual(set(field.options.splitlines()), set(branding.LOGO_POSITIONS))
		for value in (None, "Left", "Center", "Right"):
			with self.subTest(value=value):
				settings.logo_position = value
				settings.validate()
		settings.logo_position = "Start"
		self.assertRaises(frappe.ValidationError, settings.validate)

	def test_artwork_choices_allow_unset_and_supported_values(self):
		settings = self.get_settings()
		settings.image_fit = None
		settings.focal_point = None
		settings.validate()

		settings.image_fit = "Show Full Image"
		settings.focal_point = "Top"
		settings.validate()

	def test_rejects_invalid_artwork_choices(self):
		for field, value in (("image_fit", "stretch"), ("focal_point", "20% 40%")):
			with self.subTest(field=field):
				settings = self.get_settings()
				settings.set(field, value)
				self.assertRaises(frappe.ValidationError, settings.validate)

	def test_rejects_disabled_active_layout(self):
		frappe.db.set_value("Login Layout", "corporate_sidebar", "enabled", 0)
		try:
			settings = self.get_settings()
			settings.enabled = 1
			settings.active_layout = "corporate_sidebar"
			self.assertRaises(frappe.ValidationError, settings.save)
		finally:
			frappe.db.set_value("Login Layout", "corporate_sidebar", "enabled", 1)
