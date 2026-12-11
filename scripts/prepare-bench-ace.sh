#!/bin/sh
# Run with sh from a native Bench root after dependency installation and asset linking.
set -eu

web_user="${1:-www-data}"
base_url="${2:?Usage: sh prepare-bench-ace.sh NGINX_USER SITE_BASE_URL}"

command -v setfacl >/dev/null || { echo "Install the OS ACL tools (setfacl) first." >&2; exit 1; }
id "$web_user" >/dev/null
ace_dir="$(realpath -e sites/assets/frappe/node_modules/ace-builds)"
test -d "$ace_dir"

setfacl -m "u:$web_user:--x" "$(dirname "$ace_dir")"
find "$ace_dir" -type d -exec setfacl -m "u:$web_user:--x" {} +
find "$ace_dir" -type f -name '*.js' -exec setfacl -m "u:$web_user:r--" {} +

for mode in src-noconflict src-min-noconflict; do
	status="$(curl -sS -o /dev/null -w '%{http_code}' \
		"${base_url%/}/assets/frappe/node_modules/ace-builds/$mode/ace.js")"
	if [ "$status" != 200 ]; then
		echo "Ace $mode returned HTTP $status. Check web-server path and parent ACLs." >&2
		exit 1
	fi
done
echo "Frappe Ace is served in both modes."
