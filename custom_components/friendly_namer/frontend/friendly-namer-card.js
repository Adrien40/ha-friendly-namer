/**
 * Friendly Namer Lovelace Card (`custom:friendly-namer-card`)
 * Native Web Component using Home Assistant CSS theme variables and WebSocket API.
 */

const CARD_I18N = {
  fr: {
    defaultTitle: "Friendly Namer",
    subtitle: "Prévisualisation et renommage par lot (identifiants préservés)",
    total: "Total",
    pending: "En attente",
    backups: "Sauvegardes",
    searchPlaceholder: "Rechercher par identifiant, appareil, profil ou libellé…",
    allStatuses: "Tous les statuts",
    statusPending: "En attente",
    statusApplied: "Appliqué",
    statusCustomized: "Personnalisé",
    allProfiles: "Tous les profils",
    profileZlinky: "LiXee ZLinky_TIC",
    profileSolaredge: "SolarEdge Modbus",
    profileZ2m: "Zigbee2MQTT multi-canaux",
    profileCustom: "Règles personnalisées",
    refresh: "Actualiser",
    applySelected: "Appliquer la sélection",
    restoreOriginals: "Restaurer les noms d'origine",
    selectAll: "Tout sélectionner",
    selectEntity: "Sélectionner",
    colDeviceEntity: "Appareil & Identifiant",
    colCurrentName: "Nom actuel",
    colProposedName: "Nom proposé",
    colStatus: "Statut",
    defaultBadge: "défaut intégration",
    unnamed: "Sans nom",
    standaloneDevice: "Entité autonome",
    disableBadge: "désactivation proposée",
    disabledBadge: "désactivée",
    resetOverride: "Réinitialiser la modification",
    emptyState: "Aucune entité correspondante trouvée avec les filtres actuels.",
    loading: "Chargement de la prévisualisation…",
    orphanWarning: "Attention : sauvegardes orphelines détectées pour",
    appliedFeedback: "Renommage appliqué :",
    restoredFeedback: "Restauration effectuée :",
    entitiesUnit: "entité(s)",
    invalidConfig: "Configuration de la carte invalide.",
    errorNotLoaded: "L'intégration Friendly Namer n'est pas chargée.",
    errorEntityNotFound:
      "L'entité « {entity_id} » est introuvable dans le registre des entités Home Assistant.",
    cardPickerDescription:
      "Prévisualisez, personnalisez, appliquez et restaurez les noms conviviaux de vos entités.",
  },
  en: {
    defaultTitle: "Friendly Namer",
    subtitle: "Batch friendly-name preview and updates (entity IDs preserved)",
    total: "Total",
    pending: "Pending",
    backups: "Backups",
    searchPlaceholder: "Search by entity ID, device, profile, or label…",
    allStatuses: "All statuses",
    statusPending: "Pending",
    statusApplied: "Applied",
    statusCustomized: "Customized",
    allProfiles: "All profiles",
    profileZlinky: "LiXee ZLinky_TIC",
    profileSolaredge: "SolarEdge Modbus",
    profileZ2m: "Zigbee2MQTT multi-channel",
    profileCustom: "Custom rules",
    refresh: "Refresh",
    applySelected: "Apply selection",
    restoreOriginals: "Restore original names",
    selectAll: "Select all",
    selectEntity: "Select",
    colDeviceEntity: "Device & Entity ID",
    colCurrentName: "Current name",
    colProposedName: "Proposed name",
    colStatus: "Status",
    defaultBadge: "integration default",
    unnamed: "Unnamed",
    standaloneDevice: "Standalone entity",
    disableBadge: "propose disable",
    disabledBadge: "disabled",
    resetOverride: "Reset override",
    emptyState: "No matching entities found for the active filters.",
    loading: "Loading preview…",
    orphanWarning: "Warning: orphaned backups detected for",
    appliedFeedback: "Applied updates:",
    restoredFeedback: "Restored originals:",
    entitiesUnit: "entity/entities",
    invalidConfig: "Invalid card configuration.",
    errorNotLoaded: "Friendly Namer integration is not loaded.",
    errorEntityNotFound:
      "Entity '{entity_id}' was not found in the Home Assistant Entity Registry.",
    cardPickerDescription:
      "Preview, customize, apply, and restore Home Assistant entity friendly names.",
  },
};

const STATUS_I18N_KEY = {
  pending: "statusPending",
  applied: "statusApplied",
  customized: "statusCustomized",
};

const PROFILE_I18N_KEY = {
  lixee_zlinky_tic: "profileZlinky",
  solaredge_modbus: "profileSolaredge",
  zigbee2mqtt_generic: "profileZ2m",
  custom_rules: "profileCustom",
};

function detectBrowserLang() {
  const raw =
    (typeof document !== "undefined" && document.documentElement?.lang) ||
    (typeof navigator !== "undefined" && navigator.language) ||
    "en";
  return String(raw).toLowerCase().startsWith("fr") ? "fr" : "en";
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

class FriendlyNamerCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._config = {};
    this._items = [];
    this._backupCount = 0;
    this._orphanedBackups = [];
    this._serverLanguage = null;
    this._selectedIds = new Set();
    this._overrides = new Map();
    this._searchQuery = "";
    this._statusFilter = "all";
    this._profileFilter = "all";
    this._loading = false;
    this._busy = false;
    this._errorMessage = "";
    this._feedbackMessage = "";
    this._initialized = false;
  }

  static getStubConfig() {
    return { title: "Friendly Namer" };
  }

  setConfig(config) {
    if (!config) {
      throw new Error(this._t("invalidConfig"));
    }
    this._config = config;
    this._render();
  }

  set hass(hass) {
    const prevLang = this._activeLang();
    const firstBind = !this._hass && Boolean(hass);
    this._hass = hass;
    const nextLang = this._activeLang();

    if (firstBind && !this._initialized) {
      this._initialized = true;
      this._fetchPreview(true);
    } else if (prevLang !== nextLang) {
      this._render();
    }
  }

  getCardSize() {
    return 7;
  }

  _activeLang() {
    const candidate =
      this._config?.language ||
      this._hass?.locale?.language ||
      this._hass?.language ||
      this._serverLanguage ||
      detectBrowserLang();
    return String(candidate).toLowerCase().startsWith("fr") ? "fr" : "en";
  }

  _t(key) {
    const lang = this._activeLang();
    return CARD_I18N[lang][key] || CARD_I18N.en[key] || key;
  }

  _statusLabel(status) {
    const key = STATUS_I18N_KEY[status];
    return key ? this._t(key) : String(status ?? "");
  }

  _profileLabel(profile) {
    const key = PROFILE_I18N_KEY[profile];
    return key ? this._t(key) : String(profile ?? "");
  }

  _formatWsError(err) {
    if (err?.code === "not_loaded" || err?.translation_key === "integration_not_loaded") {
      return this._t("errorNotLoaded");
    }
    if (err?.translation_key === "entity_not_found") {
      const entityId = err?.translation_placeholders?.entity_id ?? "";
      return this._t("errorEntityNotFound").replace("{entity_id}", entityId);
    }
    return err?.message || String(err);
  }

  _filteredItems() {
    const query = this._searchQuery.trim().toLowerCase();
    return this._items.filter((item) => {
      if (this._statusFilter !== "all" && item.status !== this._statusFilter) {
        return false;
      }
      if (this._profileFilter !== "all" && item.profile !== this._profileFilter) {
        return false;
      }
      if (!query) {
        return true;
      }
      const haystack = [
        item.entity_id,
        item.device_name || "",
        item.current_name || "",
        item.default_name || "",
        this._overrides.get(item.entity_id) ?? item.proposed_name,
        this._statusLabel(item.status),
        this._profileLabel(item.profile),
      ]
        .join(" ")
        .toLowerCase();
      return haystack.includes(query);
    });
  }

  async _fetchPreview(autoSelectPending = false) {
    if (!this._hass || this._loading) {
      return;
    }
    this._loading = true;
    this._errorMessage = "";
    this._render();

    try {
      const payload = { type: "friendly_namer/preview" };
      if (this._config.profile) {
        payload.profile = this._config.profile;
      }
      const response = await this._hass.callWS(payload);
      this._items = Array.isArray(response.items) ? response.items : [];
      this._backupCount = Number(response.backup_count || 0);
      this._orphanedBackups = Array.isArray(response.orphaned_backups)
        ? response.orphaned_backups
        : [];
      if (response.config?.language) {
        this._serverLanguage = response.config.language;
      }

      const validIds = new Set(this._items.map((item) => item.entity_id));
      for (const existingId of Array.from(this._selectedIds)) {
        if (!validIds.has(existingId)) {
          this._selectedIds.delete(existingId);
        }
      }
      if (autoSelectPending) {
        this._selectedIds = new Set(
          this._items
            .filter((item) => item.status === "pending")
            .map((item) => item.entity_id)
        );
      }
    } catch (err) {
      this._errorMessage = this._formatWsError(err);
    } finally {
      this._loading = false;
      this._render();
    }
  }

  async _handleApply() {
    if (!this._hass || this._busy || this._selectedIds.size === 0) {
      return;
    }
    this._busy = true;
    this._errorMessage = "";
    this._feedbackMessage = "";
    this._render();

    try {
      const entityIds = Array.from(this._selectedIds);
      const overrides = {};
      const byId = new Map(this._items.map((item) => [item.entity_id, item]));
      for (const entityId of entityIds) {
        if (this._overrides.has(entityId)) {
          const edited = this._overrides.get(entityId).trim();
          const item = byId.get(entityId);
          if (edited && (!item || edited !== item.proposed_name)) {
            overrides[entityId] = edited;
          }
        }
      }
      const payload = {
        type: "friendly_namer/apply",
        entity_ids: entityIds,
      };
      if (Object.keys(overrides).length > 0) {
        payload.overrides = overrides;
      }
      if (this._config.profile) {
        payload.profile = this._config.profile;
      }
      const result = await this._hass.callWS(payload);
      const updatedCount = Array.isArray(result.updated) ? result.updated.length : 0;
      this._feedbackMessage = `${this._t("appliedFeedback")} ${updatedCount} ${this._t("entitiesUnit")}`;
      await this._fetchPreview(true);
    } catch (err) {
      this._errorMessage = this._formatWsError(err);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  async _handleRestore() {
    if (!this._hass || this._busy || this._backupCount === 0) {
      return;
    }
    this._busy = true;
    this._errorMessage = "";
    this._feedbackMessage = "";
    this._render();

    try {
      const backedUpSelected = this._items
        .filter((item) => item.has_backup && this._selectedIds.has(item.entity_id))
        .map((item) => item.entity_id);

      const payload = { type: "friendly_namer/restore" };
      if (backedUpSelected.length > 0) {
        payload.entity_ids = backedUpSelected;
      }
      const result = await this._hass.callWS(payload);
      const restoredCount = Array.isArray(result.restored) ? result.restored.length : 0;
      for (const restoredId of result.restored || []) {
        this._overrides.delete(restoredId);
      }
      this._feedbackMessage = `${this._t("restoredFeedback")} ${restoredCount} ${this._t("entitiesUnit")}`;
      await this._fetchPreview(true);
    } catch (err) {
      this._errorMessage = this._formatWsError(err);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  _bindEvents() {
    const root = this.shadowRoot;
    if (!root) {
      return;
    }

    const searchInput = root.querySelector("#fn-search");
    if (searchInput) {
      searchInput.addEventListener("input", (event) => {
        this._searchQuery = event.target.value;
        const cursorPos = event.target.selectionStart;
        this._render();
        const nextSearch = this.shadowRoot.querySelector("#fn-search");
        if (nextSearch) {
          nextSearch.focus();
          nextSearch.setSelectionRange(cursorPos, cursorPos);
        }
      });
    }

    const statusSelect = root.querySelector("#fn-status-filter");
    if (statusSelect) {
      statusSelect.addEventListener("change", (event) => {
        this._statusFilter = event.target.value;
        this._render();
      });
    }

    const profileSelect = root.querySelector("#fn-profile-filter");
    if (profileSelect) {
      profileSelect.addEventListener("change", (event) => {
        this._profileFilter = event.target.value;
        this._render();
      });
    }

    const toggleAll = root.querySelector("#fn-select-all");
    if (toggleAll) {
      toggleAll.addEventListener("change", (event) => {
        const visible = this._filteredItems();
        if (event.target.checked) {
          for (const item of visible) {
            this._selectedIds.add(item.entity_id);
          }
        } else {
          for (const item of visible) {
            this._selectedIds.delete(item.entity_id);
          }
        }
        this._render();
      });
    }

    for (const checkbox of root.querySelectorAll(".fn-row-check")) {
      checkbox.addEventListener("change", (event) => {
        const entityId = event.target.dataset.entityId;
        if (event.target.checked) {
          this._selectedIds.add(entityId);
        } else {
          this._selectedIds.delete(entityId);
        }
        this._render();
      });
    }

    for (const input of root.querySelectorAll(".fn-proposed-input")) {
      input.addEventListener("change", (event) => {
        const entityId = event.target.dataset.entityId;
        const proposedDefault = event.target.dataset.defaultProposed;
        const nextVal = event.target.value.trim();
        if (!nextVal || nextVal === proposedDefault) {
          this._overrides.delete(entityId);
        } else {
          this._overrides.set(entityId, nextVal);
          this._selectedIds.add(entityId);
        }
        this._render();
      });
    }

    for (const resetBtn of root.querySelectorAll(".fn-reset-override")) {
      resetBtn.addEventListener("click", (event) => {
        const entityId = event.currentTarget.dataset.entityId;
        this._overrides.delete(entityId);
        this._render();
      });
    }

    const refreshBtn = root.querySelector("#fn-refresh-btn");
    if (refreshBtn) {
      refreshBtn.addEventListener("click", () => this._fetchPreview(false));
    }

    const applyBtn = root.querySelector("#fn-apply-btn");
    if (applyBtn) {
      applyBtn.addEventListener("click", () => this._handleApply());
    }

    const restoreBtn = root.querySelector("#fn-restore-btn");
    if (restoreBtn) {
      restoreBtn.addEventListener("click", () => this._handleRestore());
    }
  }

  _render() {
    if (!this.shadowRoot) {
      return;
    }

    const title = this._config.title || this._t("defaultTitle");
    const visibleItems = this._filteredItems();
    const pendingCount = this._items.filter((item) => item.status === "pending").length;
    const allVisibleSelected =
      visibleItems.length > 0 &&
      visibleItems.every((item) => this._selectedIds.has(item.entity_id));

    const rowsHtml = visibleItems
      .map((item) => {
        const checked = this._selectedIds.has(item.entity_id) ? "checked" : "";
        const hasCustomOverride = this._overrides.has(item.entity_id);
        const proposedValue = hasCustomOverride
          ? this._overrides.get(item.entity_id)
          : item.proposed_name;
        const currentLabel =
          item.current_name !== null && item.current_name !== undefined
            ? escapeHtml(item.current_name)
            : escapeHtml(item.default_name || this._t("unnamed"));
        const isIntegrationDefault =
          item.current_name === null || item.current_name === undefined;

        return `
          <tr>
            <td class="col-check">
              <input
                type="checkbox"
                class="fn-row-check"
                data-entity-id="${escapeHtml(item.entity_id)}"
                aria-label="${escapeHtml(`${this._t("selectEntity")} ${item.entity_id}`)}"
                ${checked}
              />
            </td>
            <td class="col-entity">
              <div class="device-title">
                <span>${escapeHtml(item.device_name || this._t("standaloneDevice"))}</span>
                <span class="meta-pill">${escapeHtml(this._profileLabel(item.profile))}</span>
              </div>
              <code class="entity-code">${escapeHtml(item.entity_id)}</code>
            </td>
            <td class="col-current">
              <span>${currentLabel}</span>
              ${
                isIntegrationDefault
                  ? `<span class="meta-pill">${escapeHtml(this._t("defaultBadge"))}</span>`
                  : ""
              }
              ${
                item.currently_disabled
                  ? `<span class="meta-pill warn">${escapeHtml(this._t("disabledBadge"))}</span>`
                  : ""
              }
            </td>
            <td class="col-proposed">
              <div class="proposed-wrap">
                <input
                  type="text"
                  class="fn-proposed-input"
                  data-entity-id="${escapeHtml(item.entity_id)}"
                  data-default-proposed="${escapeHtml(item.proposed_name)}"
                  value="${escapeHtml(proposedValue)}"
                />
                ${
                  hasCustomOverride
                    ? `<button class="fn-reset-override" data-entity-id="${escapeHtml(
                        item.entity_id
                      )}" title="${escapeHtml(this._t("resetOverride"))}" aria-label="${escapeHtml(
                        this._t("resetOverride")
                      )}">↺</button>`
                    : ""
                }
              </div>
              ${
                item.proposed_disable
                  ? `<div class="sub-badge">${escapeHtml(this._t("disableBadge"))}</div>`
                  : ""
              }
            </td>
            <td class="col-status">
              <span class="status-badge status-${escapeHtml(item.status)}">
                ${escapeHtml(this._statusLabel(item.status))}
              </span>
            </td>
          </tr>
        `;
      })
      .join("");

    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
        }
        ha-card {
          background: var(--ha-card-background, var(--card-background-color, #fff));
          color: var(--primary-text-color);
          border-radius: var(--ha-card-border-radius, 12px);
          border: 1px solid var(--ha-card-border-color, var(--divider-color, #e0e0e0));
          padding: 16px;
          box-sizing: border-box;
        }
        .header-row {
          display: flex;
          flex-wrap: wrap;
          justify-content: space-between;
          align-items: flex-start;
          gap: 12px;
          margin-bottom: 14px;
        }
        .card-title {
          margin: 0;
          font-size: 1.25rem;
          font-weight: 600;
          color: var(--primary-text-color);
        }
        .card-subtitle {
          margin: 4px 0 0;
          font-size: 0.85rem;
          color: var(--secondary-text-color);
        }
        .counters {
          display: flex;
          gap: 8px;
          flex-wrap: wrap;
        }
        .counter-chip {
          background: var(--secondary-background-color);
          border: 1px solid var(--divider-color);
          border-radius: 999px;
          padding: 4px 12px;
          font-size: 0.82rem;
          color: var(--primary-text-color);
        }
        .counter-chip strong {
          color: var(--primary-color);
          margin-left: 4px;
        }
        .banner {
          border-radius: 8px;
          padding: 8px 12px;
          margin-bottom: 12px;
          font-size: 0.85rem;
          border: 1px solid var(--divider-color);
          background: var(--secondary-background-color);
        }
        .banner.error {
          border-color: var(--error-color, #db4437);
          color: var(--error-color, #db4437);
        }
        .banner.warn {
          border-color: var(--warning-color, #ffa600);
        }
        .banner.ok {
          border-color: var(--success-color, #43a047);
        }
        .toolbar {
          display: flex;
          flex-wrap: wrap;
          gap: 8px;
          margin-bottom: 12px;
        }
        .toolbar input[type="search"],
        .toolbar select,
        .fn-proposed-input {
          background: var(--card-background-color);
          color: var(--primary-text-color);
          border: 1px solid var(--divider-color);
          border-radius: 6px;
          padding: 6px 10px;
          font-size: 0.88rem;
          font-family: inherit;
        }
        .toolbar input[type="search"] {
          flex: 1 1 220px;
        }
        .actions {
          display: flex;
          flex-wrap: wrap;
          gap: 8px;
          margin-bottom: 14px;
        }
        button {
          cursor: pointer;
          border-radius: 6px;
          border: 1px solid var(--divider-color);
          padding: 7px 14px;
          font-size: 0.86rem;
          font-weight: 500;
          background: var(--secondary-background-color);
          color: var(--primary-text-color);
        }
        button.primary {
          background: var(--primary-color);
          border-color: var(--primary-color);
          color: var(--text-primary-color, #fff);
        }
        button:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }
        .table-wrap {
          overflow-x: auto;
          border: 1px solid var(--divider-color);
          border-radius: 8px;
        }
        table {
          width: 100%;
          border-collapse: collapse;
          font-size: 0.87rem;
        }
        th,
        td {
          padding: 9px 10px;
          border-bottom: 1px solid var(--divider-color);
          text-align: left;
          vertical-align: middle;
        }
        th {
          background: var(--secondary-background-color);
          color: var(--secondary-text-color);
          font-weight: 600;
          font-size: 0.8rem;
          text-transform: uppercase;
        }
        tr:last-child td {
          border-bottom: none;
        }
        .col-check {
          width: 32px;
          text-align: center;
        }
        .device-title {
          display: flex;
          align-items: center;
          flex-wrap: wrap;
          gap: 4px;
          font-weight: 500;
          margin-bottom: 3px;
        }
        .entity-code {
          font-size: 0.78rem;
          color: var(--secondary-text-color);
          background: var(--secondary-background-color);
          padding: 1px 5px;
          border-radius: 4px;
        }
        .meta-pill {
          display: inline-block;
          margin-left: 4px;
          padding: 1px 7px;
          border-radius: 999px;
          font-size: 0.73rem;
          font-weight: 400;
          background: var(--secondary-background-color);
          color: var(--secondary-text-color);
          border: 1px solid var(--divider-color);
        }
        .meta-pill.warn,
        .sub-badge {
          color: var(--warning-color, #ffa600);
          font-size: 0.75rem;
          margin-top: 3px;
        }
        .proposed-wrap {
          display: flex;
          align-items: center;
          gap: 6px;
        }
        .fn-proposed-input {
          width: 100%;
          min-width: 180px;
          box-sizing: border-box;
        }
        .fn-reset-override {
          padding: 4px 8px;
          font-size: 0.8rem;
        }
        .status-badge {
          display: inline-block;
          padding: 2px 9px;
          border-radius: 999px;
          font-size: 0.76rem;
          font-weight: 600;
          white-space: nowrap;
          border: 1px solid var(--divider-color);
        }
        .status-pending {
          color: var(--warning-color, #ffa600);
          border-color: var(--warning-color, #ffa600);
        }
        .status-applied {
          color: var(--success-color, #43a047);
          border-color: var(--success-color, #43a047);
        }
        .status-customized {
          color: var(--info-color, var(--primary-color));
          border-color: var(--info-color, var(--primary-color));
        }
        .empty-state {
          padding: 24px;
          text-align: center;
          color: var(--secondary-text-color);
        }
      </style>
      <ha-card>
        <div class="header-row">
          <div>
            <h2 class="card-title">${escapeHtml(title)}</h2>
            <p class="card-subtitle">${escapeHtml(this._t("subtitle"))}</p>
          </div>
          <div class="counters">
            <span class="counter-chip">
              ${escapeHtml(this._t("total"))}<strong>${this._items.length}</strong>
            </span>
            <span class="counter-chip">
              ${escapeHtml(this._t("pending"))}<strong>${pendingCount}</strong>
            </span>
            <span class="counter-chip">
              ${escapeHtml(this._t("backups"))}<strong>${this._backupCount}</strong>
            </span>
          </div>
        </div>

        ${
          this._errorMessage
            ? `<div class="banner error">${escapeHtml(this._errorMessage)}</div>`
            : ""
        }
        ${
          this._feedbackMessage
            ? `<div class="banner ok">${escapeHtml(this._feedbackMessage)}</div>`
            : ""
        }
        ${
          this._orphanedBackups.length > 0
            ? `<div class="banner warn">${escapeHtml(this._t("orphanWarning"))} : ${escapeHtml(
                this._orphanedBackups.join(", ")
              )}</div>`
            : ""
        }

        <div class="toolbar">
          <input
            id="fn-search"
            type="search"
            placeholder="${escapeHtml(this._t("searchPlaceholder"))}"
            value="${escapeHtml(this._searchQuery)}"
          />
          <select id="fn-status-filter">
            <option value="all" ${this._statusFilter === "all" ? "selected" : ""}>
              ${escapeHtml(this._t("allStatuses"))}
            </option>
            <option value="pending" ${this._statusFilter === "pending" ? "selected" : ""}>
              ${escapeHtml(this._t("statusPending"))}
            </option>
            <option value="applied" ${this._statusFilter === "applied" ? "selected" : ""}>
              ${escapeHtml(this._t("statusApplied"))}
            </option>
            <option value="customized" ${this._statusFilter === "customized" ? "selected" : ""}>
              ${escapeHtml(this._t("statusCustomized"))}
            </option>
          </select>
          <select id="fn-profile-filter">
            <option value="all" ${this._profileFilter === "all" ? "selected" : ""}>
              ${escapeHtml(this._t("allProfiles"))}
            </option>
            <option
              value="lixee_zlinky_tic"
              ${this._profileFilter === "lixee_zlinky_tic" ? "selected" : ""}
            >
              ${escapeHtml(this._t("profileZlinky"))}
            </option>
            <option
              value="solaredge_modbus"
              ${this._profileFilter === "solaredge_modbus" ? "selected" : ""}
            >
              ${escapeHtml(this._t("profileSolaredge"))}
            </option>
            <option
              value="zigbee2mqtt_generic"
              ${this._profileFilter === "zigbee2mqtt_generic" ? "selected" : ""}
            >
              ${escapeHtml(this._t("profileZ2m"))}
            </option>
            <option
              value="custom_rules"
              ${this._profileFilter === "custom_rules" ? "selected" : ""}
            >
              ${escapeHtml(this._t("profileCustom"))}
            </option>
          </select>
        </div>

        <div class="actions">
          <button id="fn-refresh-btn" ${this._loading || this._busy ? "disabled" : ""}>
            ${escapeHtml(this._t("refresh"))}
          </button>
          <button
            id="fn-apply-btn"
            class="primary"
            ${this._loading || this._busy || this._selectedIds.size === 0 ? "disabled" : ""}
          >
            ${escapeHtml(this._t("applySelected"))} (${this._selectedIds.size})
          </button>
          <button
            id="fn-restore-btn"
            ${this._loading || this._busy || this._backupCount === 0 ? "disabled" : ""}
          >
            ${escapeHtml(this._t("restoreOriginals"))}
          </button>
        </div>

        <div class="table-wrap">
          ${
            this._loading
              ? `<div class="empty-state">${escapeHtml(this._t("loading"))}</div>`
              : visibleItems.length === 0
                ? `<div class="empty-state">${escapeHtml(this._t("emptyState"))}</div>`
                : `
                  <table>
                    <thead>
                      <tr>
                        <th class="col-check">
                          <input
                            id="fn-select-all"
                            type="checkbox"
                            title="${escapeHtml(this._t("selectAll"))}"
                            aria-label="${escapeHtml(this._t("selectAll"))}"
                            ${allVisibleSelected ? "checked" : ""}
                          />
                        </th>
                        <th>${escapeHtml(this._t("colDeviceEntity"))}</th>
                        <th>${escapeHtml(this._t("colCurrentName"))}</th>
                        <th>${escapeHtml(this._t("colProposedName"))}</th>
                        <th>${escapeHtml(this._t("colStatus"))}</th>
                      </tr>
                    </thead>
                    <tbody>
                      ${rowsHtml}
                    </tbody>
                  </table>
                `
          }
        </div>
      </ha-card>
    `;

    this._bindEvents();
  }
}

if (!customElements.get("friendly-namer-card")) {
  customElements.define("friendly-namer-card", FriendlyNamerCard);
}

window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === "friendly-namer-card")) {
  const pickerLang = detectBrowserLang();
  window.customCards.push({
    type: "friendly-namer-card",
    name: CARD_I18N[pickerLang].defaultTitle,
    description: CARD_I18N[pickerLang].cardPickerDescription,
    preview: true,
  });
}
