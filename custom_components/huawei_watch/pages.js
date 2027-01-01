// What the dialog of the tiles needs beyond the forms of Home Assistant. It loads this file with
// every page of its own. It only does something while that dialog is open, and nothing at all where
// it doesn't find what it expects.
const TYPE = 'huawei_watch_pages';
const NAME = 'ha-selector-' + TYPE;
const YAML = 'ha-selector-huawei_watch_yaml';
const EDITOR = 'ui.panel.config.automation.editor.';
// mdiDotsVertical and mdiPlaylistEdit
const DOTS = 'M12,16A2,2 0 0,1 14,18A2,2 0 0,1 12,20A2,2 0 0,1 10,18A2,2 0 0,1 12,16M12,10A2,2 0 0,1 1'
  + '4,12A2,2 0 0,1 12,14A2,2 0 0,1 10,12A2,2 0 0,1 12,10M12,4A2,2 0 0,1 14,6A2,2 0 0,1 12,8A'
  + '2,2 0 0,1 10,6A2,2 0 0,1 12,4Z';
const PEN = 'M3 6V8H14V6H3M3 10V12H14V10H3M20 10.1C19.9 10.1 19.7 10.2 19.6 10.3L18.6 11.3L20.7 13.4L'
  + '21.7 12.4C21.9 12.2 21.9 11.8 21.7 11.6L20.4 10.3C20.3 10.2 20.2 10.1 20 10.1M18.1 11.9L'
  + '12 17.9V20H14.1L20.2 13.9L18.1 11.9M3 14V16H10V14H3Z';
const GROUP = 'huawei-watch-tiles';

function change(field, value) {
  const init = { detail: { value }, bubbles: true, composed: true };
  field.dispatchEvent(new CustomEvent('value-changed', init));
}

// Links the lists of the pages, so that a tile can be dragged from one page to another, also to a
// full one, and has the menu that leads to the YAML and back.
class TilePages extends HTMLElement {
  connectedCallback() {
    this.form = this.getRootNode().host?.getRootNode();
    this.onAdded = event => this.added(event);
    this.onRemoved = event => this.removed(event);
    this.onChanged = event => this.changed(event);
    this.form?.addEventListener('item-added', this.onAdded);
    this.form?.addEventListener('item-removed', this.onRemoved);
    this.form?.addEventListener('value-changed', this.onChanged, true);
    this.timer = setInterval(() => this.link(), 200);
    requestAnimationFrame(() => this.addMenu());
  }

  disconnectedCallback() {
    clearInterval(this.timer);
    this.menu?.remove();
    this.dialog?.style.removeProperty('--dialog-content-padding');
    this.form?.removeEventListener('item-added', this.onAdded);
    this.form?.removeEventListener('item-removed', this.onRemoved);
    this.form?.removeEventListener('value-changed', this.onChanged, true);
  }

  // How many tiles fit on a page. Without it, from an older version, no page is ever full.
  get limit() {
    return this.selector?.[TYPE]?.page_tiles ?? Infinity;
  }

  // The lists that are there by now, one for each page.
  get lists() {
    const fields = [...this.form?.querySelectorAll?.('ha-selector') || []];
    const lists = fields.map(field => field.shadowRoot?.querySelector('ha-selector-object'));
    return lists.filter(Boolean);
  }

  // Puts every list that is there by now into one group, unless it is in one already.
  link() {
    this.addMenu();
    for (const list of this.lists) {
      const sortable = list.shadowRoot?.querySelector('ha-sortable');
      if (!sortable?.group && typeof sortable?._sortable?.option === 'function') {
        sortable.group = GROUP;
        sortable._sortable.option('group', GROUP);
      }
    }
  }

  // The menu of the dialog, as Home Assistant's own dialogs have it (hui-dialog-edit-view-header).
  addMenu() {
    const step = this.form?.host?.getRootNode().host;
    const dialog = step?.getRootNode().querySelector?.('ha-dialog');
    if (this.menu || !dialog || typeof step.submit !== 'function') {
      return;
    }
    const isYaml = !!this.selector?.[TYPE]?.is_yaml;
    const button = this.part('ha-icon-button', 'trigger', DOTS);
    button.label = this.text(step, 'ui.common.menu', 'Menu');
    const item = document.createElement('ha-dropdown-item');
    item.append(
      isYaml ? this.text(step, EDITOR + 'edit_ui', 'Edit in visual editor')
        : this.text(step, EDITOR + 'edit_yaml', 'Edit in YAML'),
      this.part('ha-svg-icon', 'icon', PEN),
    );
    this.menu = document.createElement('ha-dropdown');
    this.menu.slot = 'headerActionItems';
    this.menu.placement = 'bottom-end';
    this.menu.append(button, item);
    this.menu.addEventListener('wa-select', () => {
      change(this, true);
      step.submit();
    });
    dialog.append(this.menu);
    if (isYaml) {
      // Its dialogs give the editor the whole width.
      this.dialog = dialog;
      dialog.style.setProperty('--dialog-content-padding', '0');
    }
  }

  part(name, slot, path) {
    const part = document.createElement(name);
    part.slot = slot;
    part.path = path;
    return part;
  }

  text(step, key, english) {
    return step.hass?.localize?.(key) || english;
  }

  listOf(event) {
    return event.composedPath().find(part => part.localName === 'ha-selector-object');
  }

  // Comes first, from the list that gets the tile.
  added(event) {
    this.target = { list: this.listOf(event), index: event.detail?.index };
  }

  // Comes second, from the list that loses it.
  removed(event) {
    const source = this.listOf(event);
    const { list, index } = this.target || {};
    const place = event.detail?.index;
    const tile = source?.value?.[place];
    this.target = null;
    if (tile && list && list !== source) {
      const lists = this.lists;
      const pages = this.pagesOf(lists);
      pages[lists.indexOf(source)].splice(place, 1);
      this.put(tile, pages, lists.indexOf(list), index);
      this.save(lists, pages);
    }
  }

  // A tile that "Add" puts on a full page makes room there, too. Where there is none, Home
  // Assistant goes on as usual and the tiles can't be saved.
  changed(event) {
    const list = this.listOf(event);
    const count = list?.value?.length;
    const value = event.detail?.value;
    if (!(count >= this.limit) || value?.length !== count + 1) {
      return;
    }
    const lists = this.lists;
    const pages = this.pagesOf(lists);
    const number = lists.indexOf(list);
    this.put(value[count], pages, number, count);
    if (pages[number].length <= this.limit) {
      event.stopPropagation();
      this.save(lists, pages);
    }
  }

  pagesOf(lists) {
    return lists.map(list => [...(list.value || [])]);
  }

  save(lists, pages) {
    lists.forEach((list, number) => {
      const old = list.value || [];
      const tiles = pages[number];
      if (tiles.length !== old.length || tiles.some((tile, place) => tile !== old[place])) {
        change(list, tiles);
      }
    });
  }

  // Puts a tile on a page. A full page makes room first, so the tile stays where it was put.
  put(tile, pages, number, index) {
    let place = index;
    while (pages[number].length >= this.limit) {
      if (this.pushOn(pages, number)) {
        continue;
      }
      if (!this.pushBack(pages, number)) {
        break;
      }
      place -= 1;
    }
    pages[number].splice(Math.max(place, 0), 0, tile);
  }

  // The last tile goes to the top of the next page, and so on up to the first page with room.
  pushOn(pages, number) {
    const room = pages.findIndex((page, other) => other > number && page.length < this.limit);
    for (let other = room; other > number; other -= 1) {
      pages[other].unshift(pages[other - 1].pop());
    }
    return room > number;
  }

  // The first tile goes to the end of the page before, and so on back to the first one with room.
  pushBack(pages, number) {
    const room = pages.findLastIndex((page, other) => other < number && page.length < this.limit);
    if (room < 0) {
      return false;
    }
    for (let other = room; other < number; other += 1) {
      pages[other].push(pages[other + 1].shift());
    }
    return true;
  }
}

// The YAML in Home Assistant's own editor. Its selector would only pass on what it could read.
class TileYaml extends HTMLElement {
  connectedCallback() {
    const text = this.value || '';
    let editor = this.editor('ha-yaml-editor', { _yaml: text });
    if (editor.yaml !== text) {
      // That field is its own: should it change, what it is made of shows the text, without the
      // marks at a mistake.
      editor = this.editor('ha-code-editor', { value: text, mode: 'yaml' });
    }
    this.replaceChildren(editor);
    editor.focus();
  }

  editor(name, fields) {
    const editor = Object.assign(document.createElement(name), { inDialog: true }, fields);
    editor.addEventListener('value-changed', event => {
      event.stopPropagation();
      change(this, editor.yaml ?? event.detail.value);
    });
    return editor;
  }
}

if (!customElements.get(NAME)) {
  customElements.define(NAME, TilePages);
  customElements.define(YAML, TileYaml);
}
