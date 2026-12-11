<div align="center">

# OSDuo Studio

**Professional, configurable and pluggable login pages for Frappe & ERPNext.**

Pick a layout, apply your brand, edit HTML/CSS live — no `bench build`, no forks of core.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Frappe](https://img.shields.io/badge/Frappe-v15%20%7C%20v16-0089FF)
![ERPNext](https://img.shields.io/badge/ERPNext-v15%20%7C%20v16-0089FF)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)

<img src="docs/images/layout-split_hero.webp" alt="OSDuo Studio, Split Hero layout" width="860">

</div>

---

## Why OSDuo Studio?

Frappe's default `/login` page is a plain card with a small logo. Changing it today usually means editing core files (lost on every update), copying the whole login template into a custom app (breaks when upstream changes OTP, LDAP or social login), or fragile CSS hacks.

OSDuo Studio replaces all of that with one installable app:

- **Wraps, never copies, the stock login form.** Password, OTP / 2FA, LDAP, social login, login-with-email-link, forgot password and signup keep working — and keep receiving upstream fixes.
- **Never locks you out.** Any layout or plugin error falls back to the stock Frappe login automatically, and a site-config kill switch is always available.

## Features

| | |
|---|---|
| **Predefined layouts** | Split Hero, Centered Card, Glass, Minimal, Corporate Sidebar, Service Portal, Editorial, High Contrast — mobile-first and responsive from 320 px up |
| **Branding** | Logo, brand name, tagline, background image, primary / secondary / accent colors, fonts, corner radius |
| **Artwork controls** | Corporate Sidebar and Glass support centered or focal-point cropping and a full-image mode over the brand gradient |
| **Powered by** | Configurable text and URL, show or hide |
| **App versions** | Optionally show Frappe / ERPNext / HRMS (or any installed app) versions — off by default |
| **Editable layouts** | Customize a built-in layout in place with draft preview, publishing and rollback, or create an independent Custom layout |
| **Layout contract** | Documented variables, partials and CSS custom properties; templates run in Frappe's Jinja sandbox and are checked on save |
| **Languages** | Follows the visitor's browser language, with an optional on-page language switcher that remembers the choice; right-to-left languages mirror the layout. Indonesian translation included |
| **Plugin API** | Other apps can add layouts, context data, page slots and assets through `hooks.py` — no changes to OSDuo Studio needed |
| **On / off** | One checkbox restores the exact stock Frappe login |
| **Privacy** | Fonts bundled locally; no third-party CDN calls from the login page by default |

## Layouts

| Split Hero | Centered Card | Glass |
|---|---|---|
| <img src="docs/images/layout-split_hero.webp" alt="Split Hero" width="280"> | <img src="docs/images/layout-centered_card.webp" alt="Centered Card" width="280"> | <img src="docs/images/layout-glass.webp" alt="Glass" width="280"> |

| Minimal | Corporate Sidebar | Split Hero on a phone |
|---|---|---|
| <img src="docs/images/layout-minimal.webp" alt="Minimal" width="280"> | <img src="docs/images/layout-corporate_sidebar.webp" alt="Corporate Sidebar" width="280"> | <img src="docs/images/layout-split_hero-mobile.webp" alt="Split Hero at 375 px" width="140"> |

## Compatibility

| Frappe / ERPNext | Branch | Python |
|---|---|---|
| v16 | `version-16` | 3.14 |
| v15 | `version-15` | 3.11+ for current Frappe v15 releases |

ERPNext and HRMS are optional — OSDuo Studio only requires Frappe.

## Installation

### With bench

```bash
# Use version-15 instead for a Frappe v15 bench.
bench get-app https://github.com/devosduotech/osduo_studio --branch version-16
bench --site your-site.com install-app osduo_studio
```

### With Frappe Pilot

Install directly from GitHub. Pilot benches run Frappe v16 or later.

```bash
pilot -b your-bench get-app https://github.com/devosduotech/osduo_studio --branch version-16
pilot -b your-bench install-app your-site.com osduo_studio
```

Then open **OSDuo Studio** from the apps screen (or **OSDuo Studio Settings** in Desk), choose a layout and set your branding.

Native Bench deployments using Nginx can run the [Ace asset check](docs/bench-ace.md) after installing/building dependencies. It addresses deployments where the Desk code editor is blank because Frappe's `ace.js` returns `404`.

### Updating

```bash
# bench
bench update --apps osduo_studio

# Pilot: update from the Admin UI, then migrate the site
pilot -b your-bench frappe --site your-site.com migrate
```

### Uninstalling

Uninstalling restores the stock Frappe login page and drops OSDuo Studio's settings and layouts, including custom layouts. Export any custom layout you want to keep first.

```bash
# bench: remove from the site, then from the bench
bench --site your-site.com uninstall-app osduo_studio
bench remove-app osduo_studio

# Pilot: removes the app from the bench too once no site uses it
# (add --keep-on-bench to keep it)
pilot -b your-bench uninstall-app your-site.com osduo_studio
```

### Emergency switch

If a custom layout ever misbehaves, disable OSDuo Studio without touching the database:

```bash
bench --site your-site.com set-config osduo_studio_disabled 1
```

On Frappe v16 this takes effect within a minute, because web workers cache the site config for 60 seconds; run `bench restart` to apply it immediately. On v15 it applies on the next request.

## Custom layouts at a glance

A **Standard** layout can be edited in place: click **Customize Layout**, save a draft, preview it, then choose **Layout Actions → Publish Draft**. The shipped version remains available for reset and upgrades do not overwrite your published changes. Use **Duplicate as Custom Layout** for an independent copy or to customize a plugin layout.

For **Corporate Sidebar** or **Glass**, upload a **Background Image** under **OSDuo Studio Settings → Branding**. Use **Fill** with a focal point to crop the image, or **Show Full Image** to fit it without cropping. No upload is required. See [Configuring login artwork](docs/layout-contract.md#configuring-login-artwork) for layout breakpoints and custom template opt-in.

A layout is a Jinja template plus CSS. The only required piece is the stock login form:

```jinja
<div class="ls-root my-login">
  <aside class="my-login__brand">
    {{ ls_logo() }}
    <h1>{{ ls.brand.name }}</h1>
    <p>{{ ls.brand.tagline }}</p>
  </aside>
  <section class="my-login__form">
    {{ login_form }}
    {{ ls_powered_by() }}
  </section>
</div>
```

```css
.my-login { display: grid; min-height: 100vh; grid-template-columns: 1fr; }
.my-login__brand { background: linear-gradient(135deg, var(--ls-primary), var(--ls-secondary)); color: var(--ls-on-primary); }
@media (min-width: 992px) { .my-login { grid-template-columns: 1fr 1fr; } }
```

The full layout contract (variables, partials, CSS custom properties, rules) is in [docs/layout-contract.md](docs/layout-contract.md).

## Plugin API at a glance

Extend OSDuo Studio from your own app's `hooks.py`:

```python
osduo_studio_layouts = ["login_layouts"]                 # ship extra layouts
osduo_studio_context = ["my_app.login.add_context"]       # add data to the template
osduo_studio_slots = {"below_form": "my_app.login.notice"}  # inject HTML into named slots
osduo_studio_assets = {"css": ["/assets/my_app/css/login.css"]}
```

The plugin guide is in [docs/plugins.md](docs/plugins.md), with a working example app in [examples/osduo_studio_plugin_example](examples/osduo_studio_plugin_example).

## Roadmap

- [x] Five predefined layouts, branding, typography, Powered by, app versions
- [x] Custom layouts with save-time checks and live preview
- [x] Plugin API and example plugin
- [x] Language switcher, Indonesian translation, right-to-left support
- [ ] Frappe Marketplace listing
- [ ] More layouts and translations (contributions welcome)

See [CHANGELOG.md](CHANGELOG.md) for what each release contains.

## Development

```bash
cd frappe-bench
bench get-app https://github.com/devosduotech/osduo_studio --branch develop
bench --site dev.localhost install-app osduo_studio

cd apps/osduo_studio
pre-commit install          # ruff, prettier, eslint on every commit

bench --site dev.localhost set-config allow_tests true
bench --site dev.localhost run-tests --app osduo_studio
```

Code must stay **Python 3.10 compatible** (Frappe v15). Anything that differs between Frappe v15 and v16 belongs in `osduo_studio/compat.py`. CI runs every test on both versions.

## Contributing

Issues and pull requests are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md). Please open an issue to discuss larger changes first. New layouts, translations and plugins are especially appreciated. This project follows a [Code of Conduct](CODE_OF_CONDUCT.md).

Translations live in `osduo_studio/translations/<language>.csv` (`source,translation,context`). Strings Frappe already translates are left to Frappe, so terms stay the same as in Desk.

## Security

Please do not report security issues in public issues. See [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE). OSDuo Studio is maintained by [OSDuo Tech](https://www.osduotech.com).

### Third-party fonts

Bundled unmodified under the SIL Open Font License 1.1, license files next to each font:

- [Inter](https://github.com/rsms/inter) v4.1, © The Inter Project Authors — `osduo_studio/public/fonts/inter/`
- [Source Serif 4](https://github.com/adobe-fonts/source-serif) 4.005, © Adobe — `osduo_studio/public/fonts/source-serif-4/`
