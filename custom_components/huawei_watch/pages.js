// Links the lists of the pages in the dialog of the tiles, so that a tile can be dragged from one
// page to another, and keeps the default out of an emptied name field. Home Assistant loads this
// file with every page of its own. It only does something while that dialog is open, and nothing
// at all where it doesn't find what it expects.
const NAME = 'ha-selector-huawei_watch_pages';
const GROUP = 'huawei-watch-tiles';

class TilePages extends HTMLElement {
  connectedCallback() {
    this.form = this.getRootNode().host?.getRootNode();
    this.onAdded = event => this.added(event);
    this.onRemoved = event => this.removed(event);
    this.onTile = event => this.opened(event.detail?.dialogParams);
    this.form?.addEventListener('show-dialog', this.onTile);
    this.form?.addEventListener('item-added', this.onAdded);
    this.form?.addEventListener('item-removed', this.onRemoved);
    this.timer = setInterval(() => this.link(), 200);
  }

  disconnectedCallback() {
    clearInterval(this.timer);
    this.form?.removeEventListener('show-dialog', this.onTile);
    this.form?.removeEventListener('item-added', this.onAdded);
    this.form?.removeEventListener('item-removed', this.onRemoved);
  }

  // Puts every list that is there by now into one group, unless it is in one already.
  link() {
    for (const field of this.form?.querySelectorAll?.('ha-selector') || []) {
      const list = field.shadowRoot?.querySelector('ha-selector-object');
      const sortable = list?.shadowRoot?.querySelector('ha-sortable');
      if (!sortable?.group && typeof sortable?._sortable?.option === 'function') {
        sortable.group = GROUP;
        sortable._sortable.option('group', GROUP);
      }
    }
  }

  // The dialog of a tile has its values by now. Home Assistant would go on showing the default in
  // gray in an empty field, but there it means no name.
  opened(params) {
    if (Array.isArray(params?.schema)) {
      params.schema = params.schema.map(({ default: _, ...field }) => field);
    }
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
      this.change(source, source.value.filter(other => other !== tile));
      this.change(list, tiles);
    }
  }

  change(list, value) {
    const init = { detail: { value }, bubbles: true, composed: true };
    list.dispatchEvent(new CustomEvent('value-changed', init));
  }
}

if (!customElements.get(NAME)) {
  customElements.define(NAME, TilePages);
}
