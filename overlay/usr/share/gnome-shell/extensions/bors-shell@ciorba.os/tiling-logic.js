// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: 2026 mateimmo14

export const TILING_PRESETS = [
    {id: 'left-half', label: 'Jumătate stânga'},
    {id: 'right-half', label: 'Jumătate dreapta'},
    {id: 'top-half', label: 'Jumătate sus'},
    {id: 'bottom-half', label: 'Jumătate jos'},
    {id: 'quarter-tl', label: 'Sfert stânga-sus'},
    {id: 'quarter-tr', label: 'Sfert dreapta-sus'},
    {id: 'quarter-bl', label: 'Sfert stânga-jos'},
    {id: 'quarter-br', label: 'Sfert dreapta-jos'},
    {id: 'third-left', label: 'Treime stânga'},
    {id: 'third-center', label: 'Treime centru'},
    {id: 'third-right', label: 'Treime dreapta'},
];

export function tileRect(area, presetId) {
    if (!area || typeof area.x !== 'number' || typeof area.y !== 'number' ||
        typeof area.width !== 'number' || typeof area.height !== 'number')
        return null;

    const x = Math.round(area.x);
    const y = Math.round(area.y);
    const width = Math.round(area.width);
    const height = Math.round(area.height);

    const leftW = Math.floor(width / 2);
    const rightW = width - leftW;
    const topH = Math.floor(height / 2);
    const bottomH = height - topH;

    const third1End = Math.floor(width / 3);
    const third2End = Math.floor((2 * width) / 3);

    switch (presetId) {
    case 'left-half':
        return {x, y, width: leftW, height};
    case 'right-half':
        return {x: x + leftW, y, width: rightW, height};
    case 'top-half':
        return {x, y, width, height: topH};
    case 'bottom-half':
        return {x, y: y + topH, width, height: bottomH};
    case 'quarter-tl':
        return {x, y, width: leftW, height: topH};
    case 'quarter-tr':
        return {x: x + leftW, y, width: rightW, height: topH};
    case 'quarter-bl':
        return {x, y: y + topH, width: leftW, height: bottomH};
    case 'quarter-br':
        return {x: x + leftW, y: y + topH, width: rightW, height: bottomH};
    case 'third-left':
        return {x, y, width: third1End, height};
    case 'third-center':
        return {x: x + third1End, y, width: third2End - third1End, height};
    case 'third-right':
        return {x: x + third2End, y, width: width - third2End, height};
    default:
        return null;
    }
}
