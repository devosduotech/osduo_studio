# Contributing to OSDuo Studio

Thanks for helping. New layouts, translations, plugins, bug reports and fixes are all welcome.

## Before you start

- For anything larger than a small fix, open an issue first so we can agree on the approach.
- Security problems: see [SECURITY.md](SECURITY.md), not a public issue.

## Development setup

```bash
cd frappe-bench
bench get-app https://github.com/devosduotech/osduo_studio --branch develop
bench --site dev.localhost install-app osduo_studio
cd apps/osduo_studio
pre-commit install
```

Run the tests:

```bash
bench --site dev.localhost set-config allow_tests true
bench --site dev.localhost run-tests --app osduo_studio
```

## Rules for changes

- Target `develop`. The `version-15` and `version-16` branches are for releases.
- The code must work on **Frappe v15 and v16** and stay **Python 3.10 compatible**. Put anything version-specific in `osduo_studio/compat.py`. CI runs every test on both versions; a pull request is merged only when both pass.
- Never copy Frappe's login form. Layouts wrap it via `{{ login_form }}`, so upstream fixes keep flowing in.
- Escape anything that is not trusted HTML. Frappe's Jinja does not auto-escape.
- Add or update tests with the change, and keep pull requests small and focused on one thing.
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:` …).

## Adding a layout

Create `osduo_studio/layouts/<name>/` with `layout.json`, `template.html` and `style.css`, following the [layout contract](docs/layout-contract.md). Make it mobile-first and check it at 320, 768 and 1440 px. It is picked up on `bench migrate`.

## Adding a translation

Add `osduo_studio/translations/<language>.csv` with `source,translation,context` rows. Only translate strings Frappe does not already translate, so terms stay the same as in Desk.

## Releasing

For maintainers:

1. Open a release PR into `develop` that bumps the package version in `osduo_studio/__init__.py` and updates the changelog. Merge it once CI passes.
2. Promote the release commit to the matching Frappe version branch.
3. Publish a GitHub release using a tag that starts with the Frappe major version: `v15.X.Y` for `version-15` or `v16.X.Y` for `version-16`.

Once OSDuo Studio is registered with the [Frappe Marketplace](https://github.com/frappe/marketplace), configure `MARKETPLACE_FORK` (a fork in `owner/repo` format) and `MARKETPLACE_PR_TOKEN` (a classic token with `public_repo` access). The publish workflow can then open a registry PR when a GitHub release is published, or be run manually from Actions.

## License

By contributing you agree that your contributions are licensed under the [MIT License](LICENSE).
