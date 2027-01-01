# Huawei Watch for Home Assistant

Pairs a Huawei watch app ("HA Watch") with Home Assistant and lets you choose its tiles. The watch
sees and controls only the entities on that list.

You'll also need the HA Watch app on your watch. It isn't published yet.

This is beta software. Version numbers include `beta` until the first stable release.

## Supported watches

HA Watch is built for Huawei's lightweight HarmonyOS watches (lite wearable, API 7). It has only
been tested on the Huawei Watch GT 5 Pro with HarmonyOS 6.0.0. Other models may work but are
untested. It is not for Wear OS or Apple Watch.

## Install

You need Home Assistant 2026.11 or newer.

1. In Home Assistant: Settings > Marketplace > Add from link, and paste
   `https://github.com/r01k/ha-huawei-watch`.
2. Install it. Its setup page opens. A first install doesn't need a restart, but updates do.

Without the Marketplace: copy `custom_components/huawei_watch` into the `custom_components` folder
of Home Assistant and restart it.

### Update

Install the update, then restart Home Assistant. Your watches stay paired and keep their tiles.
Updating the watch app keeps the pairing too.

## Pair a watch

1. Open HA Watch on the watch, tap Set up and enter the address of your Home Assistant: http or
   https, the name or IP address, and the port if there is one.
2. In Home Assistant: Settings > Devices & services > Add integration > Huawei Watch.
3. The watch now shows a 6-digit code. Enter it in the dialog, and keep HA Watch open until the code
   disappears. If you already have a watch in Home Assistant, choose "A new watch".
4. Your watch is paired. Now choose the entities for its tiles. Take your time: you don't need the
   watch for this. The watch shows "No tiles yet" until you choose some. While HA Watch is open, new
   tiles appear within a few seconds. If you close the dialog, you can choose the tiles later under
   Configure.

**The app closed before the code disappeared?** Open it again within 10 minutes, and it finishes
pairing by itself. Later than that, use Reconfigure as described below.

The watch is linked to the user who pairs it. To link it to another user, sign in to Home
Assistant as that user and pair the watch again. Only administrators can pair a watch.

If you give entities the label "Huawei Watch" before pairing, they become the first tiles and show up
right after pairing.

The watch shows a code only while a pairing dialog is open. Each entry is one watch. The key stays
on the watch; Home Assistant keeps only its hash.

## Pair a watch again

Do this when the watch is already in Home Assistant but no longer paired: after unpairing it,
reinstalling the app or changing the address. Don't delete the entry, or you'll lose your tiles.
Reloading it doesn't help.

1. Open HA Watch on the watch. Tap Set up or Pair again if you see it, and enter the address if the
   watch asks for it. If it still shows your tiles, unpair it first.
2. In Home Assistant: Settings > Devices & services > Huawei Watch. Open the three-dot menu of your
   watch and choose Reconfigure.
3. Enter the code from the watch, and keep HA Watch open until your tiles appear.

The watch keeps its tiles and their settings, and is linked to the user who pairs it again. It gets
a new key, and the old one stops working immediately.

**No Reconfigure in the menu?** If the entry is disabled, enable it. Otherwise your version of the
integration is older: update it and restart Home Assistant. Or go to Add integration > Huawei Watch,
enter the code and choose the existing watch.

**Replacing the watch?** Reconfigure the old watch's entry with the code from the new one. The new
watch takes over the tiles, and the old one stops working. The entry keeps the old watch's name and
model.

## Unpair or delete a watch

**Unpair on the watch:** go to the Settings tile > Unpair. The watch forgets the address and its
key. The entry in Home Assistant stays, with its tiles, so you can pair the watch again later.

Unpairing also works without a connection. In that case, Home Assistant doesn't know about it and
still accepts the old key until you pair the watch again or delete its entry. The key is no longer
on the watch.

**Delete in Home Assistant:** choose Delete in the entry's three-dot menu. This deletes the watch's
list of tiles and their names, colors and "Ask first" settings. Your entities aren't affected. The
watch then shows "No longer paired". To use it again, pair it as a new watch.

## Change the address or move Home Assistant

**New address, same Home Assistant:** unpair the watch, tap Pair again, enter the new address, then
use Reconfigure as described above. Your tiles stay.

**Home Assistant moved to another machine from a backup:** the watch and its tiles move with it. If
the address is the same, there's nothing to do. If not, follow the steps for a new address.

**A different Home Assistant:** unpair the watch, then pair it there as a new watch. Tiles don't
move from one Home Assistant to another. The first one keeps its entry until you delete it.

## No code on the watch?

While it waits, the watch should show "Pair in Home Assistant" ("Pair the watch" in older app
versions). The code appears a few seconds after you open the dialog. If it doesn't:

- **The dialog must be open.** Use Add integration for a new watch or Reconfigure for an existing
  one. After 15 minutes without a step, close the dialog and open it again.
- **The watch shows your tiles.** It's still paired. Unpair it first.
- **The watch shows "Unpaired" or "No longer paired".** Tap Pair again.
- **The app closed.** The watch closes it when the screen turns off. Open HA Watch again; it
  continues where it was.
- **The address belongs to another Home Assistant.** Tap Change address and check it.
- **The watch shows "No connection".** Check your phone's connection and the address.

A code that isn't used within 5 minutes is replaced by a new one. Always enter the one on the
screen.

If Home Assistant restarts while the watch still shows the code, start over. If the watch is already
in Home Assistant by then, use Reconfigure.

**"No tiles yet"?** Your watch is paired, but its list is empty. Open Configure and choose its tiles.

If the watch shows "No longer paired" but is still in Home Assistant, the user it was linked to may
have been deleted or deactivated. Tap Pair again on the watch and use Reconfigure.

## What the watch can do with a tile

- Lights, fans, switches and the like show "Off" or "On" when they have no number.
- Scripts run with their default field values. If a required field has no default, the script
  won't run until you set one in Home Assistant.
- Garage doors, gates, doors and covers without a device class can only be moved from their own
  screen on the watch; awnings, blinds, curtains, shades, shutters and windows move on a tap.
- Covers that can only tilt can be tilted open and closed. For covers that also move up and down,
  you can only set the position. Requires watch app 1.3.0-beta.11 or later.
- Media players have their own screen with the buttons Home Assistant shows for them: play, pause,
  previous, next, volume and power. Cover art isn't shown. Requires watch app 1.3.0-beta.20 or later.
- You can set a timer's duration on its screen. Requires watch app 1.3.0 or later.
- Detail screens show a timer's duration, when a script last ran, a thermostat's temperature unit
  and a select's options. Very long option lists are cut off, keeping the current one, and the watch
  shows "More in Home Assistant".

## Change the tiles

Open the entry and choose Configure. It shows a list for each page of the watch. Drag a tile by its
handle to move it, also to another page. A page holds 1 to 7 tiles. There is always one empty page at
the end for starting a new one, up to 6 pages. Settings is always on a page of its own after them.
When you drag or add a tile to a full page, the last tile on that page moves to the next one.

To edit everything at once as text, open the three-dot menu at the top right and choose "Edit in
YAML". "Edit in visual editor" in the same menu brings you back to the lists. Your changes go along
both ways, and nothing is saved until you choose Submit.

Renamed entities keep their tiles. The watch can see and control only the entities on this list.

Each tile has these settings:

- Name: up to 24 characters. Leave it empty to use the name from Home Assistant.
- Show name: turn it off to show no name on the tile.
- Color: shows while the entity is on or active. Off is always gray, and locks stay green or red. The
  watch uses lighter shades than Home Assistant, so that the text stays readable.
- Ask first: requires confirmation before a tap does anything. Only for tiles that act on a tap.
  Requires watch app 1.3.0 or later.

In YAML it looks like this. Only `entity` is required:

```yaml
- page:
  - entity: light.kitchen
    name: Kitchen
    color: amber
  - entity: scene.movie_night
    ask_first: true
- page:
  - entity: light.garage
    show_name: false
```

Comments aren't kept.

Your own pages, tiles without a name, and the page for Settings need a later version of the watch app.
Until then, the watch shows the same tiles in the same order, 7 per page, with their names and with
Settings right after the last tile. It then shows at most 41 tiles instead of 42.

If the three-dot menu is missing after an update, or you can't drag a tile to another page, reload
the page in your browser.

You can also edit this list in the watch app's settings, with "Arrange tiles", "Ask first" and
"Remove a tile". Requires watch app 1.3.0 or later. This only changes the list, never the entity. You
can't add tiles on the watch, only here. If you make changes in both places at once, all of them are
kept.

A tile uses its entity's icon from Home Assistant. To change it, open the entity's settings in Home
Assistant. Only Material Design Icons (mdi:) are supported; with any other icon, the tile shows a
default one. Watch app versions 1.2.0 and earlier ignore colors and use their own icons.

## Last seen

The watch's device page shows when the app last contacted Home Assistant, under Diagnostic. While the
app is open, the time updates at most once a minute. It stays after you close the app, restart Home
Assistant or unpair the watch. After pairing a new watch or installing this update, it shows
"Unknown" until the app next connects.

## App version

The watch's device page also shows the version of the watch app, under Diagnostic. It updates when
the app connects after an update. Older watch apps don't send their version, so it shows "Unknown"
for them.

## Security

- The watch has its own key. Anyone holding the watch can do whatever its user can do with the
  listed entities, including locks. It never sees or controls an entity that isn't on the list. Its
  user is the administrator who paired it.
- No Home Assistant login is stored on the watch. If you lose it, delete its entry and the key stops
  working immediately.
- Pairing only works while an Add integration or Reconfigure dialog of Huawei Watch is open. The
  code is entered by a signed-in administrator, so nobody can try codes from outside.
