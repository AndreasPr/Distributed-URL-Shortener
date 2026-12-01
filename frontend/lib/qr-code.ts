import { encode } from 'uqr';
export type Correction = 'L' | 'M' | 'Q' | 'H';
export type Matrix = boolean[][];
export const QUIET_ZONE = 4;
export const MAX_URL_LENGTH = 2048;
/** Thin encoder seam; no renderer, network or browser globals from the library. */
export function encodeMatrix(value: string, level: Correction): Matrix {
  return encode(value, { ecc: level, boostEcc: false, border: 0 }).data;
}
export function buildMatrix(value: string, level: Correction = 'M', encoder = encodeMatrix): Matrix {
  if (!value || value.length > MAX_URL_LENGTH || value !== value.trim()) throw new Error('A short URL of 1–2048 characters is required.');
  let url: URL;
  try { url = new URL(value); } catch { throw new Error('Configure an absolute HTTP or HTTPS short URL.'); }
  if (!['http:', 'https:'].includes(url.protocol) || !url.hostname || url.username || url.password) throw new Error('Use an HTTP or HTTPS URL without credentials.');
  if (!['L', 'M', 'Q', 'H'].includes(level)) throw new Error('Invalid error correction level.');
  const core = encoder(value, level);
  return Array.from({length: core.length + QUIET_ZONE * 2}, (_, y) =>
    Array.from({length: core.length + QUIET_ZONE * 2}, (_, x) => !!core[y - QUIET_ZONE]?.[x - QUIET_ZONE]));
}
export function luminance(color: string): number {
  if (!/^#[0-9a-f]{6}$/i.test(color)) throw new Error('Use a six-digit hex color.');
  const rgb = [1, 3, 5].map(i => parseInt(color.slice(i, i + 2), 16) / 255).map(v => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
  return rgb[0] * 0.2126 + rgb[1] * 0.7152 + rgb[2] * 0.0722;
}
export function contrastRatio(a: string, b: string): number {
  const x = luminance(a), y = luminance(b);
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
}
export function validColors(foreground: string, background: string): boolean {
  return luminance(foreground) < luminance(background) && contrastRatio(foreground, background) >= 4;
}
export function qrFilename(code: string, format: 'svg' | 'png', sample = false): string {
  return `${sample ? 'sample-' : ''}relaymark-qr-${code.replace(/[^A-Za-z0-9_-]/g, '') || 'link'}.${format}`;
}
export function renderSvg(matrix: Matrix, foreground = '#000000', background = '#ffffff'): string {
  if (!validColors(foreground, background)) throw new Error('Use a dark foreground and at least 4:1 contrast.');
  const cells = matrix.flatMap((row, y) => row.flatMap((dark, x) => dark ? [`<rect x="${x}" y="${y}" width="1" height="1"/>`] : [])).join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${matrix.length} ${matrix.length}" width="${matrix.length}" height="${matrix.length}" shape-rendering="crispEdges"><rect width="100%" height="100%" fill="${background}"/><g fill="${foreground}">${cells}</g></svg>`;
}
export function drawPng(canvas: HTMLCanvasElement, matrix: Matrix, size: 256 | 512 | 1024, foreground = '#000000', background = '#ffffff'): void {
  if (![256, 512, 1024].includes(size) || !validColors(foreground, background)) throw new Error('Invalid PNG size or colors.');
  const scale = Math.floor(size / matrix.length);
  if (scale < 1) throw new Error('Choose a larger PNG size.');
  canvas.width = canvas.height = size;
  const context = canvas.getContext('2d');
  if (!context) throw new Error('Canvas unavailable.');
  context.fillStyle = background; context.fillRect(0, 0, size, size);
  const offset = Math.floor((size - scale * matrix.length) / 2);
  context.fillStyle = foreground;
  matrix.forEach((row, y) => row.forEach((dark, x) => { if (dark) context.fillRect(offset + x * scale, offset + y * scale, scale, scale); }));
}
