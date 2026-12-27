# Huawei Watch for Home Assistant

Pairs a Huawei watch app ("HA Watch") with Home Assistant and gives it a list of tiles. The watch
sees and controls only the entities on that list.

It needs the watch app "HA Watch", which is not published yet.

This is beta software: versions carry `beta` in their name until the first stable one.

## Install

You need Home Assistant 2026.11 or newer.

1. In Home Assistant: Settings > Marketplace > Add from link, and paste
   `https://github.com/r01k/ha-huawei-watch`.
2. Install it. Its setup page opens; a first install needs no restart, an update does.

Without the Marketplace: copy `custom_components/huawei_watch` into the `custom_components` folder
of Home Assistant and restart it.

## Pair a watch

1. Open HA Watch on the watch. It shows a 6-digit code.
2. In Home Assistant: Settings > Devices & services > Add integration > Huawei Watch.
3. Type the code, choose the user the watch acts as and the entities for its tiles.

The code is shown only while the dialog is open. One entry is one watch. The key stays on the
watch; Home Assistant keeps only its hash.

## What the watch can do with a tile

- Lights, fans, switches and the like show "Off" or "On" when they have no number.
- A script is run with the defaults of its fields. A script with a required field that has no
  default is refused: set it up in Home Assistant.
- Garage doors, gates, doors and covers without a device class move only from their own screen on
  the watch; awnings, blinds, curtains, shades, shutters and windows move on a tap.
- Details carry a timer's duration, a script's last run, the temperature unit of a thermostat, and
  the options of a select (cut to fit 6 KB, the current one always kept; the watch says "More in
  Home Assistant").

## Change tiles

Open the entry and choose Configure. The menu has two entries:

- User and list of tiles: who the watch acts as, and which entities it shows. Renamed entities
  keep their tile.
- Name and color of a tile: choose a tile, then give it a name (up to 24 characters) and a
  color. A color shows while the entity is on or active; off stays gray, and locks keep green
  and red. A field left empty uses Home Assistant's own; both empty removes the look. A renamed
  entity keeps its look, and a tile taken off the list loses it.

The icon of a tile will follow Home Assistant's own icon in a later beta. Watch apps of 1.2.0 or
older ignore the colors and show their own.

## Pair again, unpair

Add the integration again and choose the existing watch: it keeps its tiles and user, gets a new
key, and the old key stops working at once. Unpairing on the watch keeps the entry and its tiles.
Deleting the entry removes everything; the watch is then told it is not paired any more.

If Home Assistant restarts before the watch has fetched its key, pair again and choose the
existing watch.

## Security

- The watch has its own key. Whoever holds the watch can do on the listed entities what the chosen
  user may do, locks included. Choose a user without administrator rights.
- No login of Home Assistant is stored on the watch. Lost it? Delete its entry: the key is dead at
  once.
- The pairing address answers only while an "Add integration" dialog of Huawei Watch is open. The code
  is typed by an administrator who is signed in; it can't be tried out from outside.
