# SPDX-License-Identifier: MIT

import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint

from osduo_studio.render import get_layout_content, validate_layout

LAYOUT_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_]*$")
DRAFT_FIELDS = ("draft_template", "draft_css")
REVISION_TEXT_FIELDS = ("published_template", "published_css", "previous_template", "previous_css")
REVISION_FIELDS = (*REVISION_TEXT_FIELDS, "can_rollback")


class LoginLayout(Document):
	def before_insert(self):
		# Only the file sync creates Standard / Plugin layouts; anything made in Desk is Custom
		if not self.flags.from_file_sync:
			self.source = "Custom"
			self.source_app = None
			for field in DRAFT_FIELDS + REVISION_FIELDS:
				self.set(field, 0 if field == "can_rollback" else None)

	def validate(self):
		if not LAYOUT_NAME_RE.match(self.layout_name or ""):
			frappe.throw(_("Layout Name may only contain lowercase letters, numbers and underscores."))

		if self.flags.from_file_sync:
			return

		previous = self.get_doc_before_save()

		def changed(fields):
			return previous and any(
				(self.get(field) or "") != (previous.get(field) or "") for field in fields
			)

		if previous:
			if changed(("source", "source_app")):
				frappe.throw(_("Layout source and ownership cannot be changed."))
			if not self.flags.from_revision_action and (
				changed(REVISION_TEXT_FIELDS) or cint(self.can_rollback) != cint(previous.can_rollback)
			):
				frappe.throw(_("Use the layout publishing actions to change revisions."))

		source = previous.source if previous else self.source
		if source in ("Standard", "Plugin"):
			if changed(("template", "css")):
				frappe.throw(_("Shipped Template and CSS cannot be changed directly."))
			if source == "Standard" and changed(DRAFT_FIELDS):
				if self.draft_template or self.draft_css:
					validate_layout(self.draft_template or "", self.draft_css)
			elif source == "Plugin" and changed(DRAFT_FIELDS):
				frappe.throw(_("Duplicate the plugin layout to customize it."))
			return

		if self.draft_template or self.draft_css:
			frappe.throw(_("Draft overrides are only available for Standard layouts."))
		validate_layout(self.template, self.css)

	def on_trash(self):
		if self.source in ("Standard", "Plugin") and not (
			frappe.flags.in_uninstall or self.flags.from_file_sync
		):
			frappe.throw(_("{0} layouts are shipped by an app and cannot be deleted.").format(_(self.source)))
		if frappe.db.get_single_value("OSDuo Studio Settings", "active_layout") == self.name:
			frappe.throw(
				_("Layout {0} is active. Choose another layout first.").format(frappe.bold(self.name))
			)


@frappe.whitelist(methods=["POST"])
def duplicate_layout(source: str, layout_name: str, title: str) -> str:
	"""Copy any layout (Standard, Plugin or Custom) into a new editable Custom layout."""
	original = frappe.get_doc("Login Layout", source)
	original.check_permission("read")
	template, css = get_layout_content(original)
	copy = frappe.get_doc(
		{
			"doctype": "Login Layout",
			"layout_name": layout_name,
			"title": title,
			"based_on": original.name,
			"description": original.description,
			"template": template,
			"css": css,
			"enabled": 1,
		}
	).insert()
	return copy.name


@frappe.whitelist(methods=["POST"])
def change_revision(layout_name: str, action: str, modified: str) -> None:
	"""Promote a saved draft or switch the published override, without changing shipped content."""
	layout = frappe.get_doc("Login Layout", layout_name)
	layout.check_permission("write")
	if "System Manager" not in frappe.get_roles():
		raise frappe.PermissionError
	if layout.source != "Standard":
		frappe.throw(_("Only Standard layouts support published overrides."))
	if str(layout.modified) != modified:
		frappe.throw(
			_("This layout changed. Reload it before publishing or resetting."), frappe.TimestampMismatchError
		)

	if action == "publish":
		if not layout.draft_template:
			frappe.throw(_("Save a draft before publishing."))
		target = (layout.draft_template, layout.draft_css or "")
	elif action == "reset":
		target = (None, "")
	elif action == "rollback":
		if not layout.can_rollback:
			frappe.throw(_("There is no previous revision to restore."))
		target = (layout.previous_template or None, layout.previous_css or "")
	else:
		frappe.throw(_("Unknown layout revision action."))

	current = (layout.published_template or None, layout.published_css or "")
	if target == current:
		return
	if target[0]:
		validate_layout(*target)
	layout.published_template, layout.published_css = target
	layout.previous_template, layout.previous_css = current
	layout.can_rollback = 1
	layout.flags.from_revision_action = True
	layout.save()
