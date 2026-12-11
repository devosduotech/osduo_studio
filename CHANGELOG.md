# Changelog

All notable changes to OSDuo Studio are listed here.

## Unreleased

- Show the logo, Brand Name, and Tagline above the stock sign-in heading in Corporate Sidebar and Glass. Choose Left, Center, or Right for the sign-in logo under Branding.
- Keep Corporate Sidebar's brand text in the sign-in panel only, with a larger Brand Name.
- Match the Brand Name font size in Glass to Corporate Sidebar.
- Keep Corporate Sidebar and Glass as the only Standard presets. Migration preserves existing Custom and Plugin layouts and archives customer-authored revisions of retired presets.

## 1.0.0

- Add site-wide Image Fit and Focal Point settings for Corporate Sidebar and Glass. Existing settings default to centered cover, and other layouts keep their current behavior.
- Keep the Corporate Sidebar form and plugin slots aligned on tablets, and let tall hero content grow with the page instead of clipping.
- Make the Glass card more opaque, keep the gradient and hide the uploaded photo below 992 px, and put desktop keyboard focus through the form before the hero.

## 0.2.0

- Edit Standard layouts in place with saved drafts, draft preview, publishing, a reset to shipped files, and one previous live revision. Migrations preserve site overrides.
- Add Service Portal, Editorial and High Contrast presets.
- Validate Desk-authored HTML and login form placement on save and render. Existing Custom layouts that use unsupported markup fall back to stock login until corrected.
- Add an opt-in Bench helper for Ace editor permissions and HTTP checks on native Nginx deployments.

## [v15.0.1] and [v16.0.1] — 2026-12-07

First OSDuo Tech releases of OSDuo Studio for Frappe v15 and v16, respectively.

- Five responsive login layouts that wrap the stock Frappe sign-in form.
- Branding settings, live preview, and custom Jinja and CSS layouts.
- Footer defaults: **OSDuo Tech LLP** and `https://www.osduotech.com`.
- Plugin API: `osduo_studio.api` and `osduo_studio_*` hooks.
- Optional language switcher with Indonesian translations and right-to-left support.

[v15.0.1]: https://github.com/devosduotech/osduo_studio/releases/tag/v15.0.1
[v16.0.1]: https://github.com/devosduotech/osduo_studio/releases/tag/v16.0.1
