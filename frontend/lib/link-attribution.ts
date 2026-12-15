export type CreatedVia = 'human' | 'api' | 'agent';
export type AttributionFilter = CreatedVia | 'unknown';
export type AttributionCounts = Record<AttributionFilter, number>;
export function originLabel(value: unknown): string {
  return value === 'human' ? 'Human' : value === 'api' ? 'API' : value === 'agent' ? 'Agent (self-reported)' : 'Unknown';
}
