# Huawei Watch for Home Assistant

Pairs a Huawei watch app ("HA Watch") with Home Assistant and lets you choose its tiles. The watch
sees and controls only the entities on that list.

You'll also need the HA Watch app on your watch. It isn't published yet.

This is beta software. Version numbers include `beta` until the first stable release.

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
3. The watch now shows a 6-digit code. Enter it in the dialog. If you already have a watch in Home
   Assistant, choose "A new watch". Then choose the user the watch acts as and the entities for its
   tiles.
4. Keep HA Watch open until your tiles appear.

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

The watch keeps its user, its tiles and their settings. It gets a new key, and the old one stops
working immediately.

**No Reconfigure in the menu?** If the entry is disabled, enable it. Otherwise your version of the
integration is older: update it and restart Home Assistant. Or go to Add integration > Huawei Watch,
enter the code and choose the existing watch.

**Replacing the watch?** Reconfigure the old watch's entry with the code from the new one. The new
watch takes over the tiles, and the old one stops working. The entry keeps the old watch's name and
model.

## Unpair or delete a watch

**Unpair on the watch:** go to the Settings tile > Unpair. The watch forgets the address and its
key. The entry in Home Assistant stays, with its user and tiles, so you can pair the watch again
later.

Unpairing also works without a connection. In that case, Home Assistant doesn't know about it and
still accepts the old key until you pair the watch again or delete its entry. The key is no longer
on the watch.

**Delete in Home Assistant:** choose Delete in the entry's three-dot menu. This deletes the watch's
list of tiles, their names, colors and "Ask first" settings, and the choice of user. Your entities
aren't affected. The watch then shows "No longer paired". To use it again, pair it as a new watch.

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

If Home Assistant restarts before your tiles appear, pair the watch again.

If the watch goes straight back to "No longer paired" after pairing, its user was deleted or
deactivated. Open Configure > User and tiles, choose another user, and open HA Watch again.

## What the watch can do with a tile

- Lights, fans, switches and the like show "Off" or "On" when they have no number.
- Scripts run with their default field values. If a required field has no default, the script
  won't run until you set one in Home Assistant.
- Garage doors, gates, doors and covers without a device class can only be moved from their own
  screen on the watch; awnings, blinds, curtains, shades, shutters and windows move on a tap.
- The duration of a timer can be set on its screen, from watch app 1.3.0 on.
- Detail screens show a timer's duration, when a script last ran, a thermostat's temperature unit
  and a select's options. Very long option lists are cut off, keeping the current one, and the watch
  shows "More in Home Assistant".

## Change the user or tiles

Open the entry and choose Configure. The menu has two entries:

- User and tiles: who the watch acts as and which entities it shows. Renamed entities keep their
  tiles.
- Customize a tile: choose a tile, then give it a name (up to 24 characters) and a color. The color
  shows while the entity is on or active. Off is always gray, and locks stay green or red. Empty
  fields use Home Assistant's defaults. A renamed entity keeps its customizations, and removing a
  tile deletes them.
  For a tile that acts on a tap, turn on "Ask first" to require confirmation. Requires watch app
  1.3.0 or later.

The watch app can edit the same list from 1.3.0 on: Settings on the watch has "Arrange tiles", "Ask
first" and "Remove a tile". Only the list changes, never the entity. Add tiles here; you can't add
them on the watch. Changes made in both places at once are all kept.

The icon of a tile is the one that its entity has in Home Assistant: change it there, in the
settings of the entity. Icons of other sets than Material Design Icons (mdi:) can't be shown; such a
tile gets the icon of its kind. Watch app versions 1.2.0 and earlier ignore colors and use their own
icons.

## Security

- The watch has its own key. Anyone holding the watch can do whatever the chosen user can do with
  the listed entities, including locks. Choose a user without administrator rights.
- No Home Assistant login is stored on the watch. If you lose it, delete its entry and the key stops
  working immediately.
- Pairing only works while an Add integration or Reconfigure dialog of Huawei Watch is open. The
  code is entered by a signed-in administrator, so nobody can try codes from outside.
