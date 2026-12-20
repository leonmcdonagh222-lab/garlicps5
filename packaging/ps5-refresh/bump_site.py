"""Bump the website and installer script to JOSIAH SAVE EDITOR 1.68.0."""
from pathlib import Path
R = Path(__file__).resolve().parents[2]

p = R / "docs/index.html"
t = p.read_text(encoding="utf-8")
t = t.replace("save-garage-custom-1.67.1", "save-garage-custom-1.68.0").replace("1.67.1", "1.68.0")
t = t.replace("<h3>Save Garage</h3>", "<h3>JOSIAH SAVE EDITOR</h3>")
t = t.replace('<h3 id="dl-sg-title">Save Garage</h3>', '<h3 id="dl-sg-title">JOSIAH SAVE EDITOR</h3>')
t = t.replace("Save Garage 1.68.0 custom build for JOSIAHMODZ7.", "JOSIAH SAVE EDITOR 1.68.0 custom build for JOSIAHMODZ7.")
t = t.replace("Save Garage 1.68.0 custom", "JOSIAH SAVE EDITOR 1.68.0")
t = t.replace(">Get Save Garage<", ">Get JOSIAH SAVE EDITOR<")
t = t.replace("The custom Save Garage made for JOSIAHMODZ7. It signs in through your local Josiah Saves app and keeps your settings.",
              "JOSIAH SAVE EDITOR is the custom Save Garage made for JOSIAHMODZ7. It opens as a desktop app window, not the internet, signs in through your local Josiah Saves app and keeps your settings.")
t = t.replace("App installer with the custom profile picture. Adds a shortcut.",
              "Desktop app installer. Opens in its own window, not the internet. Adds a shortcut and the custom profile picture.")
t = t.replace("<b>Stays local.</b> It does not call the original Save Garage servers.",
              "<b>Desktop app window.</b> Opens in its own window and stays local. It does not call the original Save Garage servers.")
p.write_text(t, encoding="utf-8")

p = R / "packaging/save-garage/windows-installer.nsi"
t = p.read_text(encoding="utf-8")
t = t.replace("1.67.1", "1.68.0")
p.write_text(t, encoding="utf-8")
print("BUMPED_SITE")
