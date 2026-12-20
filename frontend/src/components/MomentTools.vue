<script setup lang="ts">
import { computed, nextTick, onUnmounted, ref } from 'vue';
import { api, json } from '../api';
import { player, sounds, playSound, stopSound, setTimer, setVolume } from '../soundscape';
import Icon from './Icon.vue';
import IconButton from './IconButton.vue';

defineProps<{ compact?: boolean }>();
const emit = defineEmits<{ removed: [message: string] }>();
const tabs = [
  { id: 'days', name: '心情日记', icon: 'journal' },
  { id: 'quotes', name: '我的收藏', icon: 'bookmark' },
  { id: 'sound', name: '环境音', icon: 'headphones' },
] as const;
type Tab = typeof tabs[number]['id'];
type Entry = { mood: string; text: string; version: number };
type Quote = { message: string; text: string; author: string; saved: number };
const moods = [
  ['开心', 'sun'], ['平静', 'water'], ['疲惫', 'moon'], ['烦躁', 'wind'], ['低落', 'rain'],
] as const;
const dialog = ref<HTMLDialogElement>();
const tab = ref<Tab>('days');
const busy = ref(false);
const error = ref('');
const notice = ref('');
const entries = ref<Record<string, Entry>>({});
const month = ref('');
const selected = ref('');
const draft = ref<Entry>(blank());
const original = computed(() => entries.value[selected.value] || blank());
const dirty = computed(() => draft.value.mood !== original.value.mood || draft.value.text !== original.value.text);
const quotes = ref<Quote[]>([]);
const more = ref(false);
const query = ref('');
const searched = ref('');
const now = ref(Date.now());
let clock: ReturnType<typeof setInterval> | undefined;
const remaining = computed(() => {
  const seconds = Math.max(0, Math.ceil((player.until - now.value) / 1000));
  return Math.floor(seconds / 60) + ':' + String(seconds % 60).padStart(2, '0');
});
function blank() { return { mood: '', text: '', version: 0 }; }
function pad(n: number) { return String(n).padStart(2, '0'); }
function today() {
  const d = new Date();
  return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
}
const days = computed(() => {
  if (!month.value) return [];
  const [year, m] = month.value.split('-').map(Number);
  const offset = (new Date(year, m - 1, 1).getDay() + 6) % 7;
  return Array.from({ length: offset + new Date(year, m, 0).getDate() }, (_, i) =>
    i < offset ? '' : month.value + '-' + pad(i - offset + 1));
});
function discard() {
  return !dirty.value || window.confirm('日记还没保存，放弃这次修改？');
}
function close() {
  if (!discard()) return;
  dialog.value?.close();
  clearInterval(clock);
}
onUnmounted(() => clearInterval(clock));

async function request(work: () => Promise<void>) {
  if (busy.value) return;
  busy.value = true;
  error.value = notice.value = '';
  try { await work(); }
  catch (e) { error.value = (e as Error).message; }
  finally { busy.value = false; }
}

function choose(day: string) {
  if (day === selected.value || !discard()) return;
  selected.value = day;
  draft.value = { ...original.value };
  notice.value = error.value = '';
}

async function loadMonth(day: string, append = '') {
  const key = day.slice(0, 7);
  await request(async () => {
    const records = await api<Record<string, Entry>>('/api/notebook/days?month=' + key);
    entries.value = records;
    month.value = key;
    selected.value = day;
    draft.value = { ...original.value };
    if (append) {
      const text = [draft.value.text, append].filter(Boolean).join('\n\n');
      if (text.length <= 4000) draft.value.text = text;
      else error.value = '今天的日记放不下这条收藏，请先精简内容。';
    }
  });
}

function shiftMonth(by: number) {
  if (!discard()) return;
  const [year, m] = month.value.split('-').map(Number);
  const target = new Date(year, m - 1 + by, 1);
  const key = target.getFullYear() + '-' + pad(target.getMonth() + 1);
  loadMonth(key === today().slice(0, 7) ? today() : key + '-01');
}

function save() {
  const day = selected.value;
  request(async () => {
    const result = await api<Entry>('/api/notebook/days/' + day, { method: 'PUT', body: json(draft.value) });
    entries.value[day] = result;
    draft.value = { ...result };
    notice.value = '已保存';
  });
}
function erase() {
  if (!window.confirm('删除这一天的日记和心情？')) return;
  request(async () => {
    await api('/api/notebook/days/' + selected.value + '?version=' + draft.value.version, { method: 'DELETE' });
    delete entries.value[selected.value];
    draft.value = blank();
    notice.value = '已删除';
  });
}

function search(append = false) {
  return request(async () => {
    const term = append ? searched.value : query.value.trim();
    const data = await api<{ items: Quote[]; more: boolean }>('/api/notebook/quotes/search', {
      method: 'POST', body: json({ query: term, offset: append ? quotes.value.length : 0 }),
    });
    searched.value = term;
    quotes.value = append ? [...quotes.value, ...data.items] : data.items;
    more.value = data.more;
  });
}
function remove(item: Quote) {
  if (!window.confirm('取消这条收藏？原消息会保留。')) return;
  request(async () => {
    await api('/api/notebook/quotes/' + encodeURIComponent(item.message), { method: 'DELETE' });
    quotes.value = quotes.value.filter(q => q.message !== item.message);
    emit('removed', item.message);
  });
}

async function open(next: Tab, quote?: Quote) {
  if (busy.value || (dialog.value?.open && (next === tab.value || !discard()))) return;
  tab.value = next;
  entries.value = {};
  month.value = selected.value = query.value = searched.value = error.value = notice.value = '';
  draft.value = blank();
  quotes.value = [];
  more.value = false;
  clearInterval(clock);
  if (next === 'sound') {
    now.value = Date.now();
    clock = setInterval(() => { now.value = Date.now(); }, 1000);
  }
  await nextTick();
  if (!dialog.value?.open) dialog.value?.showModal();
  dialog.value?.scrollTo(0, 0);
  if (next === 'days') await loadMonth(today(), quote ? quote.author + '：' + quote.text : '');
  if (next === 'quotes') await search();
}
</script>

<template>
  <div class="moment-tools" :class="{ compact }">
    <button v-for="item in tabs" :key="item.id" type="button" :aria-label="item.name" :title="item.name"
      :class="{ playing: item.id === 'sound' && player.playing }" @click="open(item.id)">
      <Icon :name="item.icon" :size="19" /><span>{{ item.name }}</span>
    </button>
  </div>
  <Teleport to="body">
    <dialog ref="dialog" class="moments" :data-tab="tab" aria-label="日记、收藏与环境音" @cancel.prevent="close" @click.self="close">
      <div class="moment-inner">
        <div class="moment-head">
          <button v-for="item in tabs" :key="item.id" type="button" :aria-pressed="tab === item.id" @click="open(item.id)">
            {{ item.name }}
          </button>
          <IconButton icon="close" label="关闭面板" @click="close" />
        </div>

        <section v-if="tab === 'days' && month" class="journal">
          <div class="month-view">
            <div class="month-nav">
              <IconButton icon="back" label="上个月" :disabled="busy" @click="shiftMonth(-1)" />
              <strong>{{ month.slice(0, 4) }} 年 {{ Number(month.slice(5)) }} 月</strong>
              <IconButton icon="next" label="下个月" :disabled="busy || month >= today().slice(0, 7)" @click="shiftMonth(1)" />
            </div>
            <div class="days">
              <small v-for="d in '一二三四五六日'" :key="d">{{ d }}</small>
              <template v-for="(day, i) in days" :key="i">
                <button v-if="day" :aria-label="day" :aria-pressed="day === selected" :disabled="busy || day > today()"
                  :class="{ recorded: entries[day] }" :data-mood="entries[day]?.mood"
                  :title="entries[day]?.mood" @click="choose(day)">{{ Number(day.slice(-2)) }}</button>
                <span v-else></span>
              </template>
            </div>
            <button class="text-button today" :disabled="busy" @click="month === today().slice(0,7) ? choose(today()) : discard() && loadMonth(today())">回到今天</button>
          </div>
          <form class="journal-editor" @submit.prevent="save">
            <h2>{{ Number(selected.slice(5, 7)) }} 月 {{ Number(selected.slice(8)) }} 日</h2>
            <div class="moods">
              <button v-for="[mood, icon] in moods" :key="mood" type="button" :aria-pressed="draft.mood === mood"
                :data-mood="mood" :disabled="busy" @click="draft.mood = draft.mood === mood ? '' : mood; notice = ''">
                <Icon :name="icon" :size="21" />{{ mood }}
              </button>
            </div>
            <textarea v-model="draft.text" aria-label="日记正文" placeholder="记下今天的一个瞬间…" :disabled="busy"
              maxlength="4000" rows="5" @input="notice = ''"></textarea>
            <div class="day-actions">
              <IconButton v-if="draft.version" type="button" icon="trash" label="删除日记" :disabled="busy" @click="erase" />
              <small role="status">{{ notice || '仅自己可见' }}</small>
              <button class="primary" :disabled="busy || !dirty || (!draft.mood && !draft.text.trim())">保存日记</button>
            </div>
          </form>
        </section>
        <section v-else-if="tab === 'quotes'" class="saved-quotes">
          <form @submit.prevent="search()">
            <input v-model="query" type="search" aria-label="搜索收藏" placeholder="搜名字或原话" maxlength="100" />
            <button class="primary" :disabled="busy">搜索</button>
          </form>
          <p v-if="busy && !quotes.length" class="moment-empty" role="status">正在读取收藏…</p>
          <article v-for="q in quotes" :key="q.message">
            <div><b>{{ q.author }}</b><small>{{ new Date(q.saved * 1000).toLocaleDateString('zh-CN') }}</small></div>
            <p>{{ q.text }}</p>
            <div>
              <button class="text-button" :disabled="busy" @click="open('days', q)">摘进今日日记</button>
              <button class="text-button" :disabled="busy" @click="remove(q)">取消收藏</button>
            </div>
          </article>
          <p v-if="!busy && !quotes.length && !error" class="moment-empty">
            {{ searched ? '没有找到这条收藏。' : '点聊天消息旁的书签，把喜欢的话留在这里。' }}
          </p>
          <button v-if="more" class="text-button" :disabled="busy" @click="search(true)">更多收藏</button>
        </section>
        <section v-else-if="tab === 'sound'" class="sound-panel">
          <div class="sound-landscape" :class="'scene-' + player.scene">
            <img :src="'/web/lake.svg'" alt="" />
            <span><strong>{{ sounds[player.scene].label }}</strong>
              <small>{{ player.playing ? (player.until ? remaining + ' 后关闭' : '正在播放') : '已暂停' }}</small>
            </span>
            <button class="primary" :aria-label="player.playing ? '暂停环境音' : '播放环境音'" @click="player.playing ? stopSound() : playSound(player.scene)">
              <Icon :name="player.playing ? 'pause' : 'play'" :size="22" />
            </button>
          </div>
          <div class="sound-list">
            <button v-for="(scene, i) in sounds" :key="scene.label" :aria-pressed="player.scene === i" @click="playSound(i)">
              <Icon :name="scene.icon" />{{ scene.label }}
            </button>
          </div>
          <label>音量<input type="range" aria-label="环境音音量" :value="player.volume" @input="setVolume(Number(($event.target as HTMLInputElement).value))" /></label>
          <div class="sleep-timer">定时关闭
            <button v-for="m in [0, 15, 30, 60]" :key="m" :aria-pressed="player.timer === m" @click="setTimer(m)">{{ m ? m + ' 分' : '不限' }}</button>
          </div>
          <p v-if="player.error" role="alert">{{ player.error }}</p>
        </section>
        <p v-if="busy && !month && tab === 'days'" class="moment-empty journal-loading" role="status">正在读取日记…</p>
        <p v-if="error" class="moment-error" role="alert">{{ error }}</p>
      </div>
    </dialog>
  </Teleport>
</template>
