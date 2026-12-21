// Executes the production editor-shortcut logic (shortcut-state.js) against
// a simulated GNOME with a manual clock. Runs under GJS (`gjs -m`) and Node;
// prints one line per passed case and throws on the first failure.
import {
    EditorShortcutController,
    SHORTCUT_RELEASE_DELAY_MS,
    ShortcutSettleGate,
    normalizeAccelerator,
} from '../../gnome-extension/copypastebin@kozlowska-anna.github.io/shortcut-state.js';

const out = globalThis.print ?? (line => console.log(line));
const DELAY = SHORTCUT_RELEASE_DELAY_MS;
const ACCEL = '<Super><Shift>e';

class ManualClock {
    constructor() {
        this.now = 0;
        this.nextId = 1;
        this.timers = new Map();
    }

    schedule(delayMs, callback) {
        const id = this.nextId++;
        this.timers.set(id, {at: this.now + delayMs, callback});
        return id;
    }

    cancel(id) {
        if (!this.timers.delete(id))
            throw new Error(`cancelled unknown or finished timer ${id}`);
    }

    advance(ms) {
        const target = this.now + ms;
        for (;;) {
            let next = null;
            for (const [id, timer] of this.timers) {
                if (timer.at <= target && (next === null || timer.at < next[1].at ||
                    (timer.at === next[1].at && id < next[0])))
                    next = [id, timer];
            }
            if (next === null)
                break;
            this.timers.delete(next[0]);
            this.now = next[1].at;
            next[1].callback();
        }
        this.now = target;
    }
}

/**
 * Simulated GNOME around the real controller, wired the way extension.js
 * wires it:
 * - the preference ('open-editor') calls controller.configure();
 * - every settings change calls observe() synchronously and schedules one
 *   coalesced idle callback to environmentChanged(), like
 *   ShortcutConflictMonitor; queued changes leave that idle pending;
 * - a new controller (extension enabled) starts with a full wait, so worlds
 *   are settled first unless settled: false;
 * - the other owner's grab is really released grabReleaseLag ms after its
 *   setting disappears; a binding registered earlier is silently lost,
 *   as observed LIVE in Mutter;
 * - Mutter may refuse a registration (mutterRefuses).
 */
class World {
    constructor({
        grabReleaseLag = 300,
        available = true,
        enabled = true,
        settled = true,
        clock = null,
        conflict = false,
        releasedAt = -Infinity,
    } = {}) {
        this.clock = clock ?? new ManualClock();
        this.grabReleaseLag = grabReleaseLag;
        this.enabled = enabled;
        this.conflict = conflict;
        this.releasedAt = releasedAt;
        this.bindingAddedAt = null;
        this.registrations = 0;
        this.unregistrations = 0;
        this.mutterRefuses = false;
        this.idleId = 0;
        this.controller = new EditorShortcutController({
            labels: new Map([[ACCEL, 'Super+Shift+E']]),
            delayMs: DELAY,
            schedule: (ms, cb) => this.clock.schedule(ms, cb),
            cancel: id => this.clock.cancel(id),
            configured: () => (this.enabled ? ACCEL : null),
            isTaken: accelerator => accelerator === ACCEL && this.conflict,
            register: () => {
                if (this.mutterRefuses)
                    return false;
                if (this.bindingAddedAt !== null)
                    throw new Error('double registration');
                this.bindingAddedAt = this.clock.now;
                this.registrations++;
                return true;
            },
            unregister: () => {
                if (this.bindingAddedAt === null)
                    throw new Error('unregister without binding');
                this.bindingAddedAt = null;
                this.unregistrations++;
            },
            onChanged: () => {},
        });
        if (available)
            this.controller.setAvailable(true);
        if (settled)
            this.clock.advance(DELAY);
    }

    settingsChanged() {
        this.controller.observe();
        if (this.idleId !== 0)
            return;
        this.idleId = this.clock.schedule(0, () => {
            this.idleId = 0;
            this.controller.environmentChanged();
        });
    }

    // queued: the coalesced idle has not run yet when this returns.
    addConflict({queued = false} = {}) {
        this.conflict = true;
        this.settingsChanged();
        if (!queued)
            this.clock.advance(0);
    }

    removeConflict({queued = false} = {}) {
        // Removing a shortcut that is not there releases no grab.
        if (this.conflict)
            this.releasedAt = this.clock.now + this.grabReleaseLag;
        this.conflict = false;
        this.settingsChanged();
        if (!queued)
            this.clock.advance(0);
    }

    unrelatedSettingChange() {
        this.settingsChanged();
        this.clock.advance(0);
    }

    destroy() {
        if (this.idleId !== 0) {
            this.clock.cancel(this.idleId);
            this.idleId = 0;
        }
        this.controller.destroy();
    }

    setEnabled(enabled) {
        this.enabled = enabled;
        this.controller.configure();
    }

    label() {
        const c = this.controller;
        if (c.label === null)
            return 'off';
        return c.active ? 'active' : 'unavailable';
    }

    // The key works only if the binding was added after the real release.
    works() {
        return this.bindingAddedAt !== null && this.bindingAddedAt >= this.releasedAt;
    }

    assertConsistent(name) {
        const active = this.label() === 'active';
        if (active !== this.works()) {
            throw new Error(`${name}: label=${this.label()} works=${this.works()} ` +
                `added=${this.bindingAddedAt} released=${this.releasedAt} now=${this.clock.now}`);
        }
        if (this.controller.registered !== (this.bindingAddedAt !== null))
            throw new Error(`${name}: controller and Mutter disagree about the binding`);
    }
}

function check(condition, message) {
    if (!condition)
        throw new Error(message);
}

const cases = {
    'no conflict registers at once'() {
        const w = new World();
        check(w.label() === 'active', 'expected active');
        w.assertConsistent('start');
    },

    'nothing is registered before the backend is available'() {
        const w = new World({available: false});
        check(w.registrations === 0, 'no registration');
        w.controller.setAvailable(true);
        check(w.label() === 'active', 'active once available');
    },

    'conflict reported unavailable and never registered'() {
        const w = new World();
        w.addConflict();
        check(w.label() === 'unavailable', 'expected unavailable');
        w.clock.advance(5 * DELAY);
        check(w.label() === 'unavailable', 'still unavailable while conflict lasts');
        check(w.registrations === 1 && w.unregistrations === 1, 'binding dropped once');
        w.assertConsistent('conflict');
    },

    'released conflict registers only after the delay'() {
        const w = new World();
        w.addConflict();
        w.removeConflict();
        check(w.label() === 'unavailable', 'unavailable right after release');
        w.clock.advance(DELAY - 1);
        check(w.label() === 'unavailable', 'unavailable before delay');
        w.assertConsistent('before delay');
        w.clock.advance(1);
        check(w.label() === 'active', 'active after delay');
        w.assertConsistent('after delay');
    },

    'conflict returning cancels the wait'() {
        const w = new World();
        w.addConflict();
        w.removeConflict();
        w.clock.advance(400);
        w.addConflict();
        w.clock.advance(5 * DELAY);
        check(w.label() === 'unavailable', 'returned conflict keeps it unavailable');
        check(w.clock.timers.size === 0, 'no pending wait while conflict is back');
        w.assertConsistent('returned');
    },

    'flapping conflict counts the delay from the last release'() {
        const w = new World();
        w.addConflict();
        w.removeConflict();
        w.clock.advance(900);
        w.addConflict();
        w.clock.advance(50);
        w.removeConflict();
        w.clock.advance(100);
        check(w.label() === 'unavailable', 'no registration 100 ms after last release');
        w.assertConsistent('100 ms after last release');
        w.clock.advance(DELAY - 100);
        check(w.label() === 'active', 'active a full delay after last release');
        w.assertConsistent('full delay after last release');
    },

    'toggling the preference does not skip the wait'() {
        const w = new World();
        w.addConflict();
        w.removeConflict();
        w.clock.advance(100);
        w.setEnabled(false);
        check(w.label() === 'off', 'off');
        w.setEnabled(true);
        check(w.label() === 'unavailable', 're-enabling still waits');
        w.assertConsistent('re-enabled during wait');
        w.clock.advance(DELAY);
        check(w.label() === 'active', 'active after the wait');
        w.assertConsistent('after wait');
    },

    // Codex review of d98a920: conflict returns and disappears while the
    // preference is off; the first wait must not register 60 ms after the
    // last release.
    'conflict flapping while the preference is off is still tracked'() {
        const w = new World();
        w.addConflict();
        w.removeConflict();             // +0, wait until +1000
        w.clock.advance(100);
        w.setEnabled(false);            // +100
        w.clock.advance(800);
        w.addConflict();                // +900
        w.clock.advance(50);
        w.removeConflict();             // +950, real release at +1250
        w.clock.advance(60);
        w.setEnabled(true);             // +1010
        check(w.label() === 'unavailable', 'still waiting after re-enable');
        w.assertConsistent('re-enabled 60 ms after last release');
        w.clock.advance(DELAY);
        check(w.label() === 'active', 'active a full delay after the last release');
        w.assertConsistent('after the full delay');
    },

    'conflict arising and ending entirely while off is waited for'() {
        const w = new World({enabled: false});
        w.addConflict();
        w.clock.advance(200);
        w.removeConflict();
        w.clock.advance(100);
        w.setEnabled(true);
        check(w.label() === 'unavailable', 'waits although the conflict ended while off');
        w.clock.advance(DELAY);
        check(w.label() === 'active', 'active after the wait');
        w.assertConsistent('after wait');
    },

    'preference off across the whole wait then on registers at once'() {
        const w = new World();
        w.addConflict();
        w.removeConflict();
        w.setEnabled(false);
        w.clock.advance(2 * DELAY);
        check(w.registrations === 1, 'no registration while off');
        w.setEnabled(true);
        check(w.label() === 'active', 'quiet period passed while off');
        w.assertConsistent('on after quiet period');
    },

    // Codex review of d98a920: unrelated settings changes must neither
    // restart nor shorten the wait.
    'unrelated settings changes do not postpone registration'() {
        const w = new World();
        w.addConflict();
        w.removeConflict();
        const start = w.clock.now;
        for (let i = 0; i < 100; i++) {
            w.clock.advance(DELAY * 0.8);
            w.unrelatedSettingChange();
            if (w.clock.now - start >= DELAY)
                check(w.label() === 'active', `active ${w.clock.now - start} ms after release`);
            w.assertConsistent(`unrelated change ${i}`);
        }
        check(w.registrations === 2, 'registered once after the conflict, kept afterwards');
    },

    'unrelated settings change never shortens the wait'() {
        const w = new World();
        w.addConflict();
        w.removeConflict();
        w.clock.advance(10);
        w.unrelatedSettingChange();
        w.clock.advance(DELAY - 20);
        check(w.label() === 'unavailable', 'still waiting');
        w.clock.advance(10);
        check(w.label() === 'active', 'active exactly after the delay');
    },

    'refused registration is shown unavailable and retried on the next change'() {
        const w = new World({available: false});
        w.mutterRefuses = true;
        w.controller.setAvailable(true);
        w.clock.advance(DELAY);
        check(w.label() === 'unavailable', 'refused registration is not active');
        w.assertConsistent('refused');
        w.mutterRefuses = false;
        w.unrelatedSettingChange();
        check(w.label() === 'active', 'retried after a settings change');
        w.assertConsistent('retried');
    },

    'destroy cancels waits and removes the binding'() {
        const w = new World();
        w.controller.destroy();
        check(w.bindingAddedAt === null, 'binding removed on destroy');
        const v = new World();
        v.addConflict();
        v.removeConflict();
        v.controller.destroy();
        check(v.clock.timers.size === 0, 'no timer left after destroy');
        const before = v.registrations;
        v.clock.advance(5 * DELAY);
        v.controller.configure();
        v.controller.environmentChanged();
        check(v.registrations === before, 'no registration after destroy');
    },

    'at most one pending wait under any sequence'() {
        const w = new World();
        let seed = 7;
        const random = () => {
            seed = (seed * 1103515245 + 12345) % 2147483648;
            return seed / 2147483648;
        };
        for (let i = 0; i < 2000; i++) {
            const r = random();
            const queued = random() < 0.3;
            if (r < 0.25)
                w.addConflict({queued});
            else if (r < 0.5)
                w.removeConflict({queued});
            else if (r < 0.6)
                w.setEnabled(!w.enabled);
            else if (r < 0.7)
                w.unrelatedSettingChange();
            w.clock.advance(Math.floor(random() * 700));
            check(w.clock.timers.size <= 1, `timers=${w.clock.timers.size} at step ${i}`);
            w.assertConsistent(`random step ${i}`);
        }
    },

    'gate starts the wait only on a conflict-to-free transition'() {
        const clock = new ManualClock();
        let settled = 0;
        const gate = new ShortcutSettleGate({
            delayMs: DELAY,
            schedule: (ms, cb) => clock.schedule(ms, cb),
            cancel: id => clock.cancel(id),
            onSettled: () => settled++,
        });
        gate.observe(false);
        check(gate.state === 'ready' && !gate.pending, 'free stays ready');
        gate.observe(true);
        gate.observe(true);
        check(gate.state === 'conflict' && !gate.pending, 'conflict without wait');
        gate.observe(false);
        check(gate.state === 'settling' && gate.pending, 'transition starts the wait');
        clock.advance(500);
        gate.observe(false);
        clock.advance(500);
        check(gate.state === 'ready' && settled === 1, 'confirmation did not restart');
    },

    // Codex review of 3b31c7c: a conflict that appears and disappears before
    // the coalesced notification runs must still be seen.
    'conflict flicker inside one coalesced notification is not missed'() {
        const w = new World();
        w.addConflict();
        w.removeConflict();             // +0, wait until +1000
        w.clock.now += 900;
        w.addConflict({queued: true});  // +900, idle not run yet
        w.clock.now += 50;
        w.removeConflict({queued: true}); // +950, real release at +1250
        w.clock.advance(60);            // idle and the old deadline pass
        check(w.label() === 'unavailable', 'still waiting after the flicker');
        w.assertConsistent('after flicker');
        w.clock.advance(DELAY);
        check(w.label() === 'active', 'active a full delay after the last release');
        w.assertConsistent('after the full delay');
    },

    'registered binding is re-added after a conflict flicker'() {
        const w = new World();
        check(w.label() === 'active', 'starts active');
        w.addConflict({queued: true});
        w.removeConflict({queued: true});
        w.clock.advance(0);
        check(w.label() === 'unavailable', 'possibly dropped binding not shown active');
        w.assertConsistent('after flicker');
        w.clock.advance(DELAY);
        check(w.label() === 'active', 'binding added again after the wait');
        check(w.registrations === 2 && w.unregistrations === 1, 'one fresh binding');
        w.assertConsistent('re-added');
    },

    'startup waits a full delay before the first registration'() {
        const w = new World({settled: false});
        check(w.label() === 'unavailable', 'unavailable right after enable');
        w.assertConsistent('enable');
        w.clock.advance(DELAY - 1);
        check(w.registrations === 0, 'no registration before the delay');
        w.clock.advance(1);
        check(w.label() === 'active', 'active after the startup wait');
        w.assertConsistent('after startup wait');
    },

    // Codex review of 3b31c7c: disable() and enable() during a wait.
    'extension re-enabled during a wait does not register early'() {
        const w = new World();
        w.addConflict();
        w.removeConflict();
        w.clock.advance(60);
        w.destroy();
        check(w.bindingAddedAt === null && w.clock.timers.size === 0, 'clean disable');
        const again = new World({
            clock: w.clock,
            settled: false,
            releasedAt: w.releasedAt,
        });
        check(again.label() === 'unavailable', 'new controller waits');
        again.assertConsistent('re-enabled');
        again.clock.advance(DELAY);
        check(again.label() === 'active', 'active after the wait');
        again.assertConsistent('after the wait');
    },

    'accelerator normalization'() {
        const wanted = normalizeAccelerator('<Super><Shift>e');
        const same = ['<Shift><Super>E', '<Mod4><Shift>e', '<super><shift>e',
            ' <Super><Shift>e ', '<Super><Super><Shift>e'];
        const different = ['<Super>e', '<Primary><Super><Shift>e', '<Shift>e',
            '<Super><Shift>r', '<Super><Alt>e'];
        const invalid = ['', 'disabled<', '<Super><Shift>', '<Super><Shift>e<',
            '<Super> <Shift>e', null, undefined, 7, ['<Super><Shift>e']];
        for (const value of same)
            check(normalizeAccelerator(value) === wanted, `same: ${value}`);
        for (const value of different)
            check(normalizeAccelerator(value) !== wanted, `different: ${value}`);
        for (const value of invalid)
            check(normalizeAccelerator(value) === null, `invalid: ${JSON.stringify(value)}`);
        check(normalizeAccelerator('<Ctrl>a') === normalizeAccelerator('<Primary>A'),
            'ctrl and primary alias');
        check(normalizeAccelerator('<Alt>a') === normalizeAccelerator('<Mod1>a'),
            'alt and mod1 alias');
    },
};

for (const [name, run] of Object.entries(cases)) {
    run();
    out(`ok ${name}`);
}
out(`passed ${Object.keys(cases).length}`);
