# Layout contract

An OSDuo Studio layout is a Jinja template plus CSS. The built-in layouts in `osduo_studio/layouts/` are good starting points.

## Editing a Standard layout in place

1. Open a **Standard** Login Layout and click **Customize Layout** (or **Edit Draft** if you already started).
2. Edit **Draft Template** and **Draft CSS**, then save the document. This does not affect the live login.
3. Choose **Preview → Saved Draft** to check the saved changes, including at 320 px. The preview uses a sample form. Choose **Preview → Live Layout** to compare against what visitors see.
4. Choose **Layout Actions → Publish Draft**. If this layout is already active, the change goes live without changing the active layout in Settings.

In **Layout Actions**, **Reset to Shipped** switches the live login back to the current shipped files without deleting the draft. **Restore Previous Revision** switches back to the previous live version (one revision). `bench migrate` updates shipped files without overwriting either the draft or the published customization.

After publishing, check `/login` in a signed-out window, including forgot password and any enabled SSO options. The preview cannot prove that custom CSS leaves every real authentication screen usable. Use the previous revision, **Reset to Shipped**, or the site-config kill switch if the live form is unusable.

## Making a custom layout

1. Open **Login Layout** in Desk, pick any layout and click **Duplicate as Custom Layout**.
2. Edit **Template** and **CSS**, then save. Saving renders the template once with your current settings; any error is shown and the layout is not saved.
3. Click **Preview** to see it at 1440, 768, 375 and 320 px. The preview uses a sample form, because the real `/login` page redirects signed-in users away.
4. Select it as **Active Layout** in **OSDuo Studio Settings**. The change is live immediately: no `bench build`, no restart.

Plugin layouts remain read-only; duplicate them to customize. Duplicating a Standard layout copies its live version, not its draft.

## Rules

- The template must output `{{ login_form }}` **exactly once** in visible page content. Keep it inside a block container such as a `div` or `section`, not inside a link, attribute, comment, or hidden container. That is where Frappe adds its own sign-in form unchanged.
- Templates run in Frappe's Jinja sandbox. Attribute names starting with `__` are refused.
- Brand values in `ls` are already HTML-escaped. Print them as they are; do not add `| safe`.
- CSS goes inside a `<style>` element and may not contain `</`.
- Desk-authored templates accept structural HTML, simple SVG shapes, and HTTP(S) or same-site links and image URLs. Executable markup, inline event handlers, embedded frames, and inline styles are rejected. Put styles in the CSS field; installed app hooks remain the trusted extension point for JavaScript.
- The HTML policy also applies to existing Custom layouts when rendered. If one uses unsupported markup, the guest page falls back to stock login. Use Preview to see the validation error, then update the custom template before reactivating it.
- Size limits: template 100 KB, CSS 200 KB.
- If a layout ever fails at runtime, visitors get the stock Frappe login and an Error Log entry is written (at most once every 5 minutes).

## Template variables

| Variable | Content |
|---|---|
| `login_form` | **Required.** The stock Frappe sign-in form |
| `ls.brand.name` | Brand Name, falling back to Website Settings app name, the default company, then the site name |
| `ls.brand.tagline` | Tagline (may be empty) |
| `ls.brand.logo` | Logo URL, falling back to the site's app logo (may be empty) |
| `ls.brand.background` | Background Image URL (empty means the built-in illustration) |
| `ls.powered_by.show` | `true` when Show Powered By is on and the text is not empty |
| `ls.powered_by.text`, `ls.powered_by.url` | Powered By text and URL (URL may be empty) |
| `ls.versions` | List of `{app, label, version}`; empty unless Show App Versions is on |
| `ls.lang` | Current language code, e.g. `en`, `id` |
| `ls.dir` | `ltr` or `rtl` |
| `ls.languages` | Switcher entries `{code, name, url, current}`; empty unless Show Language Switcher is on |
| `ls.extra`, `ls.slots` | Data and HTML added by plugins (see the [plugin guide](plugins.md)) |
| `_()` | Translation function: `{{ _("Welcome") }}` |

## Ready-made partials

Call these instead of rebuilding common pieces; they already handle empty values.

| Call | Output |
|---|---|
| `{{ ls_logo() }}` | `<img class="ls-logo">`, or nothing when there is no logo. Optional argument: a CSS class |
| `{{ ls_brand_header() }}` | The positioned logo, Brand Name, and optional Tagline. Place it directly before `{{ login_form }}` as Corporate Sidebar and Glass do. |
| `{{ ls_background() }}` | The uploaded photo (centered cover), or the built-in SVG illustration tinted with your colors. Pass `configurable=true` to opt in to the site's Image Fit and Focal Point settings. |
| `{{ ls_powered_by() }}` | The Powered by line, or nothing when it is turned off |
| `{{ ls_versions() }}` | Version badges, or nothing when versions are hidden |
| `{{ ls_language_switcher() }}` | Language links, or nothing when the switcher is off |
| `{{ ls_slot("below_form") }}` | Plugin HTML for a slot (`hero`, `above_form`, `below_form`, `footer`), or nothing |

## CSS custom properties

Set on `:root` from OSDuo Studio Settings, before the layout CSS:

| Property | Setting |
|---|---|
| `--ls-primary`, `--ls-secondary`, `--ls-accent` | Brand colors |
| `--ls-on-primary` | White or near-black, whichever reads better on the primary color (WCAG AA) |
| `--ls-radius` | Corner Radius |
| `--ls-font`, `--ls-heading-font` | Font and Heading Font |

Also available inside `.ls-root`: `--ls-text`, `--ls-muted`, `--ls-border`, `--ls-surface`.

CSS order on the page: brand variables → `layouts/base.css` → layout CSS → Settings **Custom CSS**.

## Branding above the sign-in form

In **OSDuo Studio Settings → Branding**, set **Brand Name**, **Tagline**, and **Logo Position**. Corporate Sidebar and Glass show them above the stock sign-in heading. **Left**, **Center** (default) and **Right** align the logo within the form area even on right-to-left pages. This does not align other artwork or brand elements. Custom templates can use `{{ ls_brand_header() }}` without changing the stock form.

On existing sites, run `bench --site <site> migrate` after updating to add **Logo Position** and refresh the shipped templates. Published overrides keep their own templates.

Corporate Sidebar and Glass use the same responsive Brand Name size, larger than the stock sign-in heading. Corporate Sidebar shows Brand Name and Tagline only above sign-in, not over the artwork.

## Retired Standard layouts

Corporate Sidebar and Glass are the only shipped presets. Back up the site before running `bench --site <site> migrate`. Migration removes the six earlier Standard presets but keeps existing Custom and Plugin layouts. A published customization on a retired preset stays available as a Custom layout under the same name, so an active customization stays active. Distinct saved drafts and previous revisions become disabled Custom layouts that can still be edited and previewed.

If an active preset is removed, the site switches to Corporate Sidebar, or Glass if Corporate Sidebar is disabled. If both are disabled, it restores the stock Frappe login.

## Configuring login artwork

In **OSDuo Studio Settings → Branding**, upload a **Background Image**, then choose **Image Fit** for Corporate Sidebar or Glass:

- **Fill** covers the panel. Choose **Center**, **Top**, **Bottom**, **Left**, or **Right** as the focal point. Left and right refer to the image, even on right-to-left pages.
- **Show Full Image** centers the uncropped image with the brand gradient visible around it; the focal point does not apply.

With no image, both layouts keep the built-in illustration. Corporate Sidebar hides the hero below 768 px; Glass hides only the uploaded photo below 992 px and keeps its brand gradient, title, and sign-in form. Existing custom templates remain unchanged unless they opt in via the background helper.

After updating to 1.0.0, run `bench --site <site> migrate` to add the settings and refresh the shipped layouts. A site override or previously duplicated Custom layout retains its own template and styles; use the shipped version or opt in from that template to apply the new controls.

## Minimal example

```jinja
<div class="ls-root my-login" dir="{{ ls.dir }}" lang="{{ ls.lang }}">
  <header class="my-login__brand">
    {{ ls_logo() }}
    <h1>{{ ls.brand.name }}</h1>
  </header>
  <section class="my-login__form">{{ login_form }}</section>
  <footer>{{ ls_versions() }}{{ ls_powered_by() }}</footer>
</div>
```

```css
.my-login {
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 2rem;
	padding: 2rem 1rem;
	background: linear-gradient(135deg, var(--ls-primary), var(--ls-secondary));
}
.my-login__brand { color: var(--ls-on-primary); text-align: center; }
.my-login__form {
	width: 100%;
	max-width: 420px;
	padding: 2rem;
	border-radius: var(--ls-radius);
	background: var(--ls-surface);
}
```

Tips:

- Start the root element with `class="ls-root"`; `base.css` uses it to make the page full screen and to restyle the stock form.
- Wrap `{{ login_form }}` in a block element or a **column** flex container. In a row flex container the form shrinks to its content width.
- Use logical properties (`margin-inline`, `inset-inline-start`) so the layout also works right-to-left.
