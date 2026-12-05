import { test, expect } from '@playwright/test';
import { historyChannels } from '../lib/history-channels';

test('history channels preserve unknown declarations and historical observations', () => {
  const unknown = historyChannels(null, []);
  expect(unknown.known).toBe(false);
  expect(unknown.metrics).toEqual(['voltage', 'current', 'power']);
  expect(unknown.missing).toEqual([]);
  expect(historyChannels({ channels: null }, []).known).toBe(false);
  const currentOnly = { channels: { current_a: { unit: 'A' }, heartbeat: { unit: 'timestamp' } } };
  const selected = historyChannels(currentOnly, [{ current_ma: 0, voltage_mv: null }]);
  expect(selected.metrics).toEqual(['current']);
  expect(selected.fields).toEqual(['current_ma']);
  expect(selected.missing).toEqual(['voltage', 'real power', 'cumulative energy']);
  const old = historyChannels(currentOnly, [{ voltage_mv: 230000, real_power_mw: 0, import_mwh: 0 }]);
  expect(old.metrics).toEqual(['voltage', 'current', 'power']);
  expect(old.fields).toEqual(['voltage_mv', 'current_ma', 'real_power_mw', 'import_mwh']);
  expect(old.missing).toEqual(selected.missing);
  expect(historyChannels({ channels: { heartbeat: {} } }, []).metrics).toEqual([]);
});
