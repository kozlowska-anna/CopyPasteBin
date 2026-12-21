import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PUBLIC_UUID = "copypastebin@kozlowska-anna.github.io"
EXTENSION = ROOT / "gnome-extension" / PUBLIC_UUID
LAUNCHER = ROOT / "packaging" / "copypastebin.desktop"


class GnomeExtensionTests(unittest.TestCase):
    def test_history_policy_setting_and_menu_are_fail_closed_and_independent(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        catalog = (EXTENSION / "i18n.js").read_text(encoding="utf-8")
        stylesheet = (EXTENSION / "stylesheet.css").read_text(encoding="utf-8")

        self.assertIn("typeof payload.history_eligible !== 'boolean'", source)
        self.assertIn("if (bridgeResult.historyEligible)", source)
        remember = source[source.index("    _rememberRecentClipboard("):
                          source.index("    _updateRecentClipboardLabel(")]
        self.assertIn("if (!this._historyEnabled", remember)

        apply_setting = source[source.index("\n    _applyHistorySaving(enabled)"):
                               source.index("    _showHistorySettingError(")]
        self.assertIn("clearRecentClipboardState", apply_setting)
        self.assertIn("this._recentClipboardSequence++", apply_setting)
        self.assertIn("this._recentClipboardProcess?.force_exit()", apply_setting)
        self.assertIn("this._recentClipboardProcess = null", apply_setting)
        self.assertIn("this._historySettingPending = enabled", source)
        self.assertIn("if (this._historySettingPending !== null ||", source)
        self.assertIn("this._historySavingItem.reactive = false", source)
        self.assertIn("this._historySettingRetry ?? !this._historyEnabled", source)
        self.assertIn("this._historySettingRetry = requested", source)

        history_open = source[source.index("    _openRecentClipboard("):
                              source.index("    _launchRecentClipboard(")]
        self.assertIn("if (!this._historyEnabled)", history_open)
        self.assertIn(
            "this._recentClipboardItem.setSensitive(this._historyEnabled)",
            source,
        )
        self.assertNotIn(
            "this._recentClipboardItem.reactive = this._historyEnabled",
            source,
        )
        self.assertIn("this._historySavingItem = new PopupMenu.PopupMenuItem", source)
        self.assertIn("this._t('History saving — loading…')", source)
        self.assertIn("this._historySavingItem.connect('activate'", source)
        self.assertNotIn("PopupSwitchMenuItem", source)
        self.assertIn("Clipboard history — Disabled", source + catalog)
        self.assertIn("Clipboard history — unavailable", source + catalog)
        self.assertIn("Enable history saving", source + catalog)
        self.assertIn("Disable history saving", source + catalog)
        self.assertIn("History saving — unavailable", source + catalog)
        history_menu = source[source.index(
            "this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());"
        ):source.index("this._filterStates = new Map();")]
        history_item = history_menu[:history_menu.index(
            "this._historySavingItem = new PopupMenu.PopupMenuItem"
        )]
        self.assertNotIn("{reactive: false}", history_item)
        self.assertIn("this._recentClipboardItem.setSensitive(false)", history_item)
        self.assertNotIn("this._recentClipboardItem.can_focus = false", history_item)
        self.assertEqual(2, history_menu.count("PopupSeparatorMenuItem"))

        pause_status = source[source.index("    _applyStatus("):
                              source.index("    _showError(")]
        self.assertNotIn("_historyEnabled =", pause_status)
        self.assertIn("cpb-state-active", stylesheet)
        self.assertIn("cpb-state-inactive", stylesheet)
        self.assertIn("cpb-state-error", stylesheet)
        self.assertIn("min-width: 12px", stylesheet)
        self.assertIn("font-size: 0.9em", stylesheet)
        self.assertIn("padding-right: 8px", stylesheet)
        self.assertNotIn("padding-left:", stylesheet)

    def test_history_action_confirms_only_destructive_nonempty_disable(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        catalog = (EXTENSION / "i18n.js").read_text(encoding="utf-8")

        action = source[source.index("    _onHistorySavingActivated("):
                        source.index("    _openHistoryDisableDialog(")]
        self.assertIn("if (this._historySettingPending !== null)", action)
        self.assertIn(
            "const enabled = this._historySettingRetry ?? !this._historyEnabled",
            action,
        )
        nonempty = action[action.index("if (!enabled && this._historyEnabled &&"):]
        self.assertLess(
            nonempty.index("this.menu.close()"),
            nonempty.index("this._openHistoryDisableDialog()"),
        )
        self.assertNotIn("this._setHistorySaving(false)", nonempty)
        self.assertIn("this._setHistorySaving(enabled)", action)

        opening = source[source.index("    _openHistoryDisableDialog("):
                         source.index("    _updateHistoryDisableDialog(")]
        self.assertIn("this._historyDisableConfirmationPending ||", opening)
        self.assertIn("this._historySettingPending !== null", opening)
        self.assertIn("this._recentClipboardState.entries.length === 0", opening)
        self.assertIn("this._setHistorySaving(false)", opening)
        self.assertIn("new ModalDialog.ModalDialog({", opening)
        self.assertIn("destroyOnClose: false", opening)
        self.assertIn("new Dialog.MessageDialogContent", opening)
        self.assertIn("title: this._t('Disable history saving?')", opening)
        self.assertIn("label: this._t('Cancel')", opening)
        self.assertIn("key: Clutter.KEY_Escape", opening)
        self.assertIn("default: true", opening)
        self.assertIn("focused: true", opening)
        self.assertIn("label: this._t('Disable and remove')", opening)
        self.assertIn("this._historyDisableDialog.connect('closed'", opening)

        update = source[source.index("    _updateHistoryDisableDialog("):
                        source.index("    _cancelHistoryDisableConfirmation(")]
        self.assertIn("const count = this._recentClipboardState.entries.length", update)
        self.assertIn("if (count === 0)", update)
        self.assertIn("this._cancelHistoryDisableConfirmation()", update)
        self.assertIn("{count}", update)
        self.assertNotIn("entry.text", update)
        self.assertIn("this._updateHistoryDisableDialog();", source[
            source.index("    _updateRecentClipboardLabel("):
            source.index("    _recentClipboardInput(")
        ])

        cancel = source[source.index("    _cancelHistoryDisableConfirmation("):
                        source.index("    _confirmHistoryDisable(")]
        self.assertIn("this._historyDisableConfirmationPending = false", cancel)
        self.assertIn("this._historyDisableDialog?.close()", cancel)
        self.assertNotIn("_setHistorySaving(", cancel)
        self.assertNotIn("clearRecentClipboardState", cancel)

        confirm = source[source.index("    _confirmHistoryDisable("):
                         source.index("    _setHistorySaving(")]
        self.assertIn("this._historyDisableConfirmationPending", confirm)
        self.assertIn("this._historySettingPending !== null", confirm)
        self.assertEqual(1, confirm.count("this._setHistorySaving(false)"))
        self.assertNotIn("clearRecentClipboardState", confirm)

        for english, polish in (
            ("Disable history saving?", "Wyłączyć zapisywanie historii?"),
            ("Disable and remove", "Wyłącz i usuń"),
        ):
            with self.subTest(english=english):
                self.assertIn(f"['{english}', '{polish}']", catalog)
        self.assertIn("session: {count}", catalog)
        self.assertIn("elementów: {count}", catalog)

    def test_history_action_state_and_confirmation_follow_lifecycle(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")

        apply_setting = source[source.index("    _applyHistorySaving(enabled)"):
                               source.index("    _showHistorySettingError(")]
        self.assertIn(
            "enabled ? 'Disable history saving' : 'Enable history saving'",
            apply_setting,
        )
        set_setting = source[source.index("    _setHistorySaving(enabled)"):
                             source.index("    _runHistorySettingCommand(")]
        self.assertIn("this._historySavingItem.reactive = false", set_setting)
        self.assertLess(
            set_setting.index("this._historySettingPending = enabled"),
            set_setting.index("this._runHistorySettingCommand(["),
        )
        run_setting = source[source.index("    _runHistorySettingCommand("):
                             source.index("    _applyHistorySaving(enabled)")]
        self.assertIn("if (sequence !== this._historySettingSequence)", run_setting)
        self.assertIn("this._historySavingItem.reactive = true", run_setting)
        self.assertLess(
            run_setting.index("this._historySettingPending = null"),
            run_setting.index("this._applyHistorySaving(payload.enabled)"),
        )
        error = source[source.index("    _showHistorySettingError("):
                       source.index("    _setStateAccent(")]
        self.assertIn("this._historySavingItem.reactive = true", error)
        self.assertIn("this._t('History saving — unavailable')", error)
        self.assertNotIn("_syncHistorySavingSwitch", source)

        session = source[source.index("Main.sessionMode.connect('updated'"):
                         source.index("this._menuSignalId", source.index(
                             "Main.sessionMode.connect('updated'"))]
        self.assertIn("this._cancelHistoryDisableConfirmation()", session)
        self.assertIn("Main.sessionMode.isLocked || Main.sessionMode.isGreeter", session)

        run = source[source.index("    _run(action, automaticCheck) {"):
                     source.index("    _runPause(action, onSuccess) {")]
        self.assertIn("if (action !== 'status')", run)
        self.assertIn("this._cancelHistoryDisableConfirmation()", run)
        apply_status = source[source.index("    _applyStatus(stdout, automaticCheck) {"):
                              source.index("    _showError() {")]
        self.assertGreaterEqual(
            apply_status.count("this._cancelHistoryDisableConfirmation()"), 2
        )

        destroy = source[source.index("    destroy()"):
                         source.index("        super.destroy();", source.index(
                             "    destroy()"))]
        self.assertIn("this._historyDisableConfirmationPending = false", destroy)
        self.assertIn("this._historyDisableDialog?.close()", destroy)
        self.assertIn("this._historyDisableDialog?.destroy()", destroy)

        disable = source[source.index("    disable() {"):]
        self.assertIn("this._indicator?.destroy()", disable)
        self.assertIn("clearRecentClipboardState(this._recentClipboardState)", disable)

    def test_creator_note_remains_source_only(self):
        window = (EXTENSION / "about.js").read_text(encoding="utf-8")
        catalog = (EXTENSION / "i18n.js").read_text(encoding="utf-8")
        note = (
            "Special thanks to ChatGPT for helping create CopyPasteBin… and "
            "later questioning whether it actually exists."
        )
        self.assertIn(note, window)
        self.assertIn(" * — Anna Kozłowska\n */", window)
        self.assertNotIn("Special thanks to ChatGPT", catalog)
        self.assertNotIn("t('Special thanks to ChatGPT", window)
        self.assertNotIn("informationLabel('Special thanks to ChatGPT", window)

    def test_about_links_use_native_browser_activation_and_translated_labels(self):
        from urllib.parse import urlsplit

        window = (EXTENSION / "about.js").read_text(encoding="utf-8")
        catalog = (EXTENSION / "i18n.js").read_text(encoding="utf-8")
        language_urls = {
            "https://kozlowska-anna.github.io/CopyPasteBin/",
            "https://kozlowska-anna.github.io/CopyPasteBin/en/",
            "https://kozlowska-anna.github.io/CopyPasteBin/#pobierz",
            "https://kozlowska-anna.github.io/CopyPasteBin/en/#download",
        }
        for url in language_urls:
            with self.subTest(url=url):
                self.assertIn(f"'{url}'", window)
                self.assertEqual("https", urlsplit(url).scheme)
                self.assertEqual("", urlsplit(url).query)
        self.assertIn(
            "const WEBSITE_URL = LANGUAGE === 'pl'", window
        )
        self.assertIn(
            "const UPDATE_URL = LANGUAGE === 'pl'", window
        )
        for constant, english, polish in (
            ("WEBSITE_URL", "Website", "Strona internetowa"),
            ("UPDATE_URL", "Check for updates", "Sprawdź aktualizacje"),
            ("ISSUES_URL", "Report an issue", "Zgłoś błąd"),
        ):
            with self.subTest(link=constant):
                self.assertIn(
                    "new Gtk.LinkButton({\n"
                    f"            label: t('{english}'),\n"
                    f"            uri: {constant},\n"
                    "        })", window,
                )
                self.assertIn(f"['{english}', '{polish}']", catalog)
        self.assertEqual(3, window.count("new Gtk.LinkButton("))
        self.assertIn(
            "Updates are not checked automatically. Open the download section to check for a new version.",
            window,
        )
        self.assertIn(
            "Aktualizacje nie są sprawdzane automatycznie. Otwórz sekcję pobierania, aby sprawdzić dostępność nowej wersji.",
            catalog,
        )
        # Keep GTK's default, user-triggered URI handler; no eager launch or upload.
        for forbidden in ("activate-link", "launch_default_for_uri", "fetch(",
                          "Soup", "Gio.Subprocess"):
            self.assertNotIn(forbidden, window)

    def test_all_backend_clients_use_one_deterministic_resolver(self):
        resolver = (EXTENSION / "backend-path.js").read_text(encoding="utf-8")
        extension = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        editor = (EXTENSION / "editor.js").read_text(encoding="utf-8")
        filters = (EXTENSION / "filter-editor.js").read_text(encoding="utf-8")
        rules = (EXTENSION / "rules-editor.js").read_text(encoding="utf-8")
        recent = (EXTENSION / "recent-clipboard.js").read_text(encoding="utf-8")
        about = (EXTENSION / "about.js").read_text(encoding="utf-8")

        self.assertIn("resolveBackendPath", extension)
        for client in (editor, filters, rules):
            self.assertIn("import {backendCommand} from './backend-path.js'", client)
            self.assertNotIn("venv',\n    'bin',\n    'cpb'", client)
        self.assertIn("backendCommand('ui', 'detections')", editor)
        self.assertIn("backendCommand('ui', 'redact')", editor)
        self.assertIn("backendCommand('ui', 'exclusion-add')", editor)
        self.assertIn("backendCommand('ui', 'rules')", rules)
        self.assertIn("backendCommand('ui', 'rules-save')", rules)
        self.assertIn("backendCommand('ui', ...arguments_)", filters)
        self.assertNotIn("backend-path.js", recent + about)
        self.assertNotIn("Gio.Subprocess", recent + about)
        self.assertIn("SYSTEM_BACKEND_PATH = '/usr/bin/cpb'", resolver)

    def test_backend_probe_gates_clipboard_observation(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        probe = (EXTENSION / "backend-probe.js").read_text(encoding="utf-8")

        self.assertIn("import {BackendProbe} from './backend-probe.js'", source)
        self.assertIn("[this._entryPoint, 'bridge', 'capabilities']", probe)
        self.assertIn("MAX_CAPABILITIES_BYTES + 1", probe)
        self.assertIn("BACKEND_PROBE_TIMEOUT_MILLISECONDS = 3000", probe)
        self.assertIn("Gio.SubprocessFlags.STDIN_PIPE", probe)
        self.assertIn("Gio.SubprocessFlags.STDERR_SILENCE", probe)
        for forbidden in ("/bin/sh", "shell=True", "find_program_in_path", "setenv"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, probe)

        status_class = source[
            source.index("const BackendStatusIndicator"):
            source.index("const CopyPasteBinIndicator")
        ]
        self.assertNotIn("get_selection", status_class)
        self.assertNotIn("owner-changed", status_class)
        self.assertNotIn("addKeybinding", status_class)

        enable = source[
            source.index("    enable() {"):
            source.index("    _finishBackendProbe(")
        ]
        self.assertIn("this._showBackendStatus('checking')", enable)
        self.assertIn("this._showBackendStatus('missing')", enable)
        self.assertIn("probe.start()", enable)
        self.assertNotIn("this._createIndicator(", enable)
        self.assertNotIn("Main.wm.addKeybinding(", enable)

        finish = source[
            source.index("    _finishBackendProbe("):
            source.index("    _showBackendStatus(", source.index("    _finishBackendProbe("))
        ]
        compatible_gate = finish.index("result.status !== 'compatible'")
        indicator = finish.index("this._createIndicator(")
        self.assertLess(compatible_gate, indicator)

    def test_channel_conflict_gates_backend_resolution_and_clipboard_observation(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        catalog = (EXTENSION / "i18n.js").read_text(encoding="utf-8")
        enable = source[
            source.index("    enable() {"):
            source.index("    _finishBackendProbe(")
        ]
        channel = enable.index("detectExtensionChannelState()")
        gate = enable.index("channel.status !== 'clear'")
        resolver = enable.index("resolveBackendPath()")
        probe = enable.index("new BackendProbe(")
        self.assertLess(channel, gate)
        self.assertLess(gate, resolver)
        self.assertLess(resolver, probe)
        self.assertIn("this._showBackendStatus(", enable[channel:resolver])
        self.assertIn("return;", enable[channel:resolver])
        self.assertIn("entryPoint: null", enable)
        for label in (
            "Extension channel conflict",
            "Option 1: remove the system extension package; keep copypastebin-backend.",
            "Option 2: remove the user-local extension.",
            "Then log out and log back in.",
            "Extension channel check failed",
            "Clipboard protection is inactive. No extension channel was changed.",
        ):
            with self.subTest(label=label):
                self.assertIn(label, source)
                self.assertIn(label, catalog)

    def test_backend_probe_cleanup_is_lifecycle_bound_and_fail_closed(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        probe = (EXTENSION / "backend-probe.js").read_text(encoding="utf-8")
        disable = source[source.index("    disable() {"):]

        self.assertIn("generation !== this._lifecycleGeneration", source)
        self.assertIn("this._backendProbe?.destroy()", disable)
        self.assertIn("this._indicator?.destroy()", disable)
        self.assertIn("this._cancellable?.cancel()", probe)
        self.assertIn("this._process?.force_exit()", probe)
        self.assertIn("GLib.source_remove(this._timeoutId)", probe)
        self.assertIn("this._onResult = null", probe)

        for label in (
            "Backend: not installed",
            "Backend: incompatible protocol",
            "Backend: compatibility check failed",
            "Required protocol: {required}; backend protocol: {found} "
            "(product {product}).",
        ):
            with self.subTest(label=label):
                self.assertIn(label, source)

    def test_metadata_targets_only_confirmed_shell_generation(self):
        metadata = json.loads((EXTENSION / "metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(PUBLIC_UUID, metadata["uuid"])
        self.assertEqual(["50"], metadata["shell-version"])
        self.assertNotIn("session-modes", metadata)

    def test_event_backend_uses_meta_without_polling_or_input_hooks(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        for forbidden in (
            "wl-paste",
            "shell=True",
            "/bin/sh",
            "eval(",
            "key-press",
            "get_title",
            "get_pid",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, source)
        self.assertIn("Gio.Subprocess.new", source)
        self.assertIn("Gio.SubprocessFlags.STDERR_SILENCE", source)
        self.assertIn("GObject.registerClass", source)
        self.assertIn("global.display.get_selection()", source)
        self.assertIn("'owner-changed'", source)
        self.assertIn("Meta.SelectionType.SELECTION_CLIPBOARD", source)
        self.assertIn("transfer_async", source)
        self.assertNotIn("set_owner", source)

    def test_editor_shortcut_is_explicit_bounded_and_cleaned_up(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        editor = (EXTENSION / "editor.js").read_text(encoding="utf-8")
        metadata = json.loads((EXTENSION / "metadata.json").read_text(encoding="utf-8"))
        catalog = (EXTENSION / "i18n.js").read_text(encoding="utf-8")
        prefs = (EXTENSION / "prefs.js").read_text(encoding="utf-8")
        schema = (
            EXTENSION / "schemas" /
            "org.gnome.shell.extensions.copypastebin.gschema.xml"
        )
        self.assertEqual(
            "org.gnome.shell.extensions.copypastebin",
            metadata["settings-schema"],
        )
        self.assertTrue(schema.is_file())
        schema_source = schema.read_text(encoding="utf-8")
        self.assertIn('<key name="open-editor" type="as">', schema_source)
        self.assertIn("<default>[]</default>", schema_source)
        self.assertIn("['<Super><Shift>e']", prefs)
        self.assertNotIn("['<Super><Shift>r']", prefs)
        self.assertIn("settings.set_strv(EDITOR_SHORTCUT_KEY, selected)", prefs)
        self.assertIn("Edit / anonymize clipboard", source)
        self.assertIn("Meta.KeyBindingFlags.IGNORE_AUTOREPEAT", source)
        self.assertIn("Shell.ActionMode.NORMAL", source)
        self.assertIn("action === Meta.KeyBindingAction.NONE", source)
        self.assertIn("Main.wm.removeKeybinding(EDITOR_SHORTCUT_KEY)", source)
        self.assertIn("this._settings?.disconnect(this._shortcutChangedId)", source)
        self.assertIn("() => this._indicator?.openEditor()", source)
        self.assertIn("openEditor() {\n        this._openEditor();", source)
        self.assertIn("shortcut unavailable", source + catalog)
        self.assertIn("this._suggestRedaction()", editor)

        # Regression (LIVE 1.3.0-1~test1, case B): every newly created menu,
        # including after re-enable or a language switch, gets the current
        # shortcut state instead of the default label.
        create = source[source.index("    _createIndicator(languageStatus) {"):
                        source.index("    _replaceIndicator(languageStatus) {")]
        self.assertIn("this._syncEditorShortcutLabel();", create)
        self.assertLess(
            create.index("Main.panel.addToStatusArea(this.uuid, this._indicator);"),
            create.index("this._syncEditorShortcutLabel();"),
        )

        # Regression (cases A and B3, Codex reviews of 88a6f7d and d98a920):
        # every registration decision is made by EditorShortcutController in
        # shortcut-state.js. Its behaviour is executed in test_shortcut_state.py;
        # here only the GNOME wiring is checked.
        self.assertIn("from './shortcut-state.js';", source)
        for removed in ("function normalizeAccelerator(", "_scheduleShortcutRetry",
                        "_shortcutRetryId", "_shortcutGate", "_configureEditorShortcut",
                        "_onShortcutEnvironmentChanged", "_shortcutRegistered"):
            with self.subTest(removed=removed):
                self.assertNotIn(removed, source)
        enable = source[source.index("    enable() {"):
                        source.index("    _finishBackendProbe(")]
        self.assertIn("this._editorShortcut = new EditorShortcutController({", enable)
        self.assertIn("labels: EDITOR_SHORTCUT_LABELS,", enable)
        self.assertIn("delayMs: SHORTCUT_RELEASE_DELAY_MS,", enable)
        self.assertIn("cancel: sourceId => GLib.source_remove(sourceId),", enable)
        self.assertIn("configured: () => this._configuredEditorShortcut(),", enable)
        self.assertIn(
            "isTaken: accelerator => this._shortcutConflicts?.isTaken(accelerator) ?? false,",
            enable,
        )
        self.assertIn("register: () => this._registerEditorShortcut(),", enable)
        self.assertIn("unregister: () => Main.wm.removeKeybinding(EDITOR_SHORTCUT_KEY),", enable)
        self.assertIn("onChanged: () => this._syncEditorShortcutLabel(),", enable)
        self.assertIn("() => this._editorShortcut?.configure()", enable)
        self.assertIn("onSignal: () => this._editorShortcut?.observe(),", enable)
        self.assertIn("onChange: () => this._editorShortcut?.environmentChanged(),", enable)
        self.assertLess(enable.index("new EditorShortcutController({"),
                        enable.index("new ShortcutConflictMonitor("))
        finish = source[source.index("    _finishBackendProbe("):
                        source.index("    _showBackendStatus(")]
        self.assertIn("this._editorShortcut?.setAvailable(true);", finish)

        register = source[source.index("    _registerEditorShortcut() {"):
                          source.index("    _syncEditorShortcutLabel() {")]
        self.assertIn("return false;", register)
        self.assertIn("return true;", register)
        self.assertIn("global.display.remove_keybinding(EDITOR_SHORTCUT_KEY);", register)
        sync = source[source.index("    _syncEditorShortcutLabel() {"):
                      source.index("    _createIndicator(languageStatus) {")]
        self.assertIn("this._editorShortcut?.label ?? null", sync)
        self.assertIn("this._editorShortcut?.active ?? false", sync)

        disable = source[source.index("    disable() {"):]
        self.assertIn("this._editorShortcut?.destroy();", disable)
        self.assertLess(disable.index("this._editorShortcut?.destroy();"),
                        disable.index("this._shortcutConflicts?.destroy();"))

        # Codex review of 3b31c7c: every settings signal is reported to the
        # controller synchronously, before notifications are coalesced.
        monitor_class = source[source.index("class ShortcutConflictMonitor {"):
                               source.index("export default class CopyPasteBinExtension")]
        signal = monitor_class[monitor_class.index("    _settingsChanged() {"):
                               monitor_class.index("    _scheduleChange() {")]
        self.assertLess(signal.index("this._onSignal();"),
                        signal.index("this._scheduleChange();"))
        self.assertEqual(2, monitor_class.count("this._settingsChanged();") +
                         monitor_class.count("this._settingsChanged())"))
        self.assertNotIn("connect('changed', () => this._scheduleChange())", monitor_class)

        state_module = (EXTENSION / "shortcut-state.js").read_text(encoding="utf-8")
        self.assertIn("startSettling: true,", state_module)
        self.assertIn("export const SHORTCUT_RELEASE_DELAY_MS = 1000;", state_module)
        self.assertIn("export class EditorShortcutController {", state_module)
        self.assertNotIn("import ", state_module)

        monitor = source[source.index("class ShortcutConflictMonitor {"):
                         source.index("export default class CopyPasteBinExtension")]
        for schema_id in (
            "org.gnome.desktop.wm.keybindings",
            "org.gnome.shell.keybindings",
            "org.gnome.mutter.keybindings",
            "org.gnome.settings-daemon.plugins.media-keys",
            "org.gnome.settings-daemon.plugins.media-keys.custom-keybinding",
        ):
            with self.subTest(schema=schema_id):
                self.assertIn(f"'{schema_id}'", source)
        self.assertIn("source.lookup(id, true)", monitor)
        self.assertIn("if (schema === null)", monitor)
        self.assertIn(".slice(0, MAX_CUSTOM_KEYBINDINGS)", monitor)
        self.assertIn("CUSTOM_KEYBINDING_PATH.test(path)", monitor)
        self.assertIn("GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE", monitor)
        self.assertIn("GLib.source_remove(this._idleId)", monitor)
        self.assertIn("settings.disconnect(signalId)", monitor)
        # The monitor only reads keyboard-shortcut settings, never writes them
        # and never touches the clipboard.
        for forbidden in ("set_strv", "set_string", "set_value", "reset(",
                          "St.Clipboard", "get_text", "Meta.Selection"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, monitor)

        disable = source[source.index("    disable() {"):]
        self.assertIn("this._shortcutConflicts?.destroy();", disable)
        self.assertIn("this._shortcutConflicts = null;", disable)
        for forbidden in (
            "Safe Paste", "safePaste", "safe-paste", "_safePaste",
            "--suggest-redaction", "SUGGEST_REDACTION",
            "Ctrl+V", "<Control>v", "grab_accelerator",
            "fake_key", "notify_keyval", "Clutter.Event", "xdotool", "ydotool",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, source + editor + catalog)

    def test_pause_gate_precedes_selection_transfer(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        gate = source.index("this._runPause('status'")
        transfer = source.index("this._selection.transfer_async")
        self.assertLess(gate, transfer)
        self.assertIn("if (stdout !== ACTIVE)", source[gate:transfer])
        self.assertIn("this._mode === 'transition'", source)
        self.assertIn("this._mode === 'indefinite'", source)

    def test_locked_or_greeter_session_never_starts_a_transfer(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        lock_gate = source.index("Main.sessionMode.isLocked")
        transfer = source.index("this._selection.transfer_async")
        self.assertLess(lock_gate, transfer)
        self.assertIn("Main.sessionMode.isGreeter", source[lock_gate:transfer])

    def test_content_uses_stdin_and_never_argv_or_environment(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        worker = (EXTENSION / "bridge-worker.js").read_text(encoding="utf-8")
        self.assertIn("[this._entryPoint, 'bridge', 'worker']", worker)
        self.assertIn("Gio.SubprocessFlags.STDIN_PIPE", worker)
        self.assertIn("new GLib.Bytes(bytes.slice(offset))", worker)
        self.assertIn("this._bridgeWorker.request(frame", source)
        self.assertNotIn("setenv", source + worker)

    def test_worker_is_lazy_single_request_bounded_and_lifecycle_owned(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        worker = (EXTENSION / "bridge-worker.js").read_text(encoding="utf-8")
        self.assertIn("this._bridgeWorker = new BridgeWorker(this._entryPoint)", source)
        self.assertIn("if (this._process === null)\n            this._start(frame)", worker)
        self.assertIn("if (this._destroyed || this._busy", worker)
        self.assertIn("MAX_WORKER_RESPONSE_BYTES = 2048", worker)
        self.assertIn("MAX_WORKER_REQUEST_BYTES = 4 + 128 + 10 * 1024 * 1024", worker)
        self.assertIn("WORKER_IO_TIMEOUT_MILLISECONDS = 5000", worker)
        self.assertIn("this._bridgeWorker.cancelActive()", source)
        self.assertIn("this._bridgeWorker.stop()", source)
        self.assertIn("this._bridgeWorker.destroy()", source)
        self.assertIn("this._process?.force_exit()", worker)
        self.assertIn("this._cancellable?.cancel()", worker)
        self.assertNotIn("/bin/sh", worker)

    def test_only_closed_pause_actions_are_exposed(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        for action in ("30m", "1h", "until-resumed", "resume", "status"):
            self.assertIn(f"'{action}'", source)
        self.assertNotIn("15m", source)
        self.assertNotIn("2h", source)

    def test_resume_action_is_visible_only_while_pause_is_active(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        recent = source.index("this._recentClipboardItem = new PopupMenu.PopupMenuItem")
        history_saving = source.index(
            "this._historySavingItem = new PopupMenu.PopupMenuItem"
        )
        status = source.index("this._statusItem = new PopupMenu.PopupMenuItem")
        pause_30m = source.index("this._addAction(this._t('Pause for 30 minutes'), '30m')")
        self.assertLess(recent, history_saving)
        self.assertLess(history_saving, status)
        self.assertLess(status, pause_30m)
        self.assertIn(
            "this._recentClipboardItem.insert_child_at_index(this._historyAccent, 0)",
            source,
        )
        self.assertIn(
            "this._statusItem.insert_child_at_index(this._statusAccent, 0)",
            source,
        )
        self.assertNotIn("this._historySavingAccent", source)
        self.assertIn("this._resumeItem = this._addAction(this._t('Resume now'), 'resume')", source)
        apply_status = source[
            source.index("    _applyStatus(stdout, automaticCheck) {"):
            source.index("    _showError() {", source.index("    _applyStatus"))
        ]
        active = apply_status[apply_status.index("if (stdout === ACTIVE)"):apply_status.index("if (stdout === INDEFINITE)")]
        indefinite = apply_status[apply_status.index("if (stdout === INDEFINITE)"):apply_status.index("const match = TIMED.exec(stdout)")]
        timed = apply_status[apply_status.index("this._mode = 'timed'"):]
        transition = source[source.index("    _run(action, automaticCheck) {"):source.index("    _runPause(action, onSuccess) {")]
        error = source[source.index("    _showError() {"):source.index("    _showEmptyClipboard() {")]
        self.assertIn("this._resumeItem.visible = false", active)
        self.assertIn("this._resumeItem.visible = true", indefinite)
        self.assertIn("this._resumeItem.visible = true", timed)
        self.assertIn("this._resumeItem.visible = false", transition)
        self.assertIn("this._resumeItem.visible = false", error)

    def test_english_category_names_are_consistent_across_the_ui(self):
        extension = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        editor = (EXTENSION / "editor.js").read_text(encoding="utf-8")
        filters = (EXTENSION / "filter-editor.js").read_text(encoding="utf-8")
        i18n = (EXTENSION / "i18n.js").read_text(encoding="utf-8")
        rules = (EXTENSION / "rules-editor.js").read_text(encoding="utf-8")
        self.assertIn("['EMAIL', 'email address']", extension)
        self.assertIn("['EMAIL', 'Email address']", editor)
        self.assertIn("['EMAIL', t('Email address')]", filters)
        self.assertIn("['EMAIL', 'Email address']", rules)
        for ui_source in (editor, rules):
            self.assertIn("['PHONE', 'Phone number']", ui_source)
            self.assertIn("['MONEY_AMOUNT_PLN_USD', 'Currency amount']", ui_source)
            self.assertNotIn("'Fiat amount'", ui_source)
            self.assertNotIn("'Traditional currency amount'", ui_source)
        self.assertIn("['Email address', 'E-mail']", i18n)
        self.assertIn("['email address', 'e-mail']", i18n)
        self.assertIn("['Currency amount', 'Kwota waluty tradycyjnej']", i18n)

    def test_panel_icons_match_brand_states_and_flash_only_the_front_sheet(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        active = (EXTENSION / "icon-active.svg").read_text(encoding="utf-8")
        paused = (EXTENSION / "icon-paused.svg").read_text(encoding="utf-8")
        copying = (EXTENSION / "icon-copying.svg").read_text(encoding="utf-8")
        self.assertIn("this._setProtectionIcon(true)", source)
        self.assertIn("this._setProtectionIcon(false)", source)
        self.assertIn("icon-active.svg", source)
        self.assertIn("icon-paused.svg", source)
        self.assertIn('fill="#102d4b"', active)
        self.assertIn('fill="#0a223b"', active)
        self.assertIn('stroke="#4da9e8"', active)
        self.assertIn('stroke="#73c7fa"', active)
        self.assertIn('fill="#730a1b"', paused)
        self.assertIn('stroke="#e23b52"', paused)
        self.assertIn('stroke="#ff6478"', paused)
        self.assertIn("icon-copying.svg", source)
        self.assertIn('fill="#102d4b"', copying)
        self.assertIn('fill="#eaf6ff"', copying)
        self.assertIn('stroke="#73c7fa"', copying)
        self.assertNotIn('fill="#eaf6ff"', active)
        self.assertNotIn('fill="#eaf6ff"', paused)
        self.assertIn("CLIPBOARD_FLASH_MILLISECONDS = 200", source)
        self.assertIn("this._flashClipboardChange()", source)
        self.assertIn("this._clearClipboardFlash()", source)
        self.assertIn("this._mode === 'active'", source)
        self.assertIn("GLib.timeout_add(", source)
        for forbidden in ("<script", "href=", "url(", "data:", "https:"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, active + paused + copying)

    def test_clipboard_change_flash_is_short_gated_and_cleaned_up(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        owner_start = source.index("    _onOwnerChanged(")
        owner_end = source.index("    _sourceApplication()", owner_start)
        owner = source[owner_start:owner_end]
        self.assertIn("if (stdout !== ACTIVE)", owner)
        self.assertNotIn("this._flashClipboardChange()", owner)
        self.assertIn(
            "this._transferText(ownerSequence, analysisSequence, sourceApplication)",
            owner,
        )
        transfer_start = source.index("    _transferText(")
        transfer_end = source.index("    _clipboardDigest(", transfer_start)
        transfer = source[transfer_start:transfer_end]
        self.assertLess(
            transfer.index("digest === this._lastClipboardDigest"),
            transfer.index("this._flashClipboardChange()")
        )
        flash_start = source.index("    _flashClipboardChange()")
        flash_end = source.index("    _clearTimeout()", flash_start)
        flash = source[flash_start:flash_end]
        self.assertIn("this._panelIcon.gicon = this._copyingIcon", flash)
        self.assertIn("return GLib.SOURCE_REMOVE", flash)
        destroy_start = source.index("    destroy()")
        self.assertIn("this._clearClipboardFlash()", source[destroy_start:])

    def test_same_clipboard_content_is_ignored_before_creating_an_event(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        owner_start = source.index("    _onOwnerChanged(")
        owner_end = source.index("    _sourceApplication()", owner_start)
        owner = source[owner_start:owner_end]
        self.assertIn("const ownerSequence = ++this._ownerChangeSequence", owner)
        self.assertIn("const analysisSequence = ++this._analysisSequence", owner)
        self.assertIn("this._bridgeWorker.cancelActive()", owner)
        self.assertNotIn("this._cancelAutoClear()", owner)
        self.assertNotIn("++this._eventSequence", owner)

        transfer_start = source.index("    _transferText(")
        transfer_end = source.index("    _clipboardDigest(", transfer_start)
        transfer = source[transfer_start:transfer_end]
        duplicate = "digest === this._lastClipboardDigest ||\n                        digest === this._pendingClipboardDigest"
        self.assertIn(duplicate, transfer)
        self.assertLess(transfer.index(duplicate), transfer.index("this._cancelAutoClear()"))
        self.assertLess(
            transfer.index("this._cancelAutoClear()"),
            transfer.index("const eventSequence = ++this._eventSequence")
        )
        self.assertLess(
            transfer.index("const eventSequence = ++this._eventSequence"),
            transfer.index("this._flashClipboardChange()")
        )
        self.assertIn("analysisSequence, eventSequence,", transfer)

    def test_clipboard_identity_is_ram_only_and_cleared_at_session_boundaries(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        self.assertIn("GLib.compute_checksum_for_bytes(", source)
        self.assertIn("GLib.ChecksumType.SHA256", source)
        self.assertIn("this._lastClipboardDigest = null", source)
        self.assertIn("this._pendingClipboardDigest = null", source)
        self.assertNotIn("lastClipboardDigest", source.replace("_lastClipboardDigest", ""))
        session_start = source.index("Main.sessionMode.connect('updated'")
        session_end = source.index("this._menuSignalId", session_start)
        self.assertIn("this._resetClipboardIdentity()", source[session_start:session_end])
        destroy_start = source.index("    destroy()")
        self.assertIn("this._resetClipboardIdentity()", source[destroy_start:])

    def test_own_clipboard_writes_update_identity(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        self.assertIn("this._rememberOwnClipboardText('')", source)
        self.assertIn("this._rememberOwnClipboardText(entry.text)", source)
        self.assertIn("this._rememberOwnClipboardText(edited)", source)

    def test_recent_clipboard_is_bounded_memory_only_and_session_scoped(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        self.assertIn("MAX_RECENT_CLIPBOARD_ENTRIES = 15", source)
        self.assertIn("MAX_RECENT_CLIPBOARD_ITEM_BYTES = 256 * 1024", source)
        self.assertIn("MAX_RECENT_CLIPBOARD_TOTAL_BYTES = 2 * 1024 * 1024", source)
        self.assertIn("this._rememberRecentClipboard(content)", source)
        self.assertIn("this._recentClipboardState = {entries: [], totalBytes: 0, nextId: 1}", source)
        self.assertIn("clearRecentClipboardState(this._recentClipboardState)", source)
        self.assertNotIn("[this._entryPoint, 'ui', 'history']", source)
        self.assertNotIn("language.json", source)

    def test_recent_clipboard_uses_separate_pipe_only_window(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        window = (EXTENSION / "recent-clipboard.js").read_text(encoding="utf-8")
        catalog = (EXTENSION / "i18n.js").read_text(encoding="utf-8")
        self.assertIn("this._recentClipboardItem.connect('activate'", source)
        self.assertIn("this._recentClipboardPath,", source)
        self.assertIn("Gio.SubprocessFlags.STDIN_PIPE", source)
        self.assertIn("Gio.SubprocessFlags.STDOUT_PIPE", source)
        self.assertIn("new GLib.Bytes(input)", source)
        self.assertIn("MAX_ENTRIES = 15", window)
        self.assertIn("MAX_ITEM_BYTES = 256 * 1024", window)
        self.assertIn("MAX_TOTAL_BYTES = 2 * 1024 * 1024", window)
        self.assertIn("MAX_PROTOCOL_BYTES = MAX_TOTAL_BYTES + 185", window)
        self.assertIn("new GioUnix.InputStream({fd: 0", window)
        self.assertIn("new GioUnix.OutputStream({fd: 1", window)
        self.assertIn("editable: false", window)
        self.assertIn("default_width: 1020", window)
        self.assertIn("default_height: 700", window)
        self.assertIn("content.set_position(320)", window)
        self.assertIn(
            "up to 15 recently copied text items only in temporary memory",
            window,
        )
        self.assertIn(
            "Locking the screen, logging out, or stopping the program clears the list.",
            window,
        )
        self.assertIn("Restore to clipboard", window)
        self.assertIn("Click again: Clear all", window)
        self.assertIn("Clipboard history — {count}/{limit}", source)
        self.assertIn("t('Clipboard history')", window)
        self.assertIn("['Clipboard history', 'Historia schowka']", catalog)
        self.assertNotIn("Ostatnie wpisy schowka", catalog)
        for forbidden in ("write_file", "append_to", "shell=True", "/bin/sh", "http://", "https://"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, source + window)

    def test_about_window_is_local_bilingual_and_credited(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        window = (EXTENSION / "about.js").read_text(encoding="utf-8")
        translations = (EXTENSION / "i18n.js").read_text(encoding="utf-8")
        metadata = (EXTENSION / "metadata.json").read_text(encoding="utf-8")
        project = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("this._addAboutAction()", source)
        self.assertIn("this._aboutPath", source)
        self.assertIn("this._aboutProcess?.force_exit()", source)
        self.assertIn("About CopyPasteBin", window)
        self.assertIn("detects potentially sensitive data", window)
        self.assertIn("redact text and images", window)
        self.assertIn("Runs locally, with no account, cloud services, or telemetry.", window)
        self.assertIn("wykrywa potencjalnie wrażliwe dane", translations)
        self.assertIn("anonimizować tekst i obrazy", translations)
        self.assertIn("Program działa lokalnie, bez konta, chmury i telemetrii.", translations)
        self.assertIn("Author: Anna Kozłowska", window)
        self.assertIn("License: GPL-3.0-or-later", window)
        self.assertIn("This program comes with no warranty", window)
        self.assertIn("copypastebin-about-icon", window)
        self.assertIn("-gtk-icon-shadow", window)
        self.assertIn("#061827", window)
        self.assertIn("ChatGPT and Codex from OpenAI", window)
        self.assertIn("not an official OpenAI product", window)
        self.assertIn("Autorka: Anna Kozłowska", translations)
        self.assertIn("support from ChatGPT and Codex", metadata)
        self.assertIn('authors = [{name = "Anna Kozłowska"}]', project)
        self.assertIn('license = {text = "GPL-3.0-or-later"}', project)
        for forbidden in ("http://", "Gio.File", "Gio.Subprocess"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, window)

    def test_filter_settings_use_a_separate_bounded_checkbox_window(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        editor = (EXTENSION / "filter-editor.js").read_text(encoding="utf-8")
        self.assertIn("Detection filters — loading…", source)
        self.assertIn("Detection filters — {enabled}/{total}", source)
        self.assertIn("this._filtersItem.connect('activate'", source)
        self.assertIn("this._filterEditorPath, `--language=${this._language}`", source)
        self.assertIn("this._filterEditorProcess?.force_exit()", source)
        self.assertNotIn("this._filtersMenu", source)
        self.assertIn("[this._entryPoint, 'ui', ...arguments_]", source)
        self.assertIn("payload.filters.length !== expected.length", source)
        self.assertIn("this._refreshFilters()", source)
        self.assertIn("this._filterSequence++", source)
        self.assertIn("this._matchSubmenuBackgrounds()", source)
        self.assertIn("this.menu.actor.get_theme_node().get_background_color()", source)
        self.assertIn("FILTERS = new Map", editor)
        self.assertIn("Gtk.CheckButton", editor)
        self.assertIn("backendCommand('ui', ...arguments_)", editor)
        self.assertIn("['filter-set', category, enabled ? 'on' : 'off']", editor)
        self.assertIn("payload.filters.length !== expected.length", editor)
        self.assertIn("Changes are saved immediately", editor)
        for forbidden in ("shell=True", "/bin/sh", "eval(", "http://", "https://"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, source + editor)

    def test_filter_and_rules_save_lock_input_without_fading_all_controls(self):
        filters = (EXTENSION / "filter-editor.js").read_text(encoding="utf-8")
        rules = (EXTENSION / "rules-editor.js").read_text(encoding="utf-8")

        self.assertNotIn("_setBusy", filters + rules)
        self.assertIn("this._setSaving(true)", filters)
        self.assertIn("check.sensitive = this._available", filters)
        self.assertIn("check.can_target = interactive", filters)
        self.assertIn("check.focusable = interactive", filters)
        self.assertIn("if (check.active !== active)", filters)

        self.assertIn("this._setSaving(true)", rules)
        self.assertIn("row._enabled.sensitive = this._available", rules)
        self.assertIn("control.can_target = interactive", rules)
        self.assertIn("control.focusable = interactive", rules)
        self.assertIn("this._setAvailable(false)", rules)
        self.assertIn("this._setSaving(false)", rules)

    def test_nested_settings_menus_share_the_main_menu_background(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        start = source.index("    _matchSubmenuBackgrounds()")
        end = source.index("    _openFilterEditor()", start)
        styling = source[start:end]
        self.assertIn("this.menu.actor.get_theme_node().get_background_color()", styling)
        self.assertIn("[this._autoClearMenu, this._languageMenu]", styling)
        self.assertIn("submenu.menu.actor.set_style(style)", styling)
        self.assertNotIn("_matchFiltersBackground", source)

    def test_empty_text_is_visible_blue_information_not_protection_error(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        start = source.index("    _showEmptyClipboard() {")
        end = source.index("_setProtectionIcon(active)", start)
        empty = source[start:end]
        self.assertIn("'info'", empty)
        self.assertIn("CopyPasteBin: empty clipboard", empty)
        self.assertIn("The clipboard contains no text to analyze.", empty)
        self.assertNotIn("'error'", empty)
        transfer = source.index("if (bytes.length === 0)")
        bridge = source.index("this._sendToBridge(", transfer)
        self.assertIn("this._showEmptyClipboard()", source[transfer:bridge])
        self.assertIn("if (bytes.length > MAX_INPUT_BYTES)", source[transfer:bridge])

    def test_custom_rules_editor_is_explicit_bounded_and_local(self):
        extension = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        editor = (EXTENSION / "rules-editor.js").read_text(encoding="utf-8")
        self.assertIn("Custom rules and exceptions", extension)
        self.assertNotIn("Custom rules and exceptions…", extension)
        self.assertIn("'/usr/bin/gjs', '-m', this._rulesEditorPath", extension)
        self.assertIn("`--language=${this._language}`", extension)
        self.assertIn("this._rulesProcess?.force_exit()", extension)
        self.assertIn("MAX_RULES = 32", editor)
        self.assertIn("MAX_EXCLUSIONS = 32", editor)
        self.assertIn("backendCommand('ui', 'rules')", editor)
        self.assertIn("backendCommand('ui', 'rules-save')", editor)
        self.assertIn("Gio.SubprocessFlags.STDIN_PIPE", editor)
        self.assertIn("Do not enter a real password", editor)
        self.assertIn("Add an exception", editor)
        self.assertIn("Custom rules", editor)
        self.assertIn("Exceptions", editor)
        self.assertIn("Active ({count})", editor)
        self.assertIn("Inactive ({count})", editor)
        self.assertIn("_moveRowToStateSection(row)", editor)
        self.assertIn("Matching is case-sensitive", editor)
        self.assertIn("Do not add real sensitive data as an exception", editor)
        self.assertIn("Gtk.CheckButton", editor)
        self.assertNotIn("label: 'aktywna'", editor)
        self.assertIn("const enabled = row._enabled.active", editor)
        self.assertIn("rules.push({literal, risk, enabled})", editor)
        self.assertIn("exclusions.push({literal, category, enabled})", editor)
        self.assertIn("EXCLUDABLE_CATEGORIES", editor)
        self.assertIn("row._category.get_active_id()", editor)
        for forbidden in ("shell=True", "/bin/sh", "eval(", "http://", "https://"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, extension + editor)

    def test_editor_is_explicit_pipe_only_and_skips_self_event(self):
        extension = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        editor = (EXTENSION / "editor.js").read_text(encoding="utf-8")
        self.assertIn("Edit / anonymize clipboard", extension)
        self.assertNotIn("Edit / anonymize clipboard…", extension)
        self.assertIn("Gio.SubprocessFlags.STDIN_PIPE", extension)
        self.assertIn("Gio.SubprocessFlags.STDOUT_PIPE", extension)
        self.assertIn("this._clipboard.set_text", extension)
        self.assertIn("EDITOR_APPLICATION_ID", extension)
        self.assertIn("this._applyEditedClipboard(edited, false)", extension)
        self.assertIn("The change was not applied because pause is active.", extension)
        self.assertIn("this._ignoreOwnerTimeoutId", extension)
        self.assertIn("backendCommand('ui', 'redact')", editor)
        self.assertIn("Anonymize detected data", editor)
        self.assertIn("Replace clipboard", editor)
        for forbidden in ("wl-paste", "wl-copy", "setenv", "shell=True"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, extension + editor)

    def test_editor_lifecycle_clears_stale_process_and_reopens_after_failures(self):
        extension = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        editor = (EXTENSION / "editor.js").read_text(encoding="utf-8")
        self.assertIn("_clearEditorProcess(source)", extension)
        self.assertIn("_clearEditorProcess(process)", extension)
        self.assertIn("this._editorProcess.send_signal(10)", extension)
        self.assertIn("this._window = window", editor)
        self.assertIn("this._window = null", editor)
        self.assertIn("GLibUnix.signal_add", editor)
        self.assertIn("this._window.present()", editor)
        self.assertIn("this._window.grab_focus()", editor)
        self.assertIn("if (this._window === null)", editor)

    def test_existing_editor_is_activated_by_shell_and_result_is_truthful(self):
        extension = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        catalog = (EXTENSION / "i18n.js").read_text(encoding="utf-8")
        present = extension[
            extension.index("    _isEditorWindow(window) {"):
            extension.index("    _launchEditor(input) {")
        ]
        self.assertIn("Shell.AppSystem.get_default().lookup_app", present)
        self.assertIn("global.get_window_actors()", present)
        self.assertIn(
            "window.get_gtk_application_id?.() === EDITOR_APPLICATION_ID",
            present,
        )
        self.assertIn(
            "Main.activateWindow(editorWindow, global.get_current_time())",
            present,
        )
        self.assertIn("global.display.get_focus_window()", present)
        self.assertIn("this._editorProcess.send_signal(10)", present)
        self.assertIn("this._clearEditorActivationTimeout()", present)
        destroy = extension[
            extension.index("    destroy() {"):
            extension.index("        super.destroy();")
        ]
        self.assertIn("this._clearEditorActivationTimeout();", destroy)
        clear_process = extension[
            extension.index("    _clearEditorProcess(process) {"):
            extension.index("    _applyEditedClipboard(edited, cleared) {")
        ]
        self.assertIn("this._clearEditorActivationTimeout();", clear_process)
        self.assertIn(
            "The clipboard editor is already open and has been restored.",
            present + catalog,
        )
        self.assertIn(
            "The clipboard editor is already open, but could not be brought to the front.",
            present + catalog,
        )
        self.assertNotIn("get_title", present)

    def test_editor_lifecycle_errors_never_leak_clipboard_text(self):
        extension = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        start = extension.index("    _launchEditor(input) {")
        end = extension.index("    _applyEditedClipboard", start)
        lifecycle = extension[start:end]
        self.assertIn("The editor could not be opened.", lifecycle)
        self.assertIn("The clipboard edit was not applied.", lifecycle)
        self.assertNotIn("${input}", lifecycle)
        self.assertNotIn("${edited}", lifecycle)
        self.assertNotIn("${stdout}", lifecycle)

    def test_editor_text_tools_are_on_demand_and_undoable(self):
        extension = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        editor = (EXTENSION / "editor.js").read_text(encoding="utf-8")
        for label in (
            "Quick text tools",
            "Remove formatting",
            "Remove extra spaces",
            "Tidy line breaks",
            "Join lines",
            "lowercase",
            "UPPERCASE",
            "Sentence case",
            "Remove blank lines",
            "Find",
            "Replace with",
            "Replace all",
            "Undo last change",
            "Clear clipboard",
            "Confirm clearing",
        ):
            with self.subTest(label=label):
                self.assertIn(label, editor)
        self.assertIn("enable_undo: false", editor)
        self.assertIn("this._buffer.set_enable_undo(true)", editor)
        self.assertIn("this._buffer.undo()", editor)
        self.assertIn("icon_name: 'edit-undo-symbolic'", editor)
        self.assertIn("new Gtk.Label({label: t('Undo last change')})", editor)
        self.assertIn("this._buffer.begin_user_action()", editor)
        self.assertIn("this._buffer.delete(start, end)", editor)
        self.assertIn("this._buffer.insert(start, changed, -1)", editor)
        self.assertIn("this._buffer.end_user_action()", editor)
        self.assertIn("actions.append(this._undo)", editor)
        self.assertNotIn("toolButtons.insert(this._undo", editor)
        self.assertNotIn("collapseSpaces", extension)
        self.assertNotIn("tidyLineBreaks", extension)
        self.assertNotIn("joinLines", extension)
        self.assertIn("bytes.length === 1 && bytes[0] === 0", extension)
        self.assertIn("this._applyEditedClipboard('', true)", extension)
        self.assertIn("new Uint8Array([0])", editor)

    def test_auto_clear_is_optional_persistent_and_cancels_on_new_events(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        for label in (
            "Do not clear automatically",
            "After 1 minute",
            "After 5 minutes",
            "After 15 minutes",
        ):
            self.assertIn(label, source)
        self.assertIn("['auto-clear-set', String(seconds)]", source)
        self.assertIn("this._scheduleAutoClear(eventSequence)", source)
        self.assertIn("sequence !== this._eventSequence", source)
        self.assertIn("this._cancelAutoClear();", source)
        self.assertIn("this._runPause('status', stdout =>", source)
        self.assertIn("this._clipboard.set_text(St.ClipboardType.CLIPBOARD, '')", source)

    def test_editor_highlights_detection_positions_without_receiving_content_back(self):
        editor = (EXTENSION / "editor.js").read_text(encoding="utf-8")
        self.assertIn("Highlight detected data", editor)
        self.assertIn("backendCommand('ui', 'detections')", editor)
        self.assertIn("payload.detections.length > MAX_DETECTIONS", editor)
        self.assertIn("this._buffer.apply_tag(", editor)
        self.assertIn("background: '#f6d365'", editor)
        self.assertIn("background: '#ff8a8a'", editor)
        self.assertIn("new Gtk.TextTag", editor)
        self.assertIn("this._buffer.get_tag_table().add(this._mediumTag)", editor)
        self.assertIn("this._buffer.get_tag_table().add(this._criticalTag)", editor)
        self.assertNotIn("this._buffer.create_tag", editor)

    def test_editor_can_redact_only_selected_text_as_one_undoable_change(self):
        editor = (EXTENSION / "editor.js").read_text(encoding="utf-8")
        self.assertIn("default_width: 1060", editor)
        self.assertIn("default_height: 580", editor)
        self.assertIn("Anonymize selection", editor)
        self.assertIn("this._buffer.get_selection_bounds()", editor)
        self.assertIn("this._selectionCandidateAt(x, y)", editor)
        self.assertIn("this._exclusionCandidateForSelection(start.selection)", editor)
        self.assertIn("this._selectionCandidateIsCurrent(candidate)", editor)
        self.assertIn("this._requestRedaction(candidate.text, redacted =>", editor)
        self.assertIn("this._buffer.delete(selectionStart, selectionEnd)", editor)
        self.assertIn("this._buffer.insert(insertion, redacted, -1)", editor)
        self.assertIn("Only the selected fragment was anonymized.", editor)
        self.assertEqual(editor.count("layout.append(actions)"), 1)

        actions_start = editor.index("        const actions = new Gtk.Box({")
        actions_end = editor.index("        layout.append(actions)", actions_start)
        actions = editor[actions_start:actions_end]
        self.assertIn("Anonymize detected data", actions)
        self.assertNotIn("Anonymize selection", actions)

        popover_start = editor.index("    _showSelectionPopover(")
        popover_end = editor.index("    _closeSelectionPopover()", popover_start)
        popover = editor[popover_start:popover_end]
        self.assertIn("new Gtk.Button({label: t('Anonymize selection')})", popover)
        self.assertIn("this._suggestSelectedRedaction(selectionCandidate)", popover)

    def test_editor_clicks_one_visible_exact_low_or_medium_exception(self):
        editor = (EXTENSION / "editor.js").read_text(encoding="utf-8")
        self.assertNotIn("Exclude selection", editor)
        self.assertIn("new Gtk.GestureClick", editor)
        self.assertIn("Gtk.PropagationPhase.CAPTURE", editor)
        self.assertIn("CLICK_MOVE_TOLERANCE = 6", editor)
        self.assertIn("window_to_buffer_coords", editor)
        self.assertIn("get_iter_at_position", editor)
        self.assertNotIn("if (trailing > 0)", editor)
        self.assertIn("offset >= item.start && offset < item.end", editor)
        self.assertIn("this._buffer.select_range(start, end)", editor)
        self.assertIn("new Gtk.Popover", editor)
        self.assertIn("Exclude this detection", editor)
        self.assertIn("if (exclusionCandidate !== null)", editor)
        self.assertIn("new Gtk.MessageDialog", editor)
        self.assertIn("Add this detection to exceptions?", editor)
        self.assertIn("Add exception", editor)
        self.assertIn("Gtk.ResponseType.ACCEPT", editor)
        self.assertIn("add_css_class('destructive-action')", editor)
        self.assertIn("detection.risk !== 'low' && detection.risk !== 'medium'", editor)
        self.assertIn("item.start === selectionCandidate.start", editor)
        self.assertIn("item.end === selectionCandidate.end", editor)
        self.assertIn("backendCommand('ui', 'exclusion-add')", editor)
        self.assertIn("Gio.SubprocessFlags.STDIN_PIPE", editor)
        self.assertIn("literal: candidate.literal", editor)
        self.assertNotIn("`${candidate.literal}", editor)
        self.assertIn("Do not exclude real sensitive data", editor)

    def test_colored_banner_replaces_gnome_notifications_and_is_bounded(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        self.assertNotIn("Main.notify", source)
        self.assertIn("MAX_BRIDGE_RESULT_BYTES = 2048", source)
        self.assertIn("Gio.SubprocessFlags.STDOUT_PIPE", source)
        self.assertIn("this._parseBridgeResult(rendered)", source)
        self.assertIn("payload.categories.length > CATEGORY_LABELS.size", source)
        self.assertIn("Main.layoutManager.addChrome(this._banner", source)
        self.assertIn("Main.layoutManager.removeChrome(this._banner)", source)
        self.assertIn("this._banner = new St.BoxLayout({\n            vertical: false,\n            reactive: false,", source)
        self.assertNotIn("trackFullscreen", source)
        self.assertNotIn("affectsInputRegion", source)
        self.assertIn("Main.sessionMode.isLocked", source)
        self.assertIn("Main.sessionMode.isGreeter", source)
        self.assertIn("Main.sessionMode.connect('updated'", source)
        self.assertIn("Main.sessionMode.disconnect(this._sessionModeSignalId)", source)
        self.assertIn("const BANNER_WIDTH = 400", source)
        self.assertNotIn("BANNER_EXCLUSION_WIDTH", source)
        self.assertIn("import Pango from 'gi://Pango'", source)
        self.assertIn("this._bannerBody.clutter_text.line_wrap = true", source)
        self.assertIn("Pango.WrapMode.WORD_CHAR", source)
        self.assertIn("Pango.EllipsizeMode.NONE", source)
        self.assertIn("this._bannerEditor.visible", source)
        self.assertIn("monitor.width - 2 * BANNER_MARGIN", source)
        self.assertIn("this._banner.set_width(width)", source)
        self.assertIn("this._bannerText.set_width(textWidth)", source)
        self.assertIn("this._bannerText.get_preferred_height(textWidth)", source)
        self.assertIn("this._banner.set_height(bannerHeight)", source)
        self.assertIn("below + bannerHeight <= monitor.y + monitor.height - BANNER_MARGIN", source)
        self.assertIn("iconY - bannerHeight - 8", source)
        self.assertIn("GLib.timeout_add_seconds", source)
        self.assertIn("`CPB: ${result.risk} risk`", source)
        self.assertIn("this._t('Open editor')", source)
        for color in ("#8a5a00", "#a61b29", "#17663b", "#245f9e"):
            with self.subTest(color=color):
                self.assertIn(color, source)

    def test_banner_uses_only_safe_category_labels_not_clipboard_text(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        start = source.index("_showRiskBanner(result)")
        end = source.index("_positionBanner()", start)
        banner = source[start:end]
        self.assertIn("CATEGORY_LABELS.get(name)", banner)
        self.assertIn("result.categories.map", banner)
        self.assertNotIn("this._bannerExclusionContent", banner)
        self.assertNotIn("TextDecoder", banner)

    def test_risk_banner_has_one_clear_editor_action(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        editor = (EXTENSION / "editor.js").read_text(encoding="utf-8")
        stylesheet = (EXTENSION / "stylesheet.css").read_text(encoding="utf-8")
        self.assertIn("Open editor", source)
        self.assertNotIn("Choose exception", source)
        self.assertNotIn("_bannerExclude", source)
        self.assertEqual(source.count("style_class: 'cpb-banner-action'"), 1)
        self.assertEqual(source.count("y_align: Clutter.ActorAlign.CENTER"), 1)
        self.assertIn(".cpb-banner-action:hover", stylesheet)
        self.assertIn(".cpb-banner-action:focus", stylesheet)
        self.assertIn(".cpb-banner-action:active", stylesheet)
        self.assertNotIn(".cpb-banner-exclude", stylesheet)
        self.assertNotIn("canChooseExclusion", source)
        self.assertIn("this._openEditor();", source)
        self.assertNotIn("_singleExclusionCandidate", source)
        self.assertNotIn("_bannerExclusionContent", source)
        self.assertIn("Exclude this detection", editor)

    def test_quit_uses_safe_confirmation_dialog_and_launcher_only_enables_event_extension(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        catalog = (EXTENSION / "i18n.js").read_text(encoding="utf-8")
        launcher = LAUNCHER.read_text(encoding="utf-8")
        self.assertIn("Quit CopyPasteBin", source)
        self.assertIn("new ModalDialog.ModalDialog({", source)
        self.assertIn("destroyOnClose: false", source)
        self.assertIn("new Dialog.MessageDialogContent", source)
        self.assertIn("title: this._t('Quit CopyPasteBin?')", source)
        self.assertIn("label: this._t('Cancel')", source)
        self.assertIn("key: Clutter.KEY_Escape", source)
        self.assertIn("default: true", source)
        self.assertIn("focused: true", source)
        self.assertIn("label: this._t('Quit')", source)
        self.assertIn("[GNOME_EXTENSIONS, 'disable', this._uuid]", source)
        self.assertNotIn("Click again: Quit CopyPasteBin", source)
        self.assertNotIn("_quitResetTimeoutId", source)
        self.assertNotIn("_quitArmed", source)
        self.assertIn("['Quit CopyPasteBin?', 'Zakończyć działanie CopyPasteBin?']", catalog)
        self.assertIn("['Quit', 'Wyjdź']", catalog)
        self.assertIn(
            f"Exec=/usr/bin/gnome-extensions enable {PUBLIC_UUID}",
            launcher,
        )
        self.assertIn("Terminal=false", launcher)
        for forbidden in ("service start", "watch start", "wl-paste", "sudo", "sh -c"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, launcher)

    def test_language_choice_is_private_closed_and_covers_all_gui_processes(self):
        source = (EXTENSION / "extension.js").read_text(encoding="utf-8")
        catalog = (EXTENSION / "i18n.js").read_text(encoding="utf-8")
        for action in ("language", "language-set"):
            self.assertIn(f"'{action}'", source)
        for choice in ("system", "pl", "en"):
            self.assertIn(f"'{choice}'", source)
        self.assertIn("MAX_LANGUAGE_BYTES = 128", source)
        self.assertIn("payload.version !== 1", source)
        self.assertIn("`--language=${this._language}`", source)
        self.assertIn("languageFromArgs(ARGV)", (
            (EXTENSION / "editor.js").read_text(encoding="utf-8") +
            (EXTENSION / "filter-editor.js").read_text(encoding="utf-8") +
            (EXTENSION / "rules-editor.js").read_text(encoding="utf-8") +
            (EXTENSION / "recent-clipboard.js").read_text(encoding="utf-8")
        ))
        self.assertIn("['Quit CopyPasteBin', 'Wyjdź z CopyPasteBin']", catalog)
        self.assertIn("['Language — {language}', 'Język — {language}']", catalog)


if __name__ == "__main__":
    unittest.main()
