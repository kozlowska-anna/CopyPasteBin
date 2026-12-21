// Pure editor-shortcut state logic. No GNOME imports: extension.js injects
// the GNOME calls, and tests execute this same code with a controlled clock.

// After another GNOME shortcut gives up the combination, its owner releases
// its grab a moment later. Mutter then drops whatever binding is indexed under
// that combination and does not rebuild, so registering earlier is lost.
export const SHORTCUT_RELEASE_DELAY_MS = 1000;

const ACCELERATOR_MODIFIER_ALIASES = new Map([
    ['primary', 'control'],
    ['ctrl', 'control'],
    ['control', 'control'],
    ['shift', 'shift'],
    ['alt', 'alt'],
    ['mod1', 'alt'],
    ['super', 'super'],
    ['mod4', 'super'],
    ['meta', 'meta'],
    ['hyper', 'hyper'],
]);

/**
 * Canonical form of a GTK-style accelerator such as '<Shift><Super>E':
 * known modifier aliases merged, modifiers sorted, key lower-cased.
 * Anything else (empty, malformed, not a string) yields null.
 * This is a conservative comparison for conflict detection, not a full
 * reimplementation of Mutter's accelerator parser.
 */
export function normalizeAccelerator(value) {
    if (typeof value !== 'string')
        return null;
    const match = /^((?:<[A-Za-z0-9_]+>)*)([^<>\s]+)$/.exec(value.trim());
    if (match === null)
        return null;
    const modifiers = new Set();
    for (const [, name] of match[1].matchAll(/<([A-Za-z0-9_]+)>/g)) {
        const lower = name.toLowerCase();
        modifiers.add(ACCELERATOR_MODIFIER_ALIASES.get(lower) ?? lower);
    }
    const sorted = [...modifiers].sort().map(modifier => `<${modifier}>`);
    return sorted.join('') + match[2].toLowerCase();
}

/**
 * Availability of one key combination, observed independently of whether
 * the user has enabled the shortcut.
 *
 * state:
 *   'conflict' - another GNOME shortcut owns the combination now;
 *   'settling' - the conflict ended less than delayMs ago;
 *   'ready'    - free, and no conflict ended within the last delayMs.
 *
 * Only a real transition from conflict to free starts the wait. A conflict
 * cancels it; observations that merely confirm the current state (unrelated
 * settings changes) neither start, restart nor shorten it. When the wait
 * ends, onSettled() is called.
 *
 * With startSettling the gate begins in 'settling' with the wait already
 * running: a freshly started extension does not know whether another
 * shortcut released the combination just before.
 */
export class ShortcutSettleGate {
    constructor({
        delayMs = SHORTCUT_RELEASE_DELAY_MS,
        schedule,
        cancel,
        onSettled,
        startSettling = false,
    }) {
        this._delayMs = delayMs;
        this._schedule = schedule;
        this._cancel = cancel;
        this._onSettled = onSettled;
        this._state = 'ready';
        this._timerId = 0;
        this._destroyed = false;
        if (startSettling)
            this._startWait();
    }

    get state() {
        return this._state;
    }

    observe(conflict) {
        if (this._destroyed)
            return;
        if (conflict) {
            this._cancelTimer();
            this._state = 'conflict';
            return;
        }
        if (this._state !== 'conflict')
            return;
        this._startWait();
    }

    _startWait() {
        this._state = 'settling';
        this._timerId = this._schedule(this._delayMs, () => {
            this._timerId = 0;
            if (this._destroyed || this._state !== 'settling')
                return;
            this._state = 'ready';
            this._onSettled();
        });
    }

    _cancelTimer() {
        if (this._timerId !== 0) {
            this._cancel(this._timerId);
            this._timerId = 0;
        }
    }

    get pending() {
        return this._timerId !== 0;
    }

    destroy() {
        this._cancelTimer();
        this._destroyed = true;
        this._onSettled = () => {};
    }
}

/**
 * Decides whether the editor shortcut is registered and what the menu shows.
 *
 * Every offered combination has its own ShortcutSettleGate, observed on every
 * configuration or environment change even while the shortcut is switched
 * off, so a conflict that comes and goes meanwhile is not forgotten. Each
 * gate starts with a full wait, because a conflict may have ended just
 * before the extension was (re-)enabled. observe() is cheap and is called
 * synchronously for every GNOME settings signal; environmentChanged() is
 * the coalesced follow-up.
 *
 * Injected functions:
 *   configured()        -> offered accelerator chosen by the user, or null;
 *   isTaken(accel)      -> another GNOME shortcut owns accel;
 *   register(accel)     -> true when the binding was really added;
 *   unregister()        -> removes the binding added by register();
 *   onChanged()         -> label/active changed (menu refresh);
 *   schedule(ms, cb), cancel(id) -> one-shot timer.
 */
export class EditorShortcutController {
    constructor({
        labels,
        delayMs = SHORTCUT_RELEASE_DELAY_MS,
        schedule,
        cancel,
        configured,
        isTaken,
        register,
        unregister,
        onChanged,
    }) {
        this._labels = labels;
        this._configured = configured;
        this._isTaken = isTaken;
        this._register = register;
        this._unregister = unregister;
        this._onChanged = onChanged;
        this._available = false;
        this._registered = false;
        this._label = null;
        this._active = false;
        this._destroyed = false;
        this._gates = new Map();
        for (const accelerator of labels.keys()) {
            this._gates.set(accelerator, new ShortcutSettleGate({
                delayMs,
                schedule,
                cancel,
                onSettled: () => {
                    if (this._configured() === accelerator)
                        this.configure();
                },
                startSettling: true,
            }));
        }
    }

    get label() {
        return this._label;
    }

    get active() {
        return this._active;
    }

    get registered() {
        return this._registered;
    }

    gateState(accelerator) {
        return this._gates.get(accelerator)?.state ?? null;
    }

    // The backend became compatible: registration is allowed from now on.
    setAvailable(available) {
        this._available = available;
        this.configure();
    }

    // Record the current conflict state of every combination, nothing else.
    observe() {
        if (!this._destroyed)
            this._observe();
    }

    _observe() {
        for (const [accelerator, gate] of this._gates) {
            let taken;
            try {
                taken = this._isTaken(accelerator) === true;
            } catch (_error) {
                taken = false;
            }
            gate.observe(taken);
        }
    }

    _drop() {
        if (!this._registered)
            return;
        this._registered = false;
        this._unregister();
    }

    // A preference change, a settled wait, or a failed earlier registration.
    configure() {
        if (this._destroyed)
            return;
        this._observe();
        this._drop();
        const accelerator = this._configured();
        const known = accelerator !== null && this._labels.has(accelerator);
        this._label = known ? this._labels.get(accelerator) : null;
        this._active = false;
        if (known && this._available &&
            this._gates.get(accelerator).state === 'ready') {
            this._registered = this._register(accelerator) === true;
            this._active = this._registered;
        }
        this._onChanged();
    }

    // GNOME keyboard-shortcut settings changed.
    environmentChanged() {
        if (this._destroyed)
            return;
        this._observe();
        const accelerator = this._configured();
        if (accelerator === null || !this._labels.has(accelerator) || !this._available)
            return;
        const state = this._gates.get(accelerator).state;
        // Registered and still free: keep the working binding untouched.
        if (this._registered && state === 'ready')
            return;
        // Settling without a binding: the gate calls configure() when the wait
        // ends. A binding still registered while settling may have been
        // dropped by Mutter when the other owner released its grab, so it is
        // removed below and added again after the wait.
        if (state === 'settling' && !this._registered)
            return;
        this.configure();
    }

    destroy() {
        if (this._destroyed)
            return;
        this._destroyed = true;
        for (const gate of this._gates.values())
            gate.destroy();
        this._gates.clear();
        this._drop();
        this._label = null;
        this._active = false;
    }
}
