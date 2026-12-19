import type { Channel, Story } from './types';

// Only the current tab keeps its last inbox while moving between routes.
let inbox: { account: string; stories: Story[] } | undefined;

export function lastInbox(account: string): Story[] {
  return inbox?.account === account ? inbox.stories : [];
}

export function rememberInbox(account: string, stories: Story[]) {
  inbox = { account, stories };
}

export function forgetInbox() {
  inbox = undefined;
}


const clock = new Intl.DateTimeFormat('zh-CN', { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });

export function activityTime(seconds: number, now: Date) {
  const date = new Date(seconds * 1000);
  if (date.toDateString() === now.toDateString()) return clock.format(date);
  const yesterday = new Date(now);
  yesterday.setDate(now.getDate() - 1);
  if (date.toDateString() === yesterday.toDateString()) return '昨天';
  const monthDay = `${date.getMonth() + 1}月${date.getDate()}日`;
  return date.getFullYear() === now.getFullYear() ? monthDay : `${date.getFullYear()}年${monthDay}`;
}

// The account prefix also lets logout remove drafts from this tab.
function draftPrefix(account: string, world: string) {
  return 'chat-draft:' + account + ':' + JSON.stringify(world) + ':';
}

export function clearSpaceDrafts(account: string, world: string) {
  try {
    const prefix = draftPrefix(account, world);
    for (const key of Object.keys(sessionStorage)) {
      if (key.startsWith(prefix)) sessionStorage.removeItem(key);
    }
  } catch {
    // Storage may be blocked in a private browsing context.
  }
}

export function conversationDraft(account: string, world: string, channel: Channel, scenario?: string) {
  const key = draftPrefix(account, world) + JSON.stringify([channel, scenario]);
  return {
    read() {
      try {
        return sessionStorage.getItem(key) || '';
      } catch {
        return '';
      }
    },
    save(text: string) {
      try {
        if (text.trim()) sessionStorage.setItem(key, text);
        else sessionStorage.removeItem(key);
      } catch {
        // The editor stays usable when browser storage is unavailable.
      }
    },
  };
}
