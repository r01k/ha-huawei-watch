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

// Links the lists of the pages, so that a tile can be dragged from one page to another, and has the
// menu that leads to the YAML and back.
class TilePages extends HTMLElement {
  connectedCallback() {
    this.form = this.getRootNode().host?.getRootNode();
    this.onAdded = event => this.added(event);
    this.onRemoved = event => this.removed(event);
    this.form?.addEventListener('item-added', this.onAdded);
    this.form?.addEventListener('item-removed', this.onRemoved);
    this.timer = setInterval(() => this.link(), 200);
    requestAnimationFrame(() => this.addMenu());
  }

  disconnectedCallback() {
    clearInterval(this.timer);
    this.menu?.remove();
    this.dialog?.style.removeProperty('--dialog-content-padding');
    this.form?.removeEventListener('item-added', this.onAdded);
    this.form?.removeEventListener('item-removed', this.onRemoved);
  }

  // Puts every list that is there by now into one group, unless it is in one already.
  link() {
    this.addMenu();
    for (const field of this.form?.querySelectorAll?.('ha-selector') || []) {
      const list = field.shadowRoot?.querySelector('ha-selector-object');
      const sortable = list?.shadowRoot?.querySelector('ha-sortable');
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
    const tile = source?.value?.[event.detail?.index];
    this.target = null;
    if (tile && list && list !== source) {
      const tiles = [...(list.value || [])];
      tiles.splice(index, 0, tile);
      change(source, source.value.filter(other => other !== tile));
      change(list, tiles);
    }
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
