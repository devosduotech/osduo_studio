# Changelog

All notable changes to OSDuo Studio are listed here, followed by the original Login Studio release history.

## Unreleased

- Rebranded the app as OSDuo Studio (`osduo_studio`), maintained by OSDuo Tech.
- Renamed the public plugin module and hooks to `osduo_studio.api` and `osduo_studio_*`. Existing Login Studio sites and plugins need a planned switch; see the [installation notes](README.md#moving-from-login-studio).

## [0.1.2] - 2026-11-20

No change to the app's code: this release carries the install docs and the Marketplace publishing.

### Added

- Docs: install, update and uninstall steps for bench and Frappe Pilot.
- Releases are published to the Frappe Marketplace (the registry Pilot reads for `get-app`), and pull requests run the Marketplace's Semgrep rules.

## [0.1.1] - 2026-11-18

### Added

- Login Studio logo, used for the apps screen tile.

### Fixed

- Login Studio now has a tile on the apps screen (v15 `/apps`, v16 `/desk`) for System Managers, opening a new Login Studio workspace with shortcuts to Login Studio Settings and Login Layout. Sites that already have Login Studio installed get the tile on their next `bench migrate`.
- `pyproject.toml` declares the supported Frappe versions, which Frappe Pilot requires on `get-app`.

## [0.1.0] - 2026-11-01

First release. Supports Frappe / ERPNext v15 and v16.

### Added

- `/login` override that wraps the stock Frappe sign-in form, so password, OTP / 2FA, LDAP, social login, login with email link, forgot password and signup keep working.
- Five predefined, responsive layouts: Split Hero, Centered Card, Glass, Minimal, Corporate Sidebar.
- Login Studio Settings: brand name, tagline, logo, background image, primary / secondary / accent colors, corner radius, font (bundled Inter or system UI) and heading font (bundled Source Serif 4), Powered by text / URL / visibility, app versions (off by default), custom CSS.
- Custom layouts: duplicate any layout and edit its Jinja template and CSS in Desk. Templates are rendered once on save, so syntax and render errors are refused before they reach the login page. Preview at 1440 / 768 / 375 px for System Managers.
- Plugin API: `login_studio_layouts`, `login_studio_context`, `login_studio_slots` and `login_studio_assets` hooks, the `login_studio.api` module, and an example plugin app.
- Optional language switcher that remembers the visitor's choice; Indonesian translation; right-to-left layouts.
- Safety: any layout or plugin error falls back to the stock login and is logged at most once every 5 minutes; `login_studio_disabled` site config kill switch; layout CSS cannot close its `<style>` element; no JavaScript is stored in the database.
- Docs: [layout contract](docs/layout-contract.md) and [plugin guide](docs/plugins.md).

[0.1.2]: https://github.com/thinkspedia/login_studio/releases/tag/v0.1.2
[0.1.1]: https://github.com/thinkspedia/login_studio/releases/tag/v0.1.1
[0.1.0]: https://github.com/thinkspedia/login_studio/releases/tag/v0.1.0
