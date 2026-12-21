// Pure editor-shortcut state helpers. No GNOME imports, so the logic can be
// executed by tests with a controlled clock.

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
 * Decides when the editor shortcut may be registered after a conflict.
 *
 * evaluate(conflict) returns:
 *   'conflict' - another shortcut owns the combination now;
 *   'settling' - the conflict disappeared, but less than delayMs ago;
 *   'ready'    - no conflict, and none seen since the last quiet period.
 *
 * Every evaluation that sees a conflict cancels the pending wait. Every
 * evaluation without a conflict while settling restarts it, so the delay is
 * always counted from the last observed change. The settling state survives
 * the shortcut being switched off and on again in preferences; only a full
 * quiet period ends it. When the wait ends, onSettled() is called and the
 * caller evaluates again with fresh conflict data.
 */
export class ShortcutSettleGate {
    constructor({delayMs = SHORTCUT_RELEASE_DELAY_MS, schedule, cancel, onSettled}) {
        this._delayMs = delayMs;
        this._schedule = schedule;
        this._cancel = cancel;
        this._onSettled = onSettled;
        this._settling = false;
        this._timerId = 0;
        this._destroyed = false;
    }

    get settling() {
        return this._settling;
    }

    evaluate(conflict) {
        if (this._destroyed)
            return conflict ? 'conflict' : 'ready';
        if (conflict) {
            this._cancelTimer();
            this._settling = true;
            return 'conflict';
        }
        if (!this._settling)
            return 'ready';
        this._cancelTimer();
        this._timerId = this._schedule(this._delayMs, () => {
            this._timerId = 0;
            if (this._destroyed)
                return;
            this._settling = false;
            this._onSettled();
        });
        return 'settling';
    }

    _cancelTimer() {
        if (this._timerId !== 0) {
            this._cancel(this._timerId);
            this._timerId = 0;
        }
    }

    destroy() {
        this._cancelTimer();
        this._destroyed = true;
        this._settling = false;
        this._onSettled = () => {};
    }
}
