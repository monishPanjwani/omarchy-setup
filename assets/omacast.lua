-- Omacast is the default launcher and menu entry point.
-- Respect personal actions in bindings.lua; ask before overriding custom keys.
-- Super+V is an explicitly approved exception for Omacast clipboard history.
-- Clear legacy dictation bindings. Pause and Right Ctrl are configured separately.
hl.unbind("ALT + Alt_R")
hl.unbind("CTRL + ALT + SPACE")
hl.unbind("ESCAPE")

o.rebind("SUPER + SPACE", "Omacast launcher", hl.dsp.global("omacast:toggle"), { submap_universal = true })
o.rebind("ALT + SPACE", "Omacast launcher", hl.dsp.global("omacast:toggle"), { submap_universal = true })
-- Super+E belongs to the personal Files binding in bindings.lua.
o.rebind("SUPER + CTRL + E", "Omacast emoji", hl.dsp.global("omacast:emoji"), { submap_universal = true })
-- Keep Super+V available for pasting into Omacast while its submap is active.
o.rebind("SUPER + V", "Omacast clipboard history", hl.dsp.global("omacast:clipboard"))
o.rebind("SUPER + CTRL + V", "Omacast clipboard history", hl.dsp.global("omacast:clipboard"), { submap_universal = true })
o.rebind("SUPER + SHIFT + CTRL + SPACE", "Omacast switch theme", hl.dsp.global("omacast:theme"), { submap_universal = true })

-- Omacast can open these Omarchy menu sections directly. Wallpaper uses the
-- stock image picker through Omacast's Background action. Keep native audio,
-- Bluetooth, network, display and power-profile panels on their current keys.
local function menu(keys, label, command)
  o.rebind(keys, "Omacast " .. label, "omarchy-shell omacast run " .. command,
    { submap_universal = true })
end
menu("SUPER + CTRL + SPACE", "wallpaper picker", "omarchy:appearance.background")
menu("SUPER + CTRL + H", "hardware menu", "omarchy:trigger.hardware")
menu("SUPER + CTRL + C", "capture menu", "omarchy:trigger.capture")
menu("SUPER + CTRL + O", "toggle menu", "omarchy:trigger.toggle")
menu("SUPER + CTRL + S", "share menu", "omarchy:trigger.share")
menu("SUPER + CTRL + R", "reminder menu", "omarchy:trigger.reminder")
menu("SUPER + ESCAPE", "system menu", "omarchy:system")

-- While open, pass in-app navigation, paste and clear-search shortcuts to
-- Omacast. The universal entry shortcuts above remain available in this submap.
hl.define_submap("omacast", function()
  hl.bind("SUPER + F24", hl.dsp.no_op())
end)

-- Original Omarchy interfaces remain available alongside the Omacast defaults.
-- These dispatch to the installed shell, so package updates supply the UI.
-- Alt adds a stock-interface fallback; Shift avoids occupied combinations.
-- All are universal so they also work while Omacast's submap is active.
o.rebind("SUPER + ALT + SPACE", "Omarchy original launcher", { menu = "root" }, { submap_universal = true })
o.bind("SUPER + SHIFT + ALT + SPACE", "Omarchy original apps", "omarchy-shell omarchy.dock apps", { submap_universal = true })
o.bind("SUPER + ALT + E", "Omarchy original emoji", { panel = "omarchy.emojis" }, { submap_universal = true })
o.bind("SUPER + ALT + V", "Omarchy original clipboard", { panel = "omarchy.clipboard" }, { submap_universal = true })
o.bind("SUPER + CTRL + ALT + SPACE", "Omarchy original wallpaper", { menu = "background" }, { submap_universal = true })
o.bind("SUPER + SHIFT + CTRL + ALT + SPACE", "Omarchy original themes", { menu = "theme" }, { submap_universal = true })
o.bind("SUPER + CTRL + ALT + H", "Omarchy original hardware", { menu = "hardware" }, { submap_universal = true })
o.bind("SUPER + SHIFT + CTRL + ALT + C", "Omarchy original capture", { menu = "capture" }, { submap_universal = true })
o.bind("SUPER + CTRL + ALT + O", "Omarchy original toggles", { menu = "toggle" }, { submap_universal = true })
o.bind("SUPER + CTRL + ALT + S", "Omarchy original share", { menu = "share" }, { submap_universal = true })
o.bind("SUPER + SHIFT + CTRL + ALT + R", "Omarchy original set reminder", { menu = "reminder-set" }, { submap_universal = true })
o.bind("SUPER + ALT + ESCAPE", "Omarchy original system", { menu = "system" }, { submap_universal = true })
