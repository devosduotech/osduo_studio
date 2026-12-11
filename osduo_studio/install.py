import frappe

from osduo_studio.compat import seed_desktop_icons
from osduo_studio.layouts import remove_app_layouts, sync_layouts

DEFAULT_LAYOUT = "corporate_sidebar"
SETTINGS = "OSDuo Studio Settings"
RETIRED_LAYOUTS = ("centered_card", "editorial", "high_contrast", "minimal", "service_portal", "split_hero")


def after_install():
	sync_layouts()
	set_default_layout()


def after_migrate():
	sync_layouts()
	retire_standard_layouts()
	seed_desktop_icons()


def after_app_install(app_name):
	"""Pick up a plugin app's layouts as soon as it is installed, not only on the next migrate."""
	if app_name != "osduo_studio":
		sync_layouts(app_name)


def before_app_uninstall(app_name):
	if app_name != "osduo_studio":
		remove_app_layouts(app_name)


def set_default_layout():
	"""Frappe saves Singles with their field defaults before after_install runs, when no
	Login Layout exists yet, so the Link default is set here, after the layouts are synced."""
	if not frappe.db.get_single_value(SETTINGS, "active_layout"):
		reset_active_layout()


def reset_active_layout():
	"""Select an enabled built-in layout, or restore stock login if neither is enabled."""
	for name in (DEFAULT_LAYOUT, "glass"):
		if frappe.db.get_value("Login Layout", name, "enabled"):
			frappe.db.set_single_value(SETTINGS, "active_layout", name)
			return
	frappe.db.set_single_value(SETTINGS, {"active_layout": None, "enabled": 0})


def retire_standard_layouts():
	"""Remove only old shipped records. Keep any customer-authored revisions as Custom layouts."""
	from osduo_studio.osduo_studio.doctype.login_layout.login_layout import DRAFT_FIELDS, REVISION_FIELDS

	names = frappe.get_all(
		"Login Layout",
		filters={"name": ("in", RETIRED_LAYOUTS), "source": "Standard", "source_app": "osduo_studio"},
		pluck="name",
	)
	for name in names:
		layout = frappe.get_doc("Login Layout", name)
		layout.flags.from_file_sync = True
		shipped = (layout.template, layout.css or "")
		published = (layout.published_template, layout.published_css or "")
		seen = {shipped, published}
		for revision in ("draft", "previous"):
			content = (layout.get(f"{revision}_template"), layout.get(f"{revision}_css") or "")
			if content[0] and content not in seen:
				archive_revision(layout, revision, content)
				seen.add(content)

		if published[0] and published != shipped:
			# Keep both the user's live content and the existing active/layout links.
			layout.update(
				{"template": published[0], "css": published[1], "source": "Custom", "source_app": None}
			)
			for field in DRAFT_FIELDS + REVISION_FIELDS:
				layout.set(field, 0 if field == "can_rollback" else None)
			layout.save(ignore_permissions=True)
		else:
			if frappe.db.get_single_value(SETTINGS, "active_layout") == name:
				reset_active_layout()
			frappe.db.set_value("Login Layout", {"based_on": name}, "based_on", None)
			layout.delete(ignore_permissions=True)


def archive_revision(layout, revision, content):
	base = f"{layout.name}_{revision}"
	name = base
	suffix = 2
	while frappe.db.exists("Login Layout", name):
		name = f"{base}_{suffix}"
		suffix += 1
	title_suffix = f" ({revision.title()})"
	copy = frappe.get_doc(
		{
			"doctype": "Login Layout",
			"layout_name": name,
			"title": layout.title[: 140 - len(title_suffix)] + title_suffix,
			"description": layout.description,
			"source": "Custom",
			"template": content[0],
			"css": content[1],
			"enabled": 0,
		}
	)
	# Preserve work even if a newer template policy wouldn't let the user save it as-is.
	copy.flags.from_file_sync = True
	copy.insert(ignore_permissions=True)
