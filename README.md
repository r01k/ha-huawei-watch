# Huawei Watch for Home Assistant

Pairs a Huawei watch app ("HA Watch") with Home Assistant and gives it a list of tiles. The watch
sees and controls only the entities on that list.

It needs the watch app "HA Watch", which is not published yet.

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

## Change tiles

Open the entry and choose Configure. Renamed entities keep their tile.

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
