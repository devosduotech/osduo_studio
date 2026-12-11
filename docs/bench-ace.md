# Checking Frappe's Desk code editor on native Bench

If Template or CSS is blank or not editable on an editable layout and the browser shows an `ace.js` 404, check that Nginx can read Frappe's Ace assets. Changing permissions in Desk or running `bench migrate` won't fix this.

After Frappe's Node dependencies are installed, `bench build` has linked the assets, and the site is reachable, run this from the Bench root as the Bench owner:

```sh
sh apps/osduo_studio/scripts/prepare-bench-ace.sh www-data https://YOUR-SITE
```

Use the actual Nginx worker user instead of `www-data` if it differs. The script requires `setfacl` (the `acl` package on Debian/Ubuntu), `realpath`, and `curl`. It grants that user traversal only on Frappe's `node_modules` directory and its Ace directories, and read access only to Ace JavaScript. It checks HTTP `200` for both the developer-mode and minified editor URLs. Re-run it if a deploy recreates `node_modules`. No app install hook runs it or changes host permissions.

If the check still fails, use `namei -l` on `sites/assets/frappe/node_modules/ace-builds/src-noconflict/ace.js` and check whether the Nginx worker can traverse each parent and resolve the asset symlinks. For container deployments, check the filesystem inside the container serving `/assets`; a host ACL alone may not fix its asset mount.
