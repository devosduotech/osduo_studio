// SPDX-License-Identifier: MIT

const revision_method =
	"osduo_studio.osduo_studio.doctype.login_layout.login_layout.change_revision";

frappe.ui.form.on("Login Layout", {
	refresh(frm) {
		const standard = !frm.is_new() && frm.doc.source === "Standard";
		const plugin = !frm.is_new() && frm.doc.source === "Plugin";
		frm.toggle_enable(["template", "css"], !standard && !plugin);
		frm.toggle_display("section_draft", standard && Boolean(frm.doc.draft_template));

		if (frm.is_new()) return;

		if (standard) {
			frm.set_intro(
				frm.doc.published_template
					? __("A site override is live. Draft edits stay private.")
					: __("The shipped version is live. You can customize it here."),
				"blue"
			);
			frm.add_custom_button(__("Customize this layout"), async () => {
				frm.toggle_display("section_draft", true);
				if (!frm.doc.draft_template) {
					await frm.set_value({
						draft_template: frm.doc.published_template || frm.doc.template,
						draft_css:
							(frm.doc.published_template ? frm.doc.published_css : frm.doc.css) ||
							"",
					});
				}
				frm.scroll_to_field("draft_template");
			});
			if (frm.doc.draft_template) {
				frm.add_custom_button(__("Preview Draft"), () => {
					if (require_saved_layout(frm)) osduo_studio_preview(frm.doc.name, true);
				});
				frm.add_custom_button(__("Publish Draft"), () =>
					change_layout_revision(frm, "publish", __("Publish this draft?"))
				);
			}
			if (frm.doc.published_template) {
				frm.add_custom_button(__("Reset to Shipped"), () =>
					change_layout_revision(frm, "reset", __("Make the shipped version live?"))
				);
			}
			if (frm.doc.can_rollback) {
				frm.add_custom_button(__("Restore Previous Revision"), () =>
					change_layout_revision(frm, "rollback", __("Restore the previous revision?"))
				);
			}
		} else if (plugin) {
			frm.set_intro(
				__("This layout is shipped by {0} and is read-only. Duplicate it to customize.", [
					frm.doc.source_app,
				]),
				"blue"
			);
		}

		frm.add_custom_button(__("Preview"), () => osduo_studio_preview(frm.doc.name));
		frm.add_custom_button(__("Duplicate as Custom Layout"), () => duplicate_layout(frm));
	},
});

function require_saved_layout(frm) {
	if (!frm.is_dirty()) return true;
	frappe.msgprint(__("Save your changes first."));
	return false;
}

function change_layout_revision(frm, action, message) {
	if (!require_saved_layout(frm)) return;
	frappe.confirm(message, () => {
		frappe.call({
			method: revision_method,
			args: { layout_name: frm.doc.name, action, modified: frm.doc.modified },
			freeze: true,
			callback: () => frm.reload_doc(),
		});
	});
}

function duplicate_layout(frm) {
	frappe.prompt(
		[
			{
				fieldname: "layout_name",
				label: __("Layout Name"),
				fieldtype: "Data",
				reqd: 1,
				default: `${frm.doc.name}_custom`,
				description: __("Lowercase letters, numbers and underscores."),
			},
			{
				fieldname: "title",
				label: __("Title"),
				fieldtype: "Data",
				reqd: 1,
				default: __("{0} (Custom)", [frm.doc.title]),
			},
		],
		(values) => {
			frappe.call({
				method: "osduo_studio.osduo_studio.doctype.login_layout.login_layout.duplicate_layout",
				args: { source: frm.doc.name, ...values },
				freeze: true,
				callback: (r) => frappe.set_route("Form", "Login Layout", r.message),
			});
		},
		__("Duplicate Layout"),
		__("Duplicate")
	);
}

function osduo_studio_preview(layout, draft = false) {
	const params = new URLSearchParams({ layout });
	if (draft) params.set("draft", "1");
	const url = `/osduo-studio/preview?${params}`;
	const dialog = new frappe.ui.Dialog({
		title: __("Preview: {0}", [layout]),
		size: "extra-large",
		fields: [
			{
				fieldname: "width",
				label: __("Screen Width"),
				fieldtype: "Select",
				options: ["1440", "768", "375", "320"],
				default: "1440",
				change: () => render(),
			},
			{ fieldname: "frame", fieldtype: "HTML" },
		],
		primary_action_label: __("Open in New Tab"),
		primary_action: () => window.open(url, "_blank"),
	});
	// Render at the chosen width, then scale down to fit the dialog so the whole page is visible
	const render = () => {
		const width = parseInt(dialog.get_value("width") || "1440", 10);
		const $wrapper = dialog.fields_dict.frame.$wrapper;
		$wrapper.html(`
			<div class="ls-preview-stage" style="height: 70vh; overflow: hidden; border: 1px solid var(--border-color);
				border-radius: var(--border-radius-md); background: var(--subtle-fg);">
				<iframe src="${url}" title="${__("Login page preview")}" sandbox=""
					style="display: block; border: 0; transform-origin: top left;"></iframe>
			</div>`);
		fit(width);
	};
	const fit = (width) => {
		const $wrapper = dialog.fields_dict.frame.$wrapper;
		const stage = $wrapper.find(".ls-preview-stage")[0];
		// The dialog is still animating in on first render, so wait until the stage has a size
		if (!stage || !stage.clientWidth) {
			if (dialog.display && stage?.isConnected) setTimeout(() => fit(width), 50);
			return;
		}
		const scale = Math.min(1, stage.clientWidth / width);
		$wrapper.find("iframe").css({
			width: `${width}px`,
			height: `${stage.clientHeight / scale}px`,
			transform: `scale(${scale})`,
			marginLeft: `${(stage.clientWidth - width * scale) / 2}px`,
		});
	};
	dialog.show();
	render();
}
