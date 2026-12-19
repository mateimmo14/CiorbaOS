// SPDX-License-Identifier: PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: 2026 mateimmo14

export const PRESETS = [
    {name: 'Programare', apps: [
        ['kitty.desktop', 'Oala'],
        ['org.gnome.TextEditor.desktop', 'Lingura'],
        ['org.gnome.Nautilus.desktop', 'Cămara'],
    ]},
    {name: 'Birou', apps: [
        ['org.gnome.TextEditor.desktop', 'Lingura'],
        ['org.gnome.Calculator.desktop', 'Abac'],
        ['org.gnome.Nautilus.desktop', 'Cămara'],
    ]},
    {name: 'Lectură', apps: [
        ['org.gnome.Epiphany.desktop', 'Gustă'],
        ['org.gnome.Evince.desktop', 'Rețetar'],
    ]},
];

function hasWindowOn(app, workspace) {
    return app.get_windows().some(window =>
        window.is_on_all_workspaces() || window.get_workspace() === workspace);
}

// Use a workspace GNOME already provides. Keep the user's static or dynamic
// layout and let each app handle its native new-window request.
export function openPreset(preset, manager, lookupApp, time, onLaunchError) {
    const skipped = [];
    const installed = [];
    for (const [id, name] of preset.apps) {
        const app = lookupApp(id);
        if (app)
            installed.push({app, name});
        else
            skipped.push(name);
    }
    if (!installed.length)
        return skipped;

    const active = manager.get_active_workspace();
    const workspaces = [active];
    for (let i = 0; i < manager.n_workspaces; i++) {
        const workspace = manager.get_workspace_by_index(i);
        if (workspace && workspace !== active)
            workspaces.push(workspace);
    }
    const workspace = workspaces.find(ws => installed.every(({app}) => hasWindowOn(app, ws)))
        ?? workspaces.find(ws => ws.list_windows().every(window => window.is_on_all_workspaces()))
        ?? active;

    const toLaunch = installed.filter(({app, name}) => {
        if (hasWindowOn(app, workspace))
            return false;
        if (app.can_open_new_window())
            return true;
        skipped.push(name);
        return false;
    });
    if (skipped.length === preset.apps.length)
        return skipped;

    if (workspace !== active)
        workspace.activate(time);
    for (const {app, name} of toLaunch) {
        try {
            app.open_new_window(workspace.index());
        } catch (error) {
            skipped.push(name);
            onLaunchError(error, name);
        }
    }
    return skipped;
}
