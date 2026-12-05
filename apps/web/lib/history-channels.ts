// The latest declaration describes current channels, not historical installations.
// Keep any recorded channel visible even when today's declaration omits it.
const measurements = [
  { channel: 'voltage_v', field: 'voltage_mv', label: 'voltage', metric: 'voltage' },
  { channel: 'current_a', field: 'current_ma', label: 'current', metric: 'current' },
  { channel: 'power_w', field: 'real_power_mw', label: 'real power', metric: 'power' },
  { channel: 'energy_kwh_cum', field: 'import_mwh', label: 'cumulative energy', metric: null },
] as const;

type Metric = 'voltage' | 'current' | 'power';
type HistoryReading = Record<string, unknown>;

export function historyChannels(manifest: unknown, readings: HistoryReading[]) {
  const channels = manifest && typeof manifest === 'object' && !Array.isArray(manifest)
    ? (manifest as { channels?: unknown }).channels : null;
  const known = channels !== null && typeof channels === 'object' && !Array.isArray(channels);
  const declared = (name: string) => known && Object.prototype.hasOwnProperty.call(channels, name);
  const hasReading = (field: string) => readings.some(row => typeof row[field] === 'number' && Number.isFinite(row[field]));
  const visible = measurements.filter(item => !known || declared(item.channel) || hasReading(item.field));
  return {
    known,
    missing: known ? measurements.filter(item => !declared(item.channel)).map(item => item.label) : [],
    fields: visible.map(item => item.field),
    metrics: visible.flatMap(item => item.metric ? [item.metric as Metric] : []),
  };
}
