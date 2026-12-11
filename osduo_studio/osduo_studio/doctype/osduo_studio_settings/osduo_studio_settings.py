# SPDX-License-Identifier: MIT

import frappe
from frappe import _
from frappe.model.document import Document

from osduo_studio import branding
from osduo_studio.render import MAX_CSS_SIZE, check_css


class OSDuoStudioSettings(Document):
	def validate(self):
		for fieldname in ("primary_color", "secondary_color", "accent_color"):
			value = self.get(fieldname)
			if value and not branding.is_hex_color(value):
				frappe.throw(
					_("{0} must be a hex color like #4338CA.").format(_(self.meta.get_label(fieldname)))
				)

		if self.powered_by_url and not branding.is_http_url(self.powered_by_url):
			frappe.throw(_("Powered By URL must start with https:// or http://"))

		if self.logo_position and self.logo_position not in branding.LOGO_POSITIONS:
			frappe.throw(_("Choose a supported Logo Position."))
		if self.image_fit and self.image_fit not in branding.IMAGE_FITS:
			frappe.throw(_("Choose a supported Image Fit."))
		if self.focal_point and self.focal_point not in branding.FOCAL_POINTS:
			frappe.throw(_("Choose a supported Focal Point."))

		check_css(self.custom_css, _("Custom CSS"))
		if len(self.custom_css or "") > MAX_CSS_SIZE:
			frappe.throw(_("Custom CSS is larger than {0} KB.").format(MAX_CSS_SIZE // 1000))

		if self.enabled and self.active_layout:
			if not frappe.db.get_value("Login Layout", self.active_layout, "enabled"):
				frappe.throw(_("Layout {0} is disabled.").format(frappe.bold(self.active_layout)))
