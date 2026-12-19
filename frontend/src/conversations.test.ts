import { afterEach, expect, test, vi } from 'vitest';
import { activityTime, conversationDraft } from './conversations';

afterEach(() => vi.unstubAllGlobals());

test('recent activity uses local calendar days across midnight and new year', () => {
  const now = new Date(2026, 0, 1, 0, 5);
  expect(activityTime(now.getTime() / 1000, now)).toBe('00:05');
  expect(activityTime(new Date(2025, 11, 31, 23, 59).getTime() / 1000, now)).toBe('昨天');
  expect(activityTime(new Date(2025, 11, 30).getTime() / 1000, now)).toBe('2025年12月30日');
  expect(activityTime(now.getTime() / 1000, new Date(2026, 0, 3))).toBe('1月1日');
});

test('a draft belongs to one account, space, channel and conversation mode', () => {
  const items = new Map<string, string>();
  vi.stubGlobal('sessionStorage', {
    getItem: (key: string) => items.get(key),
    setItem: (key: string, value: string) => items.set(key, value),
    removeItem: (key: string) => items.delete(key),
  });
  const draft = conversationDraft('owner', 'one', 'yan');
  draft.save('想聊聊摄影');
  expect(conversationDraft('owner', 'one', 'yan').read()).toBe('想聊聊摄影');
  expect(conversationDraft('guest', 'one', 'yan').read()).toBe('');
  expect(conversationDraft('owner', 'two', 'yan').read()).toBe('');
  expect(conversationDraft('owner', 'one', 'group').read()).toBe('');
  expect(conversationDraft('owner', 'one', 'yan', 'memory').read()).toBe('');
  draft.save('');
  expect(items.size).toBe(0);
});

test('storage restrictions do not prevent composing a message', () => {
  vi.stubGlobal('sessionStorage', undefined);
  const draft = conversationDraft('owner', 'one', 'yan');
  draft.save('hello');
  expect(draft.read()).toBe('');
});
