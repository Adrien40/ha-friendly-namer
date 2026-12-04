/**
 * Friendly Namer Lovelace Card (`custom:friendly-namer-card`)
 * Native Web Component + Visual UI Editor using Home Assistant CSS theme variables,
 * `<ha-icon>` Material Design Icons, expressive emojis, 24-column default grid, and WebSocket API.
 */

const CARD_VERSION = "0.1.0";

const CARD_I18N = {
  fr: {
    defaultTitle: "Friendly Namer",
    subtitle: "Prévisualisation et renommage par lot (identifiants préservés)",
    total: "Total",
    pending: "En attente",
    applied: "Appliqué",
    backups: "Sauvegardes",
    searchPlaceholder: "Rechercher par identifiant, appareil, profil ou libellé…",
    allStatuses: "Tous les statuts",
    statusPending: "En attente",
    statusApplied: "Appliqué",
    statusCustomized: "Personnalisé",
    allProfiles: "Tous les profils",
    useIntegrationProfile: "Profil de l'intégration (par défaut)",
    profileZlinky: "LiXee ZLinky TIC",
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
    orphanWarning: "Sauvegardes orphelines détectées pour",
    appliedFeedback: "Renommage appliqué :",
    restoredFeedback: "Restauration effectuée :",
    entitiesUnit: "entité(s)",
    invalidConfig: "Configuration de la carte invalide.",
    errorNotLoaded: "L'intégration Friendly Namer n'est pas chargée.",
    errorEntityNotFound:
      "L'entité « {entity_id} » est introuvable dans le registre des entités Home Assistant.",
    cardPickerDescription:
      "Prévisualisez, personnalisez, appliquez et restaurez les noms conviviaux de vos entités.",
    editorSectionGeneral: "Affichage général",
    editorTitleLabel: "Titre de la carte",
    editorShowSubtitle: "Afficher le sous-titre explicatif",
    editorCompactMode: "Mode condensé (lignes plus compactes)",
    editorSectionBehavior: "Filtres & nommage de la carte",
    editorProfileLabel: "Profil forcé sur cette carte",
    editorDefaultStatusLabel: "Filtre de statut à l'ouverture",
    editorPrefixLabel: "Préfixe optionnel des noms proposés",
    editorPrefixPlaceholder: "Ex. : ZLinky TIC ou {device} -",
    editorPrefixHint:
      "Laissez vide pour utiliser le réglage de l'intégration. Utilisez {device} pour insérer le nom de l'appareil.",
  },
  en: {
    defaultTitle: "Friendly Namer",
    subtitle: "Batch friendly-name preview and updates (entity IDs preserved)",
    total: "Total",
    pending: "Pending",
    applied: "Applied",
    backups: "Backups",
    searchPlaceholder: "Search by entity ID, device, profile, or label…",
    allStatuses: "All statuses",
    statusPending: "Pending",
    statusApplied: "Applied",
    statusCustomized: "Customized",
    allProfiles: "All profiles",
    useIntegrationProfile: "Integration default profile",
    profileZlinky: "LiXee ZLinky TIC",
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
    orphanWarning: "Orphaned backups detected for",
    appliedFeedback: "Applied updates:",
    restoredFeedback: "Restored originals:",
    entitiesUnit: "entity/entities",
    invalidConfig: "Invalid card configuration.",
    errorNotLoaded: "Friendly Namer integration is not loaded.",
    errorEntityNotFound:
      "Entity '{entity_id}' was not found in the Home Assistant Entity Registry.",
    cardPickerDescription:
      "Preview, customize, apply, and restore Home Assistant entity friendly names.",
    editorSectionGeneral: "General appearance",
    editorTitleLabel: "Card title",
    editorShowSubtitle: "Show explanatory subtitle",
    editorCompactMode: "Compact table rows",
    editorSectionBehavior: "Card filters & naming",
    editorProfileLabel: "Profile override on this card",
    editorDefaultStatusLabel: "Initial status filter",
    editorPrefixLabel: "Optional proposed name prefix",
    editorPrefixPlaceholder: "e.g. ZLinky TIC or {device} -",
    editorPrefixHint:
      "Leave empty to inherit the integration setting. Use {device} to insert the device name.",
  },
};

const STATUS_META = {
  pending: { key: "statusPending", emoji: "⏳", icon: "mdi:clock-fast" },
  applied: { key: "statusApplied", emoji: "✅", icon: "mdi:check-decagram" },
  customized: { key: "statusCustomized", emoji: "✏️", icon: "mdi:pencil-circle-outline" },
};

const PROFILE_META = {
  lixee_zlinky_tic: { key: "profileZlinky", emoji: "⚡", icon: "mdi:meter-electric-outline" },
  solaredge_modbus: { key: "profileSolaredge", emoji: "☀️", icon: "mdi:solar-power-variant-outline" },
  zigbee2mqtt_generic: { key: "profileZ2m", emoji: "🔌", icon: "mdi:zigbee" },
  custom_rules: { key: "profileCustom", emoji: "🧩", icon: "mdi:regex" },
};

function detectBrowserLang() {
  const raw =
    (typeof document !== "undefined" && document.documentElement?.lang) ||
    (typeof navigator !== "undefined" && navigator.language) ||
    "en";
  return String(raw).toLowerCase().startsWith("fr") ? "fr" : "en";
}

function resolveLang(hass, config, serverLang = null) {
  const candidate =
    config?.language ||
    hass?.locale?.language ||
    hass?.language ||
    serverLang ||
    detectBrowserLang();
  return String(candidate).toLowerCase().startsWith("fr") ? "fr" : "en";
}

function translate(lang, key) {
  return CARD_I18N[lang]?.[key] || CARD_I18N.en[key] || key;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

/**
 * Visual UI Editor (`friendly-namer-card-editor`) for Home Assistant dashboard editor.
 */
class FriendlyNamerCardEditor extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._config = {};
  }

  setConfig(config) {
    this._config = { ...(config || {}) };
    this._render();
  }

  set hass(hass) {
    const prevLang = resolveLang(this._hass, this._config);
    this._hass = hass;
    const nextLang = resolveLang(this._hass, this._config);
    if (!this.shadowRoot?.innerHTML || prevLang !== nextLang) {
      this._render();
    }
  }

  _t(key) {
    return translate(resolveLang(this._hass, this._config), key);
  }

  _emitConfig(mutator) {
    const next = { ...this._config };
    mutator(next);
    this._config = next;
    this.dispatchEvent(
      new CustomEvent("config-changed", {
        detail: { config: next },
        bubbles: true,
        composed: true,
      })
    );
  }

  _bindEvents() {
    const root = this.shadowRoot;
    if (!root) {
      return;
    }

    const titleInput = root.querySelector("#ed-title");
    if (titleInput) {
      titleInput.addEventListener("input", (event) => {
        const val = event.target.value;
        this._emitConfig((cfg) => {
          if (val.trim()) {
            cfg.title = val;
          } else {
            delete cfg.title;
          }
        });
      });
    }

    const showSubtitle = root.querySelector("#ed-show-subtitle");
    if (showSubtitle) {
      showSubtitle.addEventListener("change", (event) => {
        this._emitConfig((cfg) => {
          cfg.show_subtitle = Boolean(event.target.checked);
        });
      });
    }

    const compactToggle = root.querySelector("#ed-compact");
    if (compactToggle) {
      compactToggle.addEventListener("change", (event) => {
        this._emitConfig((cfg) => {
          cfg.compact = Boolean(event.target.checked);
        });
      });
    }

    const profileSelect = root.querySelector("#ed-profile");
    if (profileSelect) {
      profileSelect.addEventListener("change", (event) => {
        const val = event.target.value;
        this._emitConfig((cfg) => {
          if (val) {
            cfg.profile = val;
          } else {
            delete cfg.profile;
          }
        });
      });
    }

    const statusSelect = root.querySelector("#ed-default-status");
    if (statusSelect) {
      statusSelect.addEventListener("change", (event) => {
        const val = event.target.value;
        this._emitConfig((cfg) => {
          cfg.default_status = val || "all";
        });
      });
    }

    const prefixInput = root.querySelector("#ed-prefix");
    if (prefixInput) {
      prefixInput.addEventListener("change", (event) => {
        const val = event.target.value.trim();
        this._emitConfig((cfg) => {
          if (val) {
            cfg.name_prefix = val;
          } else {
            delete cfg.name_prefix;
          }
        });
      });
    }
  }

  _render() {
    if (!this.shadowRoot) {
      return;
    }
    const title = this._config.title ?? "";
    const showSubtitle = this._config.show_subtitle !== false;
    const compact = Boolean(this._config.compact);
    const profile = this._config.profile ?? "";
    const defaultStatus = this._config.default_status ?? "all";
    const namePrefix = this._config.name_prefix ?? "";

    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          color: var(--primary-text-color);
        }
        .editor-grid {
          display: flex;
          flex-direction: column;
          gap: 16px;
          padding: 8px 0;
        }
        .section-card {
          background: var(--secondary-background-color);
          border: 1px solid var(--divider-color);
          border-radius: 12px;
          padding: 14px 16px;
          display: flex;
          flex-direction: column;
          gap: 12px;
        }
        .section-title {
          display: flex;
          align-items: center;
          gap: 8px;
          font-weight: 600;
          font-size: 0.95rem;
          color: var(--primary-color);
        }
        .field {
          display: flex;
          flex-direction: column;
          gap: 5px;
        }
        .field label {
          font-size: 0.85rem;
          font-weight: 500;
          color: var(--primary-text-color);
        }
        .field input[type="text"],
        .field select {
          background: var(--card-background-color, #fff);
          color: var(--primary-text-color);
          border: 1px solid var(--divider-color);
          border-radius: 8px;
          padding: 8px 11px;
          font-size: 0.9rem;
          font-family: inherit;
        }
        .toggle-row {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          font-size: 0.88rem;
        }
        .hint {
          font-size: 0.78rem;
          color: var(--secondary-text-color);
          line-height: 1.35;
        }
        .editor-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 4px 2px 8px;
          border-bottom: 1px solid var(--divider-color);
        }
        .editor-header-title {
          font-weight: 700;
          font-size: 1rem;
        }
        .editor-version-badge {
          font-size: 0.75rem;
          font-weight: 600;
          padding: 2px 8px;
          border-radius: 999px;
          background: var(--secondary-background-color);
          color: var(--secondary-text-color);
          border: 1px solid var(--divider-color);
        }
        .card-version {
          text-align: right;
          font-size: 0.75em;
          color: var(--secondary-text-color);
          margin-top: 8px;
        }
      </style>
      <div class="editor-grid">
        <div class="editor-header">
          <span class="editor-header-title">${escapeHtml(this._t("defaultTitle"))}</span>
          <span class="editor-version-badge">v${CARD_VERSION}</span>
        </div>
        <div class="section-card">
          <div class="section-title">
            <ha-icon icon="mdi:palette-outline"></ha-icon>
            <span>🎨 ${escapeHtml(this._t("editorSectionGeneral"))}</span>
          </div>
          <div class="field">
            <label for="ed-title">${escapeHtml(this._t("editorTitleLabel"))}</label>
            <input
              id="ed-title"
              type="text"
              placeholder="${escapeHtml(this._t("defaultTitle"))}"
              value="${escapeHtml(title)}"
            />
          </div>
          <label class="toggle-row" for="ed-show-subtitle">
            <span>💬 ${escapeHtml(this._t("editorShowSubtitle"))}</span>
            <input id="ed-show-subtitle" type="checkbox" ${showSubtitle ? "checked" : ""} />
          </label>
          <label class="toggle-row" for="ed-compact">
            <span>📐 ${escapeHtml(this._t("editorCompactMode"))}</span>
            <input id="ed-compact" type="checkbox" ${compact ? "checked" : ""} />
          </label>
        </div>

        <div class="section-card">
          <div class="section-title">
            <ha-icon icon="mdi:tune-variant"></ha-icon>
            <span>⚙️ ${escapeHtml(this._t("editorSectionBehavior"))}</span>
          </div>
          <div class="field">
            <label for="ed-profile">${escapeHtml(this._t("editorProfileLabel"))}</label>
            <select id="ed-profile">
              <option value="" ${profile === "" ? "selected" : ""}>
                ${escapeHtml(this._t("useIntegrationProfile"))}
              </option>
              <option value="all" ${profile === "all" ? "selected" : ""}>
                ✨ ${escapeHtml(this._t("allProfiles"))}
              </option>
              <option value="lixee_zlinky_tic" ${profile === "lixee_zlinky_tic" ? "selected" : ""}>
                ⚡ ${escapeHtml(this._t("profileZlinky"))}
              </option>
              <option value="solaredge_modbus" ${profile === "solaredge_modbus" ? "selected" : ""}>
                ☀️ ${escapeHtml(this._t("profileSolaredge"))}
              </option>
              <option
                value="zigbee2mqtt_generic"
                ${profile === "zigbee2mqtt_generic" ? "selected" : ""}
              >
                🔌 ${escapeHtml(this._t("profileZ2m"))}
              </option>
              <option value="custom_rules" ${profile === "custom_rules" ? "selected" : ""}>
                🧩 ${escapeHtml(this._t("profileCustom"))}
              </option>
            </select>
          </div>

          <div class="field">
            <label for="ed-default-status">${escapeHtml(this._t("editorDefaultStatusLabel"))}</label>
            <select id="ed-default-status">
              <option value="all" ${defaultStatus === "all" ? "selected" : ""}>
                ${escapeHtml(this._t("allStatuses"))}
              </option>
              <option value="pending" ${defaultStatus === "pending" ? "selected" : ""}>
                ⏳ ${escapeHtml(this._t("statusPending"))}
              </option>
              <option value="applied" ${defaultStatus === "applied" ? "selected" : ""}>
                ✅ ${escapeHtml(this._t("statusApplied"))}
              </option>
              <option value="customized" ${defaultStatus === "customized" ? "selected" : ""}>
                ✏️ ${escapeHtml(this._t("statusCustomized"))}
              </option>
            </select>
          </div>

          <div class="field">
            <label for="ed-prefix">🏷️ ${escapeHtml(this._t("editorPrefixLabel"))}</label>
            <input
              id="ed-prefix"
              type="text"
              placeholder="${escapeHtml(this._t("editorPrefixPlaceholder"))}"
              value="${escapeHtml(namePrefix)}"
            />
            <span class="hint">${escapeHtml(this._t("editorPrefixHint"))}</span>
          </div>
        </div>
        <div class="card-version">Friendly Namer v${CARD_VERSION}</div>
      </div>
    `;

    this._bindEvents();
  }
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

  static getConfigElement() {
    return document.createElement("friendly-namer-card-editor");
  }

  static getStubConfig() {
    return {
      title: "Friendly Namer",
      show_subtitle: true,
      grid_options: {
        columns: 24,
      },
    };
  }

  getGridOptions() {
    return {
      columns: 24,
      min_columns: 12,
      rows: "auto",
    };
  }

  getCardSize() {
    return 8;
  }

  setConfig(config) {
    if (!config) {
      throw new Error(this._t("invalidConfig"));
    }
    const prevProfile = this._config?.profile;
    const prevPrefix = this._config?.name_prefix;
    this._config = config;
    if (
      config.default_status &&
      ["all", "pending", "applied", "customized"].includes(config.default_status) &&
      !this._initialized
    ) {
      this._statusFilter = config.default_status;
    }
    if (
      this._initialized &&
      this._hass &&
      (prevProfile !== config.profile || prevPrefix !== config.name_prefix)
    ) {
      this._fetchPreview(false);
      return;
    }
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

  _activeLang() {
    return resolveLang(this._hass, this._config, this._serverLanguage);
  }

  _t(key) {
    return translate(this._activeLang(), key);
  }

  _statusLabel(status) {
    const meta = STATUS_META[status];
    return meta ? this._t(meta.key) : String(status ?? "");
  }

  _statusEmoji(status) {
    return STATUS_META[status]?.emoji || "•";
  }

  _profileLabel(profile) {
    const meta = PROFILE_META[profile];
    return meta ? this._t(meta.key) : String(profile ?? "");
  }

  _profileEmoji(profile) {
    return PROFILE_META[profile]?.emoji || "🏷️";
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
      if (typeof this._config.name_prefix === "string" && this._config.name_prefix.trim()) {
        payload.name_prefix = this._config.name_prefix.trim();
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
      if (typeof this._config.name_prefix === "string" && this._config.name_prefix.trim()) {
        payload.name_prefix = this._config.name_prefix.trim();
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
    const showSubtitle = this._config.show_subtitle !== false;
    const compactClass = this._config.compact ? "compact" : "";
    const visibleItems = this._filteredItems();
    const pendingCount = this._items.filter((item) => item.status === "pending").length;
    const appliedCount = this._items.filter((item) => item.status !== "pending").length;
    const allVisibleSelected =
      visibleItems.length > 0 &&
      visibleItems.every((item) => this._selectedIds.has(item.entity_id));

    const rowsHtml = visibleItems
      .map((item) => {
        const isSelected = this._selectedIds.has(item.entity_id);
        const checked = isSelected ? "checked" : "";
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
          <tr class="${isSelected ? "row-selected" : ""}">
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
                <span class="profile-pill profile-${escapeHtml(item.profile)}">
                  ${escapeHtml(this._profileEmoji(item.profile))}
                  ${escapeHtml(this._profileLabel(item.profile))}
                </span>
              </div>
              <code class="entity-code">${escapeHtml(item.entity_id)}</code>
            </td>
            <td class="col-current">
              <span class="current-text">${currentLabel}</span>
              ${
                isIntegrationDefault
                  ? `<span class="meta-pill">${escapeHtml(this._t("defaultBadge"))}</span>`
                  : ""
              }
              ${
                item.currently_disabled
                  ? `<span class="meta-pill warn">🚫 ${escapeHtml(this._t("disabledBadge"))}</span>`
                  : ""
              }
            </td>
            <td class="col-proposed">
              <div class="proposed-wrap">
                <span class="arrow-glyph" aria-hidden="true">➜</span>
                <input
                  type="text"
                  class="fn-proposed-input ${hasCustomOverride ? "is-overridden" : ""}"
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
                  ? `<div class="sub-badge">💤 ${escapeHtml(this._t("disableBadge"))}</div>`
                  : ""
              }
            </td>
            <td class="col-status">
              <span class="status-badge status-${escapeHtml(item.status)}">
                <span>${escapeHtml(this._statusEmoji(item.status))}</span>
                <span>${escapeHtml(this._statusLabel(item.status))}</span>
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
          --fn-blue: #1e88e5;
          --fn-amber: #fb8c00;
          --fn-green: #43a047;
          --fn-purple: #8e24aa;
          --fn-teal: #00897b;
        }
        ha-card {
          background: var(--ha-card-background, var(--card-background-color, #fff));
          color: var(--primary-text-color);
          border-radius: var(--ha-card-border-radius, 16px);
          border: 1px solid var(--ha-card-border-color, var(--divider-color, #e0e0e0));
          padding: 20px;
          box-sizing: border-box;
        }
        .header-row {
          display: flex;
          flex-wrap: wrap;
          justify-content: space-between;
          align-items: center;
          gap: 16px;
          margin-bottom: 18px;
        }
        .brand-wrap {
          display: flex;
          align-items: center;
          gap: 12px;
        }
        .brand-icon {
          width: 46px;
          height: 46px;
          border-radius: 12px;
          background: linear-gradient(135deg, rgba(30, 136, 229, 0.22), rgba(16, 185, 129, 0.22));
          color: var(--primary-color, var(--fn-blue));
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
          overflow: hidden;
        }
        .brand-icon img {
          width: 100%;
          height: 100%;
          object-fit: contain;
          display: block;
        }
        .card-title {
          margin: 0;
          font-size: 1.3rem;
          font-weight: 700;
          color: var(--primary-text-color);
        }
        .card-subtitle {
          margin: 3px 0 0;
          font-size: 0.85rem;
          color: var(--secondary-text-color);
        }
        .kpi-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(135px, 1fr));
          gap: 10px;
          margin-bottom: 16px;
        }
        .kpi-tile {
          border-radius: 12px;
          padding: 10px 14px;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 10px;
          border: 1px solid transparent;
        }
        .kpi-tile .kpi-label {
          display: flex;
          align-items: center;
          gap: 6px;
          font-size: 0.82rem;
          font-weight: 600;
        }
        .kpi-tile strong {
          font-size: 1.25rem;
          font-weight: 700;
        }
        .kpi-total {
          background: rgba(30, 136, 229, 0.12);
          border-color: rgba(30, 136, 229, 0.28);
          color: var(--fn-blue);
        }
        .kpi-pending {
          background: rgba(251, 140, 0, 0.14);
          border-color: rgba(251, 140, 0, 0.32);
          color: var(--fn-amber);
        }
        .kpi-applied {
          background: rgba(67, 160, 71, 0.14);
          border-color: rgba(67, 160, 71, 0.32);
          color: var(--fn-green);
        }
        .kpi-backups {
          background: rgba(142, 36, 170, 0.13);
          border-color: rgba(142, 36, 170, 0.3);
          color: var(--fn-purple);
        }
        .banner {
          border-radius: 10px;
          padding: 10px 14px;
          margin-bottom: 14px;
          font-size: 0.87rem;
          font-weight: 500;
          display: flex;
          align-items: center;
          gap: 8px;
        }
        .banner.error {
          background: rgba(219, 68, 55, 0.12);
          border: 1px solid var(--error-color, #db4437);
          color: var(--error-color, #db4437);
        }
        .banner.warn {
          background: rgba(251, 140, 0, 0.14);
          border: 1px solid var(--warning-color, #fb8c00);
          color: var(--primary-text-color);
        }
        .banner.ok {
          background: rgba(67, 160, 71, 0.14);
          border: 1px solid var(--success-color, #43a047);
          color: var(--primary-text-color);
        }
        .toolbar {
          display: flex;
          flex-wrap: wrap;
          gap: 10px;
          margin-bottom: 12px;
        }
        .search-box {
          position: relative;
          flex: 1 1 260px;
          display: flex;
          align-items: center;
        }
        .search-icon {
          position: absolute;
          left: 11px;
          font-size: 0.9rem;
          pointer-events: none;
        }
        .search-box input[type="search"] {
          width: 100%;
          padding-left: 34px;
        }
        .toolbar input[type="search"],
        .toolbar select,
        .fn-proposed-input {
          background: var(--card-background-color);
          color: var(--primary-text-color);
          border: 1px solid var(--divider-color);
          border-radius: 8px;
          padding: 8px 11px;
          font-size: 0.88rem;
          font-family: inherit;
          transition: border-color 0.15s ease, box-shadow 0.15s ease;
        }
        .toolbar input[type="search"]:focus,
        .toolbar select:focus,
        .fn-proposed-input:focus {
          outline: none;
          border-color: var(--primary-color, var(--fn-blue));
          box-shadow: 0 0 0 2px rgba(30, 136, 229, 0.18);
        }
        .actions {
          display: flex;
          flex-wrap: wrap;
          gap: 10px;
          margin-bottom: 16px;
        }
        button {
          cursor: pointer;
          border-radius: 9px;
          border: 1px solid var(--divider-color);
          padding: 8px 15px;
          font-size: 0.87rem;
          font-weight: 600;
          background: var(--secondary-background-color);
          color: var(--primary-text-color);
          display: inline-flex;
          align-items: center;
          gap: 6px;
          transition: filter 0.15s ease, transform 0.1s ease;
        }
        button:hover:not(:disabled) {
          filter: brightness(1.05);
        }
        button ha-icon {
          --mdc-icon-size: 18px;
        }
        button.primary {
          background: linear-gradient(135deg, var(--primary-color, #1e88e5), #1565c0);
          border-color: transparent;
          color: var(--text-primary-color, #fff);
        }
        button.restore {
          background: rgba(251, 140, 0, 0.14);
          border-color: rgba(251, 140, 0, 0.4);
          color: var(--fn-amber);
        }
        button:disabled {
          opacity: 0.45;
          cursor: not-allowed;
        }
        .table-wrap {
          overflow-x: auto;
          border: 1px solid var(--divider-color);
          border-radius: 12px;
        }
        table {
          width: 100%;
          border-collapse: collapse;
          font-size: 0.88rem;
        }
        th,
        td {
          padding: 11px 12px;
          border-bottom: 1px solid var(--divider-color);
          text-align: left;
          vertical-align: middle;
        }
        table.compact th,
        table.compact td {
          padding: 6px 10px;
        }
        th {
          background: var(--secondary-background-color);
          color: var(--secondary-text-color);
          font-weight: 700;
          font-size: 0.78rem;
          letter-spacing: 0.03em;
          text-transform: uppercase;
        }
        tbody tr:hover {
          background: rgba(127, 127, 127, 0.05);
        }
        tbody tr.row-selected {
          background: rgba(30, 136, 229, 0.07);
        }
        tr:last-child td {
          border-bottom: none;
        }
        .col-check {
          width: 36px;
          text-align: center;
        }
        .device-title {
          display: flex;
          align-items: center;
          flex-wrap: wrap;
          gap: 6px;
          font-weight: 600;
          margin-bottom: 4px;
        }
        .entity-code {
          font-size: 0.78rem;
          color: var(--secondary-text-color);
          background: var(--secondary-background-color);
          padding: 2px 6px;
          border-radius: 5px;
        }
        .profile-pill {
          display: inline-flex;
          align-items: center;
          gap: 4px;
          padding: 2px 8px;
          border-radius: 999px;
          font-size: 0.73rem;
          font-weight: 600;
        }
        .profile-lixee_zlinky_tic {
          background: rgba(30, 136, 229, 0.14);
          color: var(--fn-blue);
        }
        .profile-solaredge_modbus {
          background: rgba(251, 140, 0, 0.16);
          color: var(--fn-amber);
        }
        .profile-zigbee2mqtt_generic {
          background: rgba(0, 137, 123, 0.15);
          color: var(--fn-teal);
        }
        .profile-custom_rules {
          background: rgba(142, 36, 170, 0.14);
          color: var(--fn-purple);
        }
        .meta-pill {
          display: inline-block;
          margin-left: 6px;
          padding: 1px 8px;
          border-radius: 999px;
          font-size: 0.73rem;
          background: var(--secondary-background-color);
          color: var(--secondary-text-color);
          border: 1px solid var(--divider-color);
        }
        .meta-pill.warn,
        .sub-badge {
          color: var(--fn-amber);
          font-size: 0.75rem;
          font-weight: 500;
          margin-top: 4px;
        }
        .proposed-wrap {
          display: flex;
          align-items: center;
          gap: 8px;
        }
        .arrow-glyph {
          color: var(--primary-color, var(--fn-blue));
          font-size: 0.9rem;
          opacity: 0.8;
        }
        .fn-proposed-input {
          width: 100%;
          min-width: 340px;
          box-sizing: border-box;
        }
        .fn-proposed-input.is-overridden {
          border-color: var(--fn-purple);
          background: rgba(142, 36, 170, 0.06);
        }
        .fn-reset-override {
          padding: 5px 9px;
          font-size: 0.82rem;
        }
        .status-badge {
          display: inline-flex;
          align-items: center;
          gap: 5px;
          padding: 4px 10px;
          border-radius: 999px;
          font-size: 0.77rem;
          font-weight: 700;
          white-space: nowrap;
        }
        .status-pending {
          background: rgba(251, 140, 0, 0.16);
          color: var(--fn-amber);
          border: 1px solid rgba(251, 140, 0, 0.35);
        }
        .status-applied {
          background: rgba(67, 160, 71, 0.16);
          color: var(--fn-green);
          border: 1px solid rgba(67, 160, 71, 0.35);
        }
        .status-customized {
          background: rgba(142, 36, 170, 0.15);
          color: var(--fn-purple);
          border: 1px solid rgba(142, 36, 170, 0.35);
        }
        .empty-state {
          padding: 28px;
          text-align: center;
          color: var(--secondary-text-color);
          font-size: 0.92rem;
        }
        .card-footer {
          display: flex;
          justify-content: flex-end;
          align-items: center;
          margin-top: 10px;
          font-size: 0.75rem;
          color: var(--secondary-text-color);
          opacity: 0.85;
        }
      </style>
      <ha-card>
        <div class="header-row">
          <div class="brand-wrap">
            <div class="brand-icon">
              <img
                src="/api/brands/integration/friendly_namer/icon.png"
                alt=""
                onerror="this.style.display='none'; this.nextElementSibling.style.display='flex';"
              />
              <ha-icon icon="mdi:auto-fix" style="display:none;"></ha-icon>
            </div>
            <div>
              <h2 class="card-title">✨ ${escapeHtml(title)}</h2>
              ${
                showSubtitle
                  ? `<p class="card-subtitle">${escapeHtml(this._t("subtitle"))}</p>`
                  : ""
              }
            </div>
          </div>
        </div>

        <div class="kpi-grid">
          <div class="kpi-tile kpi-total">
            <span class="kpi-label">📊 ${escapeHtml(this._t("total"))}</span>
            <strong>${this._items.length}</strong>
          </div>
          <div class="kpi-tile kpi-pending">
            <span class="kpi-label">⏳ ${escapeHtml(this._t("pending"))}</span>
            <strong>${pendingCount}</strong>
          </div>
          <div class="kpi-tile kpi-applied">
            <span class="kpi-label">✅ ${escapeHtml(this._t("applied"))}</span>
            <strong>${appliedCount}</strong>
          </div>
          <div class="kpi-tile kpi-backups">
            <span class="kpi-label">🛡️ ${escapeHtml(this._t("backups"))}</span>
            <strong>${this._backupCount}</strong>
          </div>
        </div>

        ${
          this._errorMessage
            ? `<div class="banner error">⚠️ ${escapeHtml(this._errorMessage)}</div>`
            : ""
        }
        ${
          this._feedbackMessage
            ? `<div class="banner ok">🎉 ${escapeHtml(this._feedbackMessage)}</div>`
            : ""
        }
        ${
          this._orphanedBackups.length > 0
            ? `<div class="banner warn">⚠️ ${escapeHtml(this._t("orphanWarning"))} : ${escapeHtml(
                this._orphanedBackups.join(", ")
              )}</div>`
            : ""
        }

        <div class="toolbar">
          <div class="search-box">
            <span class="search-icon" aria-hidden="true">🔍</span>
            <input
              id="fn-search"
              type="search"
              placeholder="${escapeHtml(this._t("searchPlaceholder"))}"
              value="${escapeHtml(this._searchQuery)}"
            />
          </div>
          <select id="fn-status-filter">
            <option value="all" ${this._statusFilter === "all" ? "selected" : ""}>
              ${escapeHtml(this._t("allStatuses"))}
            </option>
            <option value="pending" ${this._statusFilter === "pending" ? "selected" : ""}>
              ⏳ ${escapeHtml(this._t("statusPending"))}
            </option>
            <option value="applied" ${this._statusFilter === "applied" ? "selected" : ""}>
              ✅ ${escapeHtml(this._t("statusApplied"))}
            </option>
            <option value="customized" ${this._statusFilter === "customized" ? "selected" : ""}>
              ✏️ ${escapeHtml(this._t("statusCustomized"))}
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
              ⚡ ${escapeHtml(this._t("profileZlinky"))}
            </option>
            <option
              value="solaredge_modbus"
              ${this._profileFilter === "solaredge_modbus" ? "selected" : ""}
            >
              ☀️ ${escapeHtml(this._t("profileSolaredge"))}
            </option>
            <option
              value="zigbee2mqtt_generic"
              ${this._profileFilter === "zigbee2mqtt_generic" ? "selected" : ""}
            >
              🔌 ${escapeHtml(this._t("profileZ2m"))}
            </option>
            <option
              value="custom_rules"
              ${this._profileFilter === "custom_rules" ? "selected" : ""}
            >
              🧩 ${escapeHtml(this._t("profileCustom"))}
            </option>
          </select>
        </div>

        <div class="actions">
          <button id="fn-refresh-btn" ${this._loading || this._busy ? "disabled" : ""}>
            <ha-icon icon="mdi:refresh"></ha-icon>
            <span>${escapeHtml(this._t("refresh"))}</span>
          </button>
          <button
            id="fn-apply-btn"
            class="primary"
            ${this._loading || this._busy || this._selectedIds.size === 0 ? "disabled" : ""}
          >
            <ha-icon icon="mdi:check-all"></ha-icon>
            <span>✨ ${escapeHtml(this._t("applySelected"))} (${this._selectedIds.size})</span>
          </button>
          <button
            id="fn-restore-btn"
            class="restore"
            ${this._loading || this._busy || this._backupCount === 0 ? "disabled" : ""}
          >
            <ha-icon icon="mdi:backup-restore"></ha-icon>
            <span>${escapeHtml(this._t("restoreOriginals"))}</span>
          </button>
        </div>

        <div class="table-wrap">
          ${
            this._loading
              ? `<div class="empty-state">⏳ ${escapeHtml(this._t("loading"))}</div>`
              : visibleItems.length === 0
                ? `<div class="empty-state">🔎 ${escapeHtml(this._t("emptyState"))}</div>`
                : `
                  <table class="${compactClass}">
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
        <div class="card-footer">Friendly Namer v${CARD_VERSION}</div>
      </ha-card>
    `;

    this._bindEvents();
  }
}

if (!customElements.get("friendly-namer-card-editor")) {
  customElements.define("friendly-namer-card-editor", FriendlyNamerCardEditor);
}

if (!customElements.get("friendly-namer-card")) {
  customElements.define("friendly-namer-card", FriendlyNamerCard);
}

console.info(
  `%c Friendly Namer %c v${CARD_VERSION} `,
  "color: white; background: #10b981; font-weight: 700; border-radius: 3px 0 0 3px;",
  "color: #10b981; background: white; font-weight: 700; border-radius: 0 3px 3px 0;"
);

window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === "friendly-namer-card")) {
  const pickerLang = detectBrowserLang();
  window.customCards.push({
    type: "friendly-namer-card",
    name: `${CARD_I18N[pickerLang].defaultTitle} v${CARD_VERSION}`,
    description: CARD_I18N[pickerLang].cardPickerDescription,
    preview: true,
  });
}
