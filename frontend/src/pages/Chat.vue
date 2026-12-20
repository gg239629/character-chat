<script setup lang="ts">
import { watch, ref, reactive, computed, nextTick, onMounted, onUnmounted } from 'vue';
import { useRoute } from 'vue-router';
import Icon from '../components/Icon.vue';
import MomentTools from '../components/MomentTools.vue';
import IconButton from '../components/IconButton.vue';
import ImageComposer from '../components/ImageComposer.vue';
import ImagePreview from '../components/ImagePreview.vue';
import VoiceMessage from '../components/VoiceMessage.vue';
import ChatSettings from '../components/ChatSettings.vue';
import ContextInspector from '../components/ContextInspector.vue';
import CompanionPortraits from '../components/CompanionPortraits.vue';
import { companionIntroductions, companionScenarios, companionTopics } from '../companions';
import { messageVoice, voiceTranscript } from '../voices';
import { messageImage, visibleMessageText, type ImageJob } from '../images';
import { useEvents } from '../events';
import { api, auth, json, type Scope } from '../api';
import {
  names,
  formatChannelTitle,
  displaySpeakerName,
  speakerPrefix,
  AGENT_ROLES,
  companionPortraits,
  type Channel,
  type Message,
  type Profile,
} from '../types';
import { conversationDraft, lastInbox, forgetInbox } from '../conversations';
import { Timeline } from '../timeline';

const route = useRoute();
const scope: Scope = {
  world: String(route.query.conversation || 'default'),
  channel: (['group', 'wan', 'yan', 'liu'].includes(String(route.query.channel))
    ? String(route.query.channel)
    : 'group') as Channel,
};

const timeline = reactive(new Timeline());
const input = ref('');
const status = ref('');
const requestedTab = String(route.query.settings || '');
const settingsTabs = ['模型', ...(scope.channel === 'group' ? ['群聊'] : ['人物', '回复']), '资料', '显示'];
const settingsTab = ref(settingsTabs.includes(requestedTab) ? requestedTab : '模型');
const settings = ref(settingsTabs.includes(requestedTab));
const visibleKey = 'account:' + auth.scope + ':status:' + scope.world + ':' + scope.channel;
const inspector = ref(window.innerWidth >= 1180 && localStorage.getItem(visibleKey) === 'true');
const wideChat = window.matchMedia('(min-width: 1025px)');
const chat = ref<HTMLElement>();
const sending = ref(0);
const polling = ref(false);
const suggesting = ref(false);
const options = ref<string[]>([]);
const story = lastInbox(auth.scope).find(item => item.id === scope.world);
// The inbox already distinguishes empty windows from chats with visible history.
const activity = story?.activity?.[scope.channel];
const loading = ref(!activity || !!activity.updated_at);
const contact = scope.channel === 'group' ? story : story?.channels?.[scope.channel];
const profile = ref<Profile>({
  title: formatChannelTitle(scope.channel, contact?.title),
  avatar: contact?.avatar || '',
  display_avatar: story?.channels?.[scope.channel]?.display_avatar,
});
const avatars = ref<Record<string, string>>(Object.fromEntries(AGENT_ROLES.map(role => {
  const person = story?.channels?.[role];
  return [names[role], person?.display_avatar || person?.avatar || companionPortraits[role]];
})));
const groupAvatars = computed(() => Object.fromEntries(AGENT_ROLES.map((role) => [role, avatars.value[names[role]]])));
const profileAvatar = computed(() => profile.value.display_avatar || profile.value.avatar || (scope.channel === 'group' ? '' : avatars.value[names[scope.channel]] || companionPortraits[scope.channel]));
const selectedScenario = companionScenarios.find((item) => item.id === route.query.scenario && item.channel === scope.channel);
const selectedTopic = companionTopics.find((item) => item.id === route.query.topic && item.channel === scope.channel);

const draft = conversationDraft(auth.scope, scope.world, scope.channel, selectedScenario?.id);
const prefill = selectedScenario?.prompt || selectedTopic?.prompt || '';
input.value = draft.read() || prefill;
watch(input, text => draft.save(text === prefill ? '' : text), { flush: 'sync' });

function handleEnter(event: KeyboardEvent) {
  if (event.isComposing || event.keyCode === 229 || matchMedia('(pointer: coarse)').matches) return;
  event.preventDefault();
  send();
}

let lastRead = '';
let receiptPending = false;
let stopped = false;
let pollAgain = false;

const newest = () => timeline.messages.filter((m) => !m.pending).at(-1);
function atBottom() {
  return !!chat.value && chat.value.scrollHeight - chat.value.scrollTop - chat.value.clientHeight < 80;
}

const watchedRuns = reactive(new Set<string>());
const failedRun = ref('');
const isRunning = computed(() => sending.value > 0 || watchedRuns.size > 0);

function rawSpeaker(message: Message) {
  return (
    message.speaker ||
    message.content.match(speakerPrefix)?.[1] ||
    ''
  );
}

function speaker(message: Message) {
  return displaySpeakerName(rawSpeaker(message), scope.channel);
}

const lastSpeakerName = computed(() => {
  const lastAssistant = [...timeline.messages].reverse().find((m) => m.role === 'assistant');
  return lastAssistant ? speaker(lastAssistant) : '';
});

function speakerAvatar(message: Message) {
  const raw = rawSpeaker(message);
  const label = speaker(message);
  const role = AGENT_ROLES.find((item) => names[item] === label);
  return avatars.value[raw] || avatars.value[label] || (role ? companionPortraits[role] : '');
}

function formatTime(ts?: number) {
  if (!ts) return '';
  return new Date(ts * 1000).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
}

function body(message: Message) {
  if (messageImage(message) || messageVoice(message)) return '';
  return message.role === 'user'
    ? message.content
    : visibleMessageText(message.content)
        .replace(speakerPrefix, '')
        .replace(/^图片[：:]\s*/, '')
        .trim();
}

const savedQuotes = reactive(new Set<string>());
const savingQuotes = reactive(new Set<string>());
const quoteError = ref('');

const removedQuotes = new Set<string>();

function removedQuote(id: string) {
  savedQuotes.delete(id);
  removedQuotes.add(id);
}

async function loadMarks(messages: Message[]) {
  const ids = messages.filter(m => !m.pending && !messageImage(m)).map(m => m.id);
  if (!ids.length) return;
  try {
    const saved = await api<string[]>('/api/notebook/quotes/marks', { method: 'POST', body: json(ids) });
    if (!stopped) saved.forEach(id => { if (!removedQuotes.has(id)) savedQuotes.add(id); });
  } catch {
    // Bookmarks are independent of timeline loading. Saving again is idempotent.
  }
}

async function bookmark(message: Message) {
  if (savingQuotes.has(message.id) || savedQuotes.has(message.id)) return;
  const text = messageVoice(message) ? voiceTranscript(message) : body(message);
  if (!text) return;
  quoteError.value = '';
  savingQuotes.add(message.id);
  try {
    await api('/api/notebook/quotes', {
      method: 'POST', body: json({
        message: message.id, text,
        author: message.role === 'user' ? '我' : speaker(message),
      }),
    });
    removedQuotes.delete(message.id);
    savedQuotes.add(message.id);
  } catch {
    quoteError.value = '收藏失败，请稍后重试。';
  } finally {
    savingQuotes.delete(message.id);
  }
}

async function markRead() {
  const latest = newest();
  if (!latest || document.hidden || !atBottom() || receiptPending || latest.id === lastRead) return;
  receiptPending = true;
  try {
    await api('/api/messages/read', { method: 'POST', body: json({ message_id: latest.id }) }, scope);
    lastRead = latest.id;
    localStorage.setItem('companion-read-changed', String(Date.now()));
  } catch {
  } finally {
    receiptPending = false;
  }
}

async function poll(initial = false) {
  if (stopped || document.hidden) return;
  if (polling.value) {
    pollAgain = true;
    return;
  }
  polling.value = true;
  const epoch = timeline.epoch;
  const stick = initial || atBottom();
  const latest = newest();
  try {
    const query = latest ? '?incremental=true&after=' + encodeURIComponent(latest.id) : '';
    const data = await api<{ messages: Message[]; delta: boolean; unchanged: boolean }>('/api/messages' + query, {}, scope);
    if (epoch !== timeline.epoch || stopped) return;
    loading.value = false;
    if (!data.unchanged) {
      timeline.receive(data.messages, data.delta, epoch);
      if (!data.delta) void loadMarks(data.messages);
      await nextTick();
      if (chat.value && stick) chat.value.scrollTop = chat.value.scrollHeight;
    }
    if (!failedRun.value && !watchedRuns.size) status.value = '';
  } catch (e) {
    status.value = (e as Error).message;
  } finally {
    polling.value = false;
    loading.value = false;
    if (!stopped) await markRead();
    if (pollAgain) {
      pollAgain = false;
      poll();
    }
  }
}

async function refresh() {
  try {
    const loaded = await api<Profile & { role_avatars: Record<string, string> }>(
      '/api/conversation/profile?include_avatars=true', {}, scope,
    );
    if (stopped) return;
    avatars.value = loaded.role_avatars || avatars.value;
    profile.value = { ...loaded, title: formatChannelTitle(scope.channel, loaded.title) };
    document.title = profile.value.title + ' · 相伴';
  } catch (e) {
    status.value = (e as Error).message;
  }
}

async function send() {
  const text = input.value.trim();
  if (!text) return;
  const request = crypto.randomUUID();
  const epoch = timeline.epoch;
  const pending: Message = {
    id: 'pending:' + request,
    role: 'user',
    content: text,
    created_at: Date.now() / 1000,
    pending: true,
  };
  timeline.messages.push(pending);
  input.value = '';
  options.value = [];
  sending.value++;
  await nextTick();
  if (chat.value) chat.value.scrollTop = chat.value.scrollHeight;
  try {
    const result = await api<{ id: string; message_id: string }>(
      '/api/send',
      { method: 'POST', body: json({ request_id: request, messages: [{ role: 'user', content: text }] }) },
      scope,
    );
    if (epoch === timeline.epoch) {
      const item = timeline.messages.find((m) => m.id === pending.id);
      if (item) item.id = result.message_id;
      status.value = '';
      watchRun(result.id);
    }
  } catch (e) {
    timeline.messages = timeline.messages.filter((m) => m.id !== pending.id);
    if (!stopped && !expired) {
      input.value = [text, input.value].filter(Boolean).join('\n');
    }
    status.value = (e as Error).message;
  } finally {
    sending.value--;
    poll();
  }
}

async function watchRun(id: string) {
  if (stopped || document.hidden) return;
  watchedRuns.add(id);
  try {
    const state = await api<{ status: string }>('/api/send/' + id, {}, scope);
    if (state.status === 'failed') {
      watchedRuns.delete(id);
      status.value = '回复失败，可以重试';
      failedRun.value = id;
    } else if (!['pending', 'running'].includes(state.status)) {
      watchedRuns.delete(id);
      poll();
      refreshImages();
    }
  } catch {}
}

async function retry() {
  try {
    await api('/api/send/' + failedRun.value + '/retry', { method: 'POST' }, scope);
    watchRun(failedRun.value);
    failedRun.value = '';
    status.value = '正在重试…';
  } catch (e) {
    status.value = (e as Error).message;
  }
}

async function clearDisplay() {
  if (sending.value) {
    status.value = '消息正在送达，请稍等片刻再清空';
    return;
  }
  try {
    await api('/api/messages/clear-display', { method: 'POST' }, scope);
    forgetInbox();
    timeline.clear();
    lastRead = '';
    settings.value = false;
    localStorage.setItem('companion-read-changed', String(Date.now()));
  } catch (e) {
    status.value = (e as Error).message;
  }
}

async function suggest() {
  if (suggesting.value) return;
  suggesting.value = true;
  try {
    options.value = (
      await api<{ options: string[] }>(
        '/api/describe',
        {
          method: 'POST',
          body: json({ messages: timeline.messages.map((m) => ({ role: m.role, content: m.content })) }),
          signal: AbortSignal.timeout(120000),
        },
        scope,
      )
    ).options;
  } catch (e) {
    status.value = (e as Error).message;
  } finally {
    suggesting.value = false;
  }
}

function setInspector(value: boolean) {
  inspector.value = value;
  localStorage.setItem(visibleKey, String(value));
}

function resizeInspector(event: MediaQueryListEvent) {
  if (!event.matches) inspector.value = false;
}

function openSettings(tab = '模型') {
  settingsTab.value = tab;
  settings.value = true;
}

let expired = false;
function expire(event: Event) {
  expired = true;
  const detail = (event as CustomEvent).detail;
  if (detail.changed) return;
  let text = input.value;
  try {
    const sent = JSON.parse(detail.body || '{}')
      .messages?.filter((m: Message) => m.role === 'user')
      .map((m: Message) => m.content)
      .join('\n');
    text = [sent, text].filter(Boolean).join('\n');
  } catch {}
  if (text) draft.save(text);
}

function visibility() {
  if (!document.hidden) {
    poll();
    refreshImages();
    for (const id of watchedRuns) watchRun(id);
  }
}

const imageDialog = ref(false);
const imageBusy = ref(false);
const imageError = ref('');
const imageJobs = ref<ImageJob[]>([]);
const preview = ref<{ id: string; alt: string }>();
let imagePending = false;
let imageRequestId = '';
let imageRequestKey = '';
let imageTimer: ReturnType<typeof setInterval>;
const dismissedImages = new Set<string>();

async function refreshImages() {
  if (stopped || document.hidden || imagePending) return;
  imagePending = true;
  try {
    const jobs = await api<ImageJob[]>('/api/images', {}, scope);
    if (stopped) return;
    const completed = jobs.some(job => job.status === 'done' && imageJobs.value.some(
      old => old.id === job.id && (old.status === 'pending' || old.status === 'running'),
    ));
    imageJobs.value = jobs.filter(job => !dismissedImages.has(job.id));
    if (completed) await poll();
  } catch {
  } finally {
    imagePending = false;
  }
}

async function generateImage(prompt: string, size: string, actor: string) {
  if (imageBusy.value) return;
  imageBusy.value = true;
  imageError.value = '';
  const key = JSON.stringify({ prompt, size, actor });
  if (imageRequestKey !== key) {
    imageRequestId = '';
    imageRequestKey = key;
  }
  imageRequestId ||= crypto.randomUUID();
  try {
    const job = await api<ImageJob>(
      '/api/images',
      { method: 'POST', body: json({ prompt, size, actor, request_id: imageRequestId }) },
      scope,
    );
    imageRequestId = '';
    input.value = '';
    imageDialog.value = false;
    imageJobs.value = [job, ...imageJobs.value.filter((j) => j.id !== job.id)];
    await poll();
    refreshImages();
  } catch (e) {
    imageError.value = (e as Error).message;
    status.value = imageError.value;
  } finally {
    imageBusy.value = false;
  }
}

function openImage() {
  imageError.value = '';
  imageDialog.value = true;
}

function retryImage(job: ImageJob) {
  imageRequestId = '';
  generateImage(job.prompt, job.size, job.actor);
}

async function dismissImage(id: string) {
  try {
    await api('/api/images/' + encodeURIComponent(id) + '/dismiss', { method: 'POST' }, scope);
    dismissedImages.add(id);
    imageJobs.value = imageJobs.value.filter((j) => j.id !== id);
  } catch (e) {
    status.value = (e as Error).message;
  }
}

useEvents(() => {
  poll();
  refreshImages();
  for (const id of watchedRuns) watchRun(id);
});

let pollTimer: ReturnType<typeof setInterval>;
onMounted(() => {
  window.addEventListener('auth-expired', expire);
  wideChat.addEventListener('change', resizeInspector);
  document.addEventListener('visibilitychange', visibility);
  document.title = profile.value.title + ' · 相伴';
  if (!story) refresh();
  poll(true);
  refreshImages();
  imageTimer = setInterval(() => {
    if (imageJobs.value.some((j) => ['pending', 'running'].includes(j.status))) refreshImages();
  }, 3000);
  pollTimer = setInterval(() => {
    poll();
    for (const id of watchedRuns) watchRun(id);
  }, 30000);
});

onUnmounted(() => {
  stopped = true;
  clearInterval(imageTimer);
  clearInterval(pollTimer);
  watchedRuns.clear();
  window.removeEventListener('auth-expired', expire);
  wideChat.removeEventListener('change', resizeInspector);
  document.removeEventListener('visibilitychange', visibility);
});
</script>

<template>
  <div class="chat-page">
    <header class="chat-header">
      <RouterLink to="/" class="back" aria-label="返回主页" title="返回主页">
        <Icon name="back" :size="22" />
      </RouterLink>

      <div class="chat-title">
        <img v-if="profileAvatar" :src="profileAvatar" alt="" />
        <CompanionPortraits v-else-if="scope.channel === 'group'" :avatars="groupAvatars" />
        <span class="chat-title-name">{{ profile.title }}</span>
      </div>

      <div class="chat-tools">
        <MomentTools compact @removed="removedQuote" />
        <IconButton
          icon="panel"
          :label="inspector ? '收起陪伴详情' : '展开陪伴详情'"
          :class="{ 'active-toggle': inspector }"
          :aria-pressed="inspector"
          @click="setInspector(!inspector)"
        />
        <IconButton icon="settings" label="设置" @click="openSettings()" />
      </div>
    </header>

    <div class="chat-body-shell">
      <div class="chat-main-col">
        <div v-if="selectedScenario" class="chat-scenario-bar">
          <span><strong>{{ selectedScenario.title }}</strong><small> · {{ selectedScenario.dimension }}</small></span>
          <RouterLink :to="{ path: '/', query: { section: 'eval', scenario: selectedScenario.id } }">记录体验 <Icon name="next" :size="14" /></RouterLink>
        </div>
        <main ref="chat" class="chat-messages" @scroll.passive="markRead">
          <p v-if="loading && !timeline.messages.length" class="muted empty">正在同步会话记录…</p>

          <section v-else-if="!timeline.messages.length" class="chat-welcome">
            <div class="welcome-avatar" :class="{ 'welcome-group': scope.channel === 'group' }">
              <img v-if="profileAvatar" :src="profileAvatar" alt="" />
              <CompanionPortraits v-else-if="scope.channel === 'group'" :avatars="groupAvatars" size="large" />
              <span v-else>{{ profile.title.slice(0, 1) }}</span>
            </div>
            <h2>{{ profile.title }}</h2>
            <p class="muted">
              {{ scope.channel === 'group' ? AGENT_ROLES.map(role => names[role]).join('、') : companionIntroductions[scope.channel].invitation }}
            </p>
          </section>

          <article
            v-for="message in timeline.messages"
            :key="message.id"
            class="message"
            :class="{ mine: message.role === 'user', pending: message.pending }"
          >
            <div v-if="message.role === 'assistant'" class="message-avatar">
              <img v-if="speakerAvatar(message)" :src="speakerAvatar(message)" alt="" decoding="async" />
              <span v-else>{{ speaker(message).slice(0, 2) }}</span>
            </div>
            <div class="message-body">
              <div class="message-meta" :class="{ right: message.role === 'user' }">
                <small v-if="message.role === 'assistant'" class="speaker-name">{{ speaker(message) }}</small>
                <small v-else class="speaker-name">我</small>
                <time class="msg-time mono">{{ message.pending ? '发送中…' : formatTime(message.created_at) }}</time>
                <button v-if="!message.pending && !messageImage(message) && (messageVoice(message) || body(message))"
                  class="save-quote" type="button" :aria-label="savedQuotes.has(message.id) ? '已收藏' : '收藏这句话'"
                  :title="savedQuotes.has(message.id) ? '已收藏' : '收藏这句话'" :disabled="savingQuotes.has(message.id) || savedQuotes.has(message.id)"
                  :class="{ saved: savedQuotes.has(message.id) }" @click="bookmark(message)">
                  <Icon :name="savingQuotes.has(message.id) ? 'loader' : 'bookmark'" :size="14" />
                </button>
              </div>
              <VoiceMessage
                v-if="messageVoice(message)"
                :identity="messageVoice(message)"
                :transcript="voiceTranscript(message)"
                :scope="scope"
              />
              <p v-if="!messageImage(message) && !messageVoice(message) && body(message)">{{ body(message) }}</p>
              <button
                v-if="messageImage(message)"
                class="message-image"
                type="button"
                aria-label="查看生成图片"
                @click="preview = { id: messageImage(message), alt: '生成图片' }"
              >
                <img
                  :src="'/api/images/' + messageImage(message) + '/content'"
                  alt="生成图片"
                  loading="lazy"
                  decoding="async"
                  @load="markRead"
                />
              </button>
            </div>
          </article>

          <article
            v-for="job in imageJobs.filter((j) => j.status !== 'done')"
            :key="job.id"
            class="image-task"
            :aria-busy="job.status !== 'failed'"
          >
            <div>
              <strong>
                {{ job.status === 'failed' ? '图片未生成' : job.status === 'pending' ? '准备生成图片' : '正在生成图片' }}
              </strong>
              <p v-if="job.status === 'failed'">{{ job.error }}</p>
              <small v-if="job.status !== 'failed'">生成完成后会出现在聊天里，你可以继续聊天。</small>
            </div>
            <IconButton
              v-if="job.status === 'failed'"
              icon="refresh"
              label="重新生成"
              @click="retryImage(job)"
              :busy="imageBusy"
            />
            <IconButton v-if="job.status === 'failed'" icon="close" label="关闭" @click="dismissImage(job.id)" />
          </article>
        </main>

        <section class="composer">
          <div v-if="options.length" class="suggestions">
            <button v-for="option in options" :key="option" type="button" @click="input = option; options = []">
              {{ option }}
            </button>
          </div>

          <button v-if="quoteError" class="text-button" @click="quoteError = ''">{{ quoteError }}</button>
          <div v-if="status || failedRun" class="composer-status" role="status">
            <span>{{ status }}</span>
            <IconButton v-if="failedRun" icon="refresh" label="重试" @click="retry" />
          </div>
          <form class="composer-box" @submit.prevent="send">
            <textarea
              v-model="input"
              aria-label="输入消息"
              placeholder="写消息…"
              rows="1"
              @keydown.enter.exact="handleEnter"
            />
            <div class="composer-actions">
              <IconButton icon="image" label="图片" @click="openImage" :busy="imageBusy" />
              <IconButton icon="chat" label="回复建议" @click="suggest" :busy="suggesting" />
              <IconButton icon="send" label="发送" type="submit" class="primary" :disabled="!input.trim()" />
            </div>
          </form>
        </section>
      </div>

      <ContextInspector
        v-if="inspector"
        :scope="scope"
        :message-count="timeline.messages.length"
        :running="isRunning"
        :has-failure="!!failedRun"
        :last-speaker-name="lastSpeakerName"
        :avatars="avatars"
        @close="setInspector(false)"
        @open-settings="openSettings"
      />
    </div>

    <ImageComposer
      v-if="imageDialog"
      :initial="input"
      :channel="scope.channel"
      :busy="imageBusy"
      :error="imageError"
      @close="imageDialog = false"
      @generate="generateImage"
    />
    <ImagePreview v-if="preview" :identity="preview.id" :alt="preview.alt" @close="preview = undefined" />
    <ChatSettings
      v-if="settings"
      :scope="scope"
      :show-status="inspector"
      :initial-tab="settingsTab"
      @close="settings = false"
      @changed="refresh"
      @clear="clearDisplay"
      @status="setInspector"
    />
  </div>
</template>
