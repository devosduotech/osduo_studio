### OSDuo Studio Plugin Example

A minimal Frappe app that extends [OSDuo Studio](../../README.md) without touching its code. It uses every plugin hook:

| Hook | What this example does |
|---|---|
| `osduo_studio_layouts` | Ships the **Aurora** layout (`login_layouts/lspe_aurora/`) |
| `osduo_studio_context` | Adds `ls.extra.support_email` |
| `osduo_studio_slots` | Puts a "Need help signing in?" line in the `below_form` slot of every layout |
| `osduo_studio_assets` | Adds a small stylesheet for that line |

All of it is in `hooks.py` and `login.py`. Copy this folder as a starting point for your own plugin, rename the app, and prefix your layout names (here `lspe_`) so they never clash with other apps.

Install (OSDuo Studio must be installed first):

```bash
bench get-app <your-plugin-repo>
bench --site your-site install-app osduo_studio_plugin_example
```

The plugin guide is in [docs/plugins.md](../../docs/plugins.md).

License: MIT
