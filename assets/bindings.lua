-- Keep only your personal keybinding overrides here. Add new bindings with
-- o.bind or replace defaults with o.rebind.

-- See current bindings and descriptions:
--   omarchy menu keybindings --print

-- To disable every Omarchy default binding, set this in
-- ~/.config/hypr/hyprland.lua before require("default.hypr.omarchy"), then add
-- only the bindings you want below:
--   omarchy_default_bindings = false

-- To disable all preinstalled app/webapp bindings, set:
  omarchy_preinstalled_bindings = false
--browser
hl.unbind("SUPER + SHIFT + RETURN")
hl.unbind("SUPER + SHIFT ALT + B")
hl.unbind("SUPER + SHIFT + B")
o.bind("SUPER + B", "Browser", "omarchy launch browser")
o.bind("SUPER + SHIFT + B", "Private Browser", "omarchy launch browser --private")

--Files Manger
hl.unbind("SUPER + SHIFT + F")
hl.unbind("SUPER + SHIFT + ALT + F")
o.bind("SUPER + E", "File manager", "omarchy launch nautilus")
o.rebind("SUPER + SHIFT + E", "File manager (cwd)", "omarchy launch nautilus cwd")

--Code
hl.unbind("SUPER + C")
o.bind("SUPER + C", "VS code", "omarchy-launch-editor")

hl.unbind("SUPER + V")
hl.unbind("SUPER + CTRL + V")
o.bind("SUPER + V", "Clipboard manger", "omarchy-shell shell toggle omarchy.clipboard")

hl.unbind("SUPER + SHIFT + S")

-- Add a new binding.
-- o.bind("SUPER + SHIFT + R", "SSH", "alacritty -e ssh your-server")

-- Change an existing binding. o.rebind takes the same arguments as o.bind.
-- This example replaces the default file manager with Flea.
-- o.rebind("SUPER + SHIFT + F", "File manager", { launch = "flea" })

-- Disable a default binding without replacing it.
-- hl.unbind("SUPER + SHIFT + B")

-- Logitech MX Keys examples:
-- o.bind("SUPER + H", nil, "voxtype record toggle")
-- o.bind("SUPER + PERIOD", nil, { panel = "omarchy.emojis" })

-- Replace the background switcher with the top-bar Wi-Fi/network panel.
o.rebind("SUPER + CTRL + W", "Wi-Fi / Network", { panel = "omarchy.network" })

-- Fixed monitor workspaces: Super targets Acer/HDMI, Alt targets the laptop.
-- Shift sends the focused window to the selected screen and follows it.
local function bind_monitor_workspaces(modifier, output, label)
  for slot = 1, 10 do
    local workspace_slot = slot
    local key = "code:" .. tostring(slot + 9)
    o.rebind(modifier .. " + " .. key, label .. " workspace " .. slot,
      o.workspaces.focus(slot, output))
    o.rebind(modifier .. " + SHIFT + " .. key,
      "Send window to " .. label .. " workspace " .. slot, function()
        local monitor = hl.get_monitor(output)
        local window = hl.get_active_window()
        if not monitor or not window then return end
        local address = "address:" .. window.address
        o.workspaces.focus(workspace_slot, output)()
        hl.dispatch(hl.dsp.window.move({
          workspace = tostring(o.workspaces.workspace_id(monitor, workspace_slot)),
          window = address,
          follow = true,
        }))
      end)
  end
end

bind_monitor_workspaces("SUPER", "HDMI-A-1", "Acer")
bind_monitor_workspaces("ALT", "eDP-1", "Laptop")

-- Output volume keys: retain their actions with a 150% ceiling.
o.rebind("XF86AudioRaiseVolume", "Volume up", "/home/monish/.config/omarchy/scripts/volume-150 raise", { locked = true, repeating = true })
o.rebind("XF86AudioLowerVolume", "Volume down", "/home/monish/.config/omarchy/scripts/volume-150 lower", { locked = true, repeating = true })
o.rebind("XF86AudioMute", "Mute", "/home/monish/.config/omarchy/scripts/volume-150 mute-toggle", { locked = true })
o.rebind("ALT + XF86AudioRaiseVolume", "Volume up precise", "/home/monish/.config/omarchy/scripts/volume-150 +1", { locked = true, repeating = true })
o.rebind("ALT + XF86AudioLowerVolume", "Volume down precise", "/home/monish/.config/omarchy/scripts/volume-150 -1", { locked = true, repeating = true })

-- Replace the theme menu shortcut with the system monitor.
o.rebind("SUPER + CTRL + T", "Activity / btop", { tui = "btop" })

o.bind_hold("Pause",
  "Start Superwhisper push-to-talk", "/usr/bin/superwhisper start",
  "Stop Superwhisper push-to-talk", "/usr/bin/superwhisper stop")
