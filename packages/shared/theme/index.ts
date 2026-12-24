import tokens from './tokens.json';

export const theme = tokens;

export const colors = tokens.colors;
export const typography = tokens.typography;
export const spacing = tokens.spacing;
export const radius = tokens.radius;
export const layout = tokens.layout;
export const elevation = tokens.elevation;
export const motion = tokens.motion;

export type Theme = typeof theme;
export type ColorToken = keyof typeof colors;
export type SpacingToken = keyof typeof spacing;
export type RadiusToken = keyof typeof radius;
export type TypographyToken = keyof typeof typography.scale;
