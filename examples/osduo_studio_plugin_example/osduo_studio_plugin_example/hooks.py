app_name = "osduo_studio_plugin_example"
app_title = "OSDuo Studio Plugin Example"
app_publisher = "OSDuo Tech"
app_description = "Example plugin for OSDuo Studio: a layout, a context hook, a slot and a stylesheet"
app_email = "developer@osduotech.com"
app_license = "mit"

required_apps = ["osduo_studio"]

# Folders inside this package; each sub-folder with a layout.json is one layout
osduo_studio_layouts = ["login_layouts"]

# Called with the ls dict before rendering; add your own data under ls["extra"]
osduo_studio_context = ["osduo_studio_plugin_example.login.add_context"]

# slot name -> function(ls) returning HTML
osduo_studio_slots = {
	"below_form": "osduo_studio_plugin_example.login.help_notice",
}

# Same-site paths or https URLs, added to the login page
osduo_studio_assets = {
	"css": ["/assets/osduo_studio_plugin_example/css/osduo_studio_plugin_example.css"],
}
