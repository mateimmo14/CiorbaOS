// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14

// GNOME 46 matches system action tokens by prefix, without accent folding.
// Keep the built-in screenshot action and give it both spellings.
const SCREENSHOT_KEYWORDS = [
    'captură', 'captura', 'de', 'ecran',
    'înregistrare', 'inregistrare',
];

export function addScreenshotSearchKeywords(action) {
    if (!Array.isArray(action?.keywords))
        return null;

    const added = SCREENSHOT_KEYWORDS.filter(keyword => !action.keywords.includes(keyword));
    action.keywords.push(...added);
    return () => {
        action.keywords = action.keywords.filter(keyword => !added.includes(keyword));
    };
}
