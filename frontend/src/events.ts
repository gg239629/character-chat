import { onMounted, onUnmounted } from 'vue';

export function useEvents(refresh: () => void) {
  let source: EventSource | undefined;
  let timer: ReturnType<typeof setTimeout> | undefined;

  function changed() {
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => {
      timer = undefined;
      if (!document.hidden) refresh();
    }, 120);
  }

  function disconnect() {
    source?.close();
    source = undefined;
    if (timer) clearTimeout(timer);
    timer = undefined;
  }

  function visibility() {
    disconnect();
    if (document.hidden || !('EventSource' in window)) return;
    const stream = new EventSource('/api/events');
    source = stream;
    // Mount and visibility handlers already fetch a snapshot. Only a transparent
    // reconnect on this stream needs another one to catch events missed offline.
    let connected = false;
    stream.addEventListener('ready', () => {
      if (connected) changed();
      connected = true;
    });
    stream.addEventListener('changed', changed);
  }

  onMounted(() => {
    visibility();
    document.addEventListener('visibilitychange', visibility);
  });
  onUnmounted(() => {
    disconnect();
    document.removeEventListener('visibilitychange', visibility);
  });
}
