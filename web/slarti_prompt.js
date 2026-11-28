// Prompt Writer · slarti-prompt: copy of slarti-prompt v1.0.0 (web/js/slarti_prompt.js) for node PromptWriterSlartiPrompt.

const { app } = window.comfyAPI.app;

const NODE_TYPE = "PromptWriterSlartiPrompt";
const DYNAMIC_COMBOS = ["inserts_before", "inserts_middle", "inserts_after"];
const NEW_NODE_DEFAULTS = { inserts_middle: "1" };
const CONTROL_PROP = "seed_control_when_on";

const findWidget = (node, name) => node.widgets?.find((w) => w.name === name);

// Tint layered over the theme's input background, so it works in dark and light themes.
const INSERT_TINT = "rgba(70, 130, 180, 0.30)";
const INSERT_FIELD = /\.(before|middle|after)_\d+$/;

function colorInserts(node) {
    for (const w of node.widgets ?? []) {
        if (!INSERT_FIELD.test(w?.name ?? "")) continue;
        const el = w.element ?? w.inputEl;
        if (!el?.style || el.__slartiTinted) continue;
        el.__slartiTinted = true;
        el.style.backgroundImage = `linear-gradient(${INSERT_TINT}, ${INSERT_TINT})`;
    }
}

// ---------------------------------------------------------------------------
// 1) Keep insert texts when the number of inserts changes.
//    ComfyUI's dynamic combo rebuilds its child widgets on every value change,
//    which would wipe what you typed. We remember the child values per node and
//    put them back after the rebuild.
// ---------------------------------------------------------------------------

const isChildWidget = (w) => typeof w?.name === "string" && w.name.includes(".");

function memory(node) {
    if (!node.__slartiMemory) node.__slartiMemory = {};
    return node.__slartiMemory;
}

function remember(node) {
    const mem = memory(node);
    for (const w of node.widgets ?? []) {
        if (isChildWidget(w)) mem[w.name] = w.value;
    }
}

function recall(node, known) {
    const mem = memory(node);
    for (const w of node.widgets ?? []) {
        if (!isChildWidget(w) || known.has(w) || w.__slartiRecalled) continue;
        w.__slartiRecalled = true;
        if (w.name in mem && mem[w.name] !== undefined && w.value !== mem[w.name]) {
            w.value = mem[w.name];
        }
    }
}

function findValueDescriptor(obj) {
    let p = obj;
    while (p) {
        const d = Object.getOwnPropertyDescriptor(p, "value");
        if (d) return d;
        p = Object.getPrototypeOf(p);
    }
    return null;
}

function hookInsertCombo(node, combo) {
    if (!combo || combo.__slartiHooked) return;
    const desc = findValueDescriptor(combo);
    if (!desc || typeof desc.set !== "function") return;
    combo.__slartiHooked = true;
    Object.defineProperty(combo, "value", {
        configurable: true,
        enumerable: desc.enumerable ?? true,
        get() {
            return desc.get ? desc.get.call(this) : undefined;
        },
        set(v) {
            if (app.configuringGraph) {
                desc.set.call(this, v);
                setTimeout(() => colorInserts(node), 0);
                return;
            }
            remember(node);
            const known = new Set(node.widgets ?? []);
            desc.set.call(this, v);
            recall(node, known);
            colorInserts(node);
            setTimeout(() => {
                recall(node, known);
                colorInserts(node);
                node.setDirtyCanvas?.(true, true);
            }, 0);
        },
    });
}

// ---------------------------------------------------------------------------
// 2) Wildcards off  =>  seed and "control after generate" are hidden and the
//    control is forced to "fixed", so no new seed can ever be generated.
//    Switching back on restores the previous control mode.
// ---------------------------------------------------------------------------

function seedControl(node) {
    const seed = findWidget(node, "seed");
    const linked = seed?.linkedWidgets?.find((w) => w.name === "control_after_generate");
    return linked ?? findWidget(node, "control_after_generate");
}

function applyWildcardState(node) {
    const toggle = findWidget(node, "wildcards");
    const seed = findWidget(node, "seed");
    const control = seedControl(node);
    if (!toggle || !seed) return;

    node.properties ??= {};
    const on = toggle.value !== false;

    if (control) {
        if (on) {
            const prev = node.properties[CONTROL_PROP];
            if (prev && control.value === "fixed") control.value = prev;
        } else if (control.value !== "fixed") {
            node.properties[CONTROL_PROP] = control.value;
            control.value = "fixed";
        }
    }

    const hidden = !on;
    let changed = seed.hidden !== hidden || (control && control.hidden !== hidden);
    seed.hidden = hidden;
    if (control) control.hidden = hidden;

    if (changed) {
        const minH = node.computeSize?.()[1];
        if (minH) node.setSize([node.size[0], minH]);
        node.setDirtyCanvas?.(true, true);
    }
}

function hookWildcardToggle(node) {
    const toggle = findWidget(node, "wildcards");
    if (!toggle || toggle.__slartiHooked) return;
    toggle.__slartiHooked = true;
    const orig = toggle.callback;
    toggle.callback = function (...args) {
        const r = orig?.apply(this, args);
        applyWildcardState(node);
        return r;
    };
}

// ---------------------------------------------------------------------------

app.registerExtension({
    name: "promptwriter.slarti_prompt",
    nodeCreated(node) {
        if (node?.comfyClass !== NODE_TYPE) return;

        for (const name of DYNAMIC_COMBOS) hookInsertCombo(node, findWidget(node, name));
        hookWildcardToggle(node);

        if (!app.configuringGraph) {
            for (const [name, value] of Object.entries(NEW_NODE_DEFAULTS)) {
                const w = findWidget(node, name);
                if (w && w.value !== value) w.value = value;
            }
        }

        const onConfigure = node.onConfigure;
        node.onConfigure = function (...args) {
            const r = onConfigure?.apply(this, args);
            setTimeout(() => {
                applyWildcardState(node);
                colorInserts(node);
            }, 0);
            return r;
        };
        setTimeout(() => {
            applyWildcardState(node);
            colorInserts(node);
        }, 0);
    },
});
