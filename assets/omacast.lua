-- Omacast is the default launcher and menu entry point.
-- Disable dictation shortcuts and Superwhisper's remaining shortcuts.
hl.unbind("ALT + Alt_R")
hl.unbind("CTRL + ALT + SPACE")
hl.unbind("ESCAPE")

o.rebind("SUPER + SPACE", "Omacast launcher", hl.dsp.global("omacast:toggle"), { submap_universal = true })
o.rebind("ALT + SPACE", "Omacast launcher", hl.dsp.global("omacast:toggle"), { submap_universal = true })
o.rebind("SUPER + ALT + SPACE", "Omacast apps / launcher", hl.dsp.global("omacast:toggle"), { submap_universal = true })
o.rebind("SUPER + E", "Omacast emoji", hl.dsp.global("omacast:emoji"), { submap_universal = true })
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
