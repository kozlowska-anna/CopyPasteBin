// Executes the editor-shortcut state machine with a manual clock.
// Runs under GJS (`gjs -m`) and Node; prints one line per passed case and
// throws on the first failure.
import {
    ShortcutSettleGate,
    normalizeAccelerator,
} from '../../gnome-extension/copypastebin@kozlowska-anna.github.io/shortcut-state.js';

const out = globalThis.print ?? (line => console.log(line));
const DELAY = 1000;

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
                if (timer.at <= target && (next === null || timer.at < next[1].at))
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
 * Minimal model of the extension around the gate: an enabled/disabled
 * preference, the conflict seen in GNOME settings, and the moment the other
 * owner's grab is really released (releasedAt). A registration made before
 * releasedAt + grabReleaseLag is lost, as observed LIVE in Mutter.
 */
class Harness {
    constructor({grabReleaseLag = 300} = {}) {
        this.clock = new ManualClock();
        this.grabReleaseLag = grabReleaseLag;
        this.enabled = true;
        this.conflict = false;
        this.releasedAt = -Infinity;
        this.registeredAt = null;
        this.registrations = 0;
        this.label = 'off';
        this.gate = new ShortcutSettleGate({
            delayMs: DELAY,
            schedule: (ms, cb) => this.clock.schedule(ms, cb),
            cancel: id => this.clock.cancel(id),
            onSettled: () => this.configure(),
        });
        this.configure();
    }

    configure() {
        this.registeredAt = null;
        if (!this.enabled) {
            this.label = 'off';
            return;
        }
        const state = this.gate.evaluate(this.conflict);
        if (state !== 'ready') {
            this.label = 'unavailable';
            return;
        }
        this.registeredAt = this.clock.now;
        this.registrations++;
        this.label = 'active';
    }

    environmentChanged() {
        if (!this.enabled)
            return;
        if (this.registeredAt !== null && !this.conflict)
            return;
        this.configure();
    }

    addConflict() {
        this.conflict = true;
        this.environmentChanged();
    }

    removeConflict() {
        this.conflict = false;
        this.releasedAt = this.clock.now + this.grabReleaseLag;
        this.environmentChanged();
    }

    setEnabled(enabled) {
        this.enabled = enabled;
        this.configure();
    }

    // The binding works only if it was registered after the other owner had
    // really released the grab.
    works() {
        return this.registeredAt !== null &&
            this.registeredAt >= this.releasedAt;
    }

    assertConsistent(name) {
        const active = this.label === 'active';
        if (active !== this.works())
            throw new Error(`${name}: label=${this.label} works=${this.works()} at ${this.clock.now}`);
    }
}

function check(condition, message) {
    if (!condition)
        throw new Error(message);
}

const cases = {
    'no conflict registers at once'() {
        const h = new Harness();
        check(h.label === 'active', 'expected active');
        h.assertConsistent('start');
    },

    'conflict reported unavailable and never registered'() {
        const h = new Harness();
        h.addConflict();
        check(h.label === 'unavailable', 'expected unavailable');
        h.clock.advance(5 * DELAY);
        check(h.label === 'unavailable', 'still unavailable while conflict lasts');
        h.assertConsistent('conflict');
    },

    'released conflict registers only after the delay'() {
        const h = new Harness();
        h.addConflict();
        h.removeConflict();
        check(h.label === 'unavailable', 'unavailable right after release');
        h.clock.advance(DELAY - 1);
        check(h.label === 'unavailable', 'unavailable before delay');
        h.clock.advance(1);
        check(h.label === 'active', 'active after delay');
        h.assertConsistent('after delay');
    },

    'conflict returning cancels the wait'() {
        const h = new Harness();
        h.addConflict();
        h.removeConflict();
        h.clock.advance(400);
        h.addConflict();
        h.clock.advance(5 * DELAY);
        check(h.label === 'unavailable', 'returned conflict keeps it unavailable');
        check(h.registrations === 1, 'no registration while conflict is back');
        h.assertConsistent('returned');
    },

    'flapping conflict counts the delay from the last release'() {
        const h = new Harness();
        h.addConflict();
        h.removeConflict();
        h.clock.advance(900);
        h.addConflict();
        h.clock.advance(50);
        h.removeConflict();
        // The first wait would have ended at t=1000 (50 ms after the last
        // release); the new one must end at t=950 + DELAY.
        h.clock.advance(100);
        check(h.label === 'unavailable', 'no registration 100 ms after last release');
        h.assertConsistent('100 ms after last release');
        h.clock.advance(DELAY - 100);
        check(h.label === 'active', 'active a full delay after last release');
        h.assertConsistent('full delay after last release');
    },

    'toggling the preference does not skip the wait'() {
        const h = new Harness();
        h.addConflict();
        h.removeConflict();
        h.clock.advance(100);
        h.setEnabled(false);
        check(h.label === 'off', 'off');
        h.setEnabled(true);
        check(h.label === 'unavailable', 're-enabling still waits');
        h.assertConsistent('re-enabled during wait');
        h.clock.advance(DELAY);
        check(h.label === 'active', 'active after the wait');
        h.assertConsistent('after wait');
    },

    'preference off across the whole wait then on registers at once'() {
        const h = new Harness();
        h.addConflict();
        h.removeConflict();
        h.setEnabled(false);
        h.clock.advance(2 * DELAY);
        h.setEnabled(true);
        check(h.label === 'active', 'quiet period passed while off');
        h.assertConsistent('on after quiet period');
    },

    'unrelated settings change during wait restarts it, never shortens it'() {
        const h = new Harness();
        h.addConflict();
        h.removeConflict();
        h.clock.advance(800);
        h.environmentChanged();
        h.clock.advance(300);
        check(h.label === 'unavailable', 'restarted wait not finished');
        h.clock.advance(DELAY);
        check(h.label === 'active', 'active after restarted wait');
        h.assertConsistent('restarted');
    },

    'destroy cancels the pending wait'() {
        const h = new Harness();
        h.addConflict();
        h.removeConflict();
        h.gate.destroy();
        check(h.clock.timers.size === 0, 'no timer left after destroy');
        const before = h.registrations;
        h.clock.advance(5 * DELAY);
        check(h.registrations === before, 'no registration after destroy');
    },

    'conflict appearing while registered unregisters'() {
        const h = new Harness();
        h.addConflict();
        check(h.registeredAt === null, 'binding removed');
        check(h.label === 'unavailable', 'unavailable');
    },

    'at most one pending timer'() {
        const h = new Harness();
        h.addConflict();
        for (let i = 0; i < 20; i++) {
            h.removeConflict();
            h.clock.advance(10);
            if (i % 3 === 0)
                h.setEnabled(i % 2 === 0);
            check(h.clock.timers.size <= 1, `timers=${h.clock.timers.size}`);
        }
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
