<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue';
import { useRoute } from 'vue-router';
import Icon from '../components/Icon.vue';
import MomentTools from '../components/MomentTools.vue';
import IconButton from '../components/IconButton.vue';
import HomeSettings from '../components/HomeSettings.vue';
import WorkbenchModules, { type WorkbenchSection } from '../components/WorkbenchModules.vue';
import CompanionPortraits from '../components/CompanionPortraits.vue';
import { activityTime, conversationDraft, lastInbox, rememberInbox } from '../conversations';
import { companionIntroductions, companionTopics } from '../companions';
import { useEvents } from '../events';
import { api, auth } from '../api';
import { names, formatChannelTitle, AGENT_ROLES, type AgentRole, type Channel, type Story } from '../types';
import type { IconName } from '../icons';

const route = useRoute();
const initialSections: WorkbenchSection[] = ['sessions', 'agents', 'memory', 'care', 'eval'];
const requestedSection = String(route.query.section || 'sessions') as WorkbenchSection;
const activeSection = ref<WorkbenchSection>(initialSections.includes(requestedSection) ? requestedSection : 'sessions');
const channelFilter = ref<'all' | 'group' | 'direct'>('all');
const searchQuery = ref('');
const settingsTab = ref('模型');
const stories = ref<Story[]>(lastInbox(auth.scope));
const status = ref('');
const settings = ref(false);
const busy = ref(false);
const firstLoad = ref(!stories.value.length);
let stopped = false;
let refreshPending = false;
const guide = ref(false);
const notifyBusy = ref(false);
const notifications = ref(false);

const notified = new Map<string, number>();
let initialized = false;
let lastRefresh = 0;

const navItems: Array<{ id: WorkbenchSection; label: string; icon: IconName }> = [
  { id: 'sessions', label: '陪伴首页', icon: 'chat' },
  { id: 'agents', label: '我的伙伴', icon: 'agents' },
  { id: 'memory', label: '记忆与偏好', icon: 'book' },
  { id: 'care', label: '主动关怀', icon: 'heart' },
];

const sectionTitles: Record<WorkbenchSection, string> = {
  sessions: '陪伴空间',
  agents: '我的伙伴',
  memory: '记忆与偏好',
  care: '主动关怀',
  eval: '体验评测',
};

const cards = computed(() =>
  stories.value
    .flatMap((story) =>
      (Object.keys(names) as Channel[]).map((channel) => ({
        key: story.id + channel,
        story,
        channel,
        title: formatChannelTitle(
          channel,
          story.channels?.[channel]?.title || (channel === 'group' ? story.title : ''),
        ),
        avatar:
          channel === 'group'
            ? story.avatar
            : story.channels?.[channel]?.display_avatar || story.channels?.[channel]?.avatar,
        draft: conversationDraft(auth.scope, story.id, channel).read(),
        activity: story.activity?.[channel] || {},
      })),
    )
    .sort((a, b) => (b.activity.updated_at || 0) - (a.activity.updated_at || 0)),
);

const filteredCards = computed(() => {
  const q = searchQuery.value.trim().toLowerCase();
  return cards.value.filter((card) => {
    if (channelFilter.value === 'group' && card.channel !== 'group') return false;
    if (channelFilter.value === 'direct' && card.channel === 'group') return false;
    if (!q) return true;
    return (
      card.title.toLowerCase().includes(q) || card.draft.toLowerCase().includes(q) ||
      (card.activity.preview || '').toLowerCase().includes(q)
    );
  });
});

const totalUnread = computed(() => cards.value.reduce((n, c) => n + (c.activity.unread || 0), 0));
const primaryStory = computed(() => stories.value[0]);
const now = ref(new Date());
const today = computed(() => now.value.toLocaleDateString('zh-CN', { month: 'long', day: 'numeric', weekday: 'long' }));
const greeting = computed(() => {
  const hour = now.value.getHours();
  return hour < 6 ? '夜深了' : hour < 11 ? '早上好' : hour < 14 ? '中午好' : hour < 18 ? '下午好' : '晚上好';
});

function storyPortraits(story?: Story): Partial<Record<AgentRole, string>> {
  return Object.fromEntries(AGENT_ROLES.map((role) => [role, story?.channels?.[role]?.display_avatar || story?.channels?.[role]?.avatar || '']));
}

function openSettings(tab = '模型') {
  settingsTab.value = tab;
  settings.value = true;
}

async function load() {
  now.value = new Date();
  const fallback =
    'Notification' in window &&
    Notification.permission === 'granted' &&
    localStorage.getItem('companion-notifications-disabled') !== 'true' &&
    localStorage.getItem('companion-web-push') !== 'enabled';
  if (stopped || (document.hidden && (!fallback || Date.now() - lastRefresh < 60000))) return;
  if (busy.value) {
    refreshPending = true;
    return;
  }
  lastRefresh = Date.now();
  busy.value = true;
  try {
    const snapshot = await api<Story[]>('/api/conversations');
    if (stopped) return;
    rememberInbox(auth.scope, snapshot);
    stories.value = snapshot;
    status.value = '';
    for (const card of cards.value) {
      const stamp = card.activity.incoming_at || 0;
      if (initialized && document.hidden && fallback && stamp > (notified.get(card.key) || 0) && card.activity.unread) {
        const notice = new Notification(card.title, { body: '你收到了一条新消息', tag: card.key });
        notice.onclick = () => {
          window.focus();
          location.assign('/chat?conversation=' + encodeURIComponent(card.story.id) + '&channel=' + card.channel);
        };
      }
      notified.set(card.key, stamp);
    }
    initialized = true;
    document.title = `${totalUnread.value ? `(${totalUnread.value}) ` : ''}相伴 · 日常陪伴`;
  } catch (e) {
    status.value = (e as Error).message;
  } finally {
    busy.value = false;
    firstLoad.value = false;
    if (refreshPending) {
      refreshPending = false;
      load();
    }
  }
}

function syncNotification() {
  notifications.value =
    'Notification' in window &&
    Notification.permission === 'granted' &&
    (localStorage.getItem('companion-notifications-disabled') !== 'true' ||
      localStorage.getItem('companion-notifications-disable-pending') === 'true');
}

async function toggleNotifications() {
  notifyBusy.value = true;
  try {
    const bridge = (window as unknown as {
      chatNotifications: { enable(): Promise<string>; disable(): Promise<string> };
    }).chatNotifications;
    status.value = await (notifications.value ? bridge.disable() : bridge.enable());
  } catch (e) {
    status.value = (e as Error).message;
  } finally {
    syncNotification();
    notifyBusy.value = false;
  }
}

useEvents(load);

let timer: ReturnType<typeof setInterval>;
onMounted(() => {
  load();
  syncNotification();
  timer = setInterval(load, 30000);
  document.addEventListener('visibilitychange', load);
  window.addEventListener('storage', syncNotification);
});

onUnmounted(() => {
  stopped = true;
  clearInterval(timer);
  document.removeEventListener('visibilitychange', load);
  window.removeEventListener('storage', syncNotification);
});
</script>

<template>
  <div class="home">
    <aside class="rail" aria-label="主导航">
      <div class="rail-brand">
        <img :src="'/web/xiangban.svg'" alt="" width="38" height="38" />
        <strong>相伴</strong>
      </div>

      <nav class="rail-nav">
        <button
          v-for="item in navItems"
          :key="item.id"
          type="button"
          class="nav-item"
          :class="{ active: activeSection === item.id }"
          :aria-current="activeSection === item.id ? 'page' : undefined"
          @click="activeSection = item.id"
        >
          <Icon :name="item.icon" :size="18" />
          <span>{{ item.label }}</span>
        </button>
      </nav>

      <div class="rail-footer">
        <IconButton icon="settings" label="设置" @click="openSettings('模型')" />
        <button class="rail-integration" type="button" @click="guide = true">使用帮助</button>
      </div>
    </aside>

    <header class="workbench-header">
      <div class="header-title-group">
        <img class="mobile-brand" :src="'/web/xiangban.svg'" alt="相伴" width="30" height="30" />
        <span>{{ sectionTitles[activeSection] }}</span>
      </div>
      <div class="home-tools">
        <MomentTools />
        <IconButton
          :icon="notifications ? 'bell' : 'bellOff'"
          :label="notifications ? '关闭通知' : '开启通知'"
          @click="toggleNotifications"
          :busy="notifyBusy"
          :aria-pressed="notifications"
        />
        <IconButton icon="user" :label="auth.username || '账号'" @click="openSettings('账号')" />
      </div>
    </header>

    <div class="workbench-main">
      <template v-if="activeSection === 'sessions'">
        <section class="companion-hero" aria-label="欢迎回来">
          <img class="lake" :src="'/web/lake.svg'" alt="" />
          <div class="hero-copy">
            <p class="hero-kicker">{{ greeting }} <span>{{ today }}</span></p>
            <h1>今天想聊些什么？</h1>
            <RouterLink v-if="primaryStory" class="primary hero-action" :to="{ path: '/chat', query: { conversation: primaryStory.id, channel: 'group' } }">
              <CompanionPortraits :avatars="storyPortraits(primaryStory)" />
              进入群聊 <Icon name="next" :size="15" />
            </RouterLink>
            <button v-else class="primary hero-action" type="button" :disabled="firstLoad || busy" @click="load">
              <CompanionPortraits />
              {{ firstLoad || busy ? '进入群聊' : '重新连接' }} <Icon name="next" :size="15" />
            </button>
          </div>
        </section>

        <div class="home-content-grid">
          <section class="recent-section" aria-label="最近聊天">
            <div class="content-heading">
              <h2>最近聊天 <small v-if="totalUnread" class="unread-count">{{ totalUnread }} 条未读</small></h2>
              <div class="toolbar-tabs" role="group" aria-label="通道筛选">
                <button v-for="filter in (['all', 'group', 'direct'] as const)" :key="filter" type="button"
                  :class="{ active: channelFilter === filter }" :aria-pressed="channelFilter === filter" @click="channelFilter = filter">
                  {{ { all: '全部', group: '群聊', direct: '私聊' }[filter] }}
                </button>
              </div>
            </div>

            <main class="story-list">
              <div class="search-box">
                <Icon name="search" :size="17" />
                <input v-model="searchQuery" type="search" placeholder="搜索伙伴或最近消息" aria-label="筛选会话" @keydown.esc="searchQuery = ''" />
              </div>
              <p v-if="status" class="feedback" role="status" style="padding: 12px 20px 0">{{ status }}</p>
              <div v-if="firstLoad" role="status" aria-label="正在同步聊天">
                <div v-for="row in 4" :key="row" class="story-placeholder" aria-hidden="true">
                  <span class="story-avatar"></span>
                  <span class="placeholder-copy"></span>
                </div>
              </div>
              <p v-else-if="!filteredCards.length" class="muted empty">
                {{ busy ? '正在同步聊天…' : '没有找到匹配的聊天' }}
                <button v-if="!busy && searchQuery" class="text-button" type="button" @click="searchQuery = ''">清除搜索</button>
              </p>

              <RouterLink
                v-for="card in filteredCards"
                :key="card.key"
                class="story"
                :to="{ path: '/chat', query: { conversation: card.story.id, channel: card.channel } }"
              >
                <span class="story-avatar" :class="{ 'group-avatar': card.channel === 'group' }">
                  <img v-if="card.avatar" :src="card.avatar" alt="" decoding="async" />
                  <CompanionPortraits v-else-if="card.channel === 'group'" :avatars="storyPortraits(card.story)" />
                  <span v-else>{{ card.title.slice(0, 1) }}</span>
                  <b v-if="card.activity.unread">{{ card.activity.unread > 99 ? '99+' : card.activity.unread }}</b>
                </span>

                <div class="story-copy">
                  <div class="story-head">
                    <strong>{{ card.title }}</strong>
                  </div>
                  <p v-if="card.draft"><span class="draft-label">草稿</span>{{ card.draft }}</p>
                  <p v-else>{{ card.activity.preview || (card.channel === 'group' ? '和三位伙伴一起聊聊' : companionIntroductions[card.channel].caption) }}</p>
                </div>

                <time v-if="card.activity.updated_at" :datetime="new Date(card.activity.updated_at * 1000).toISOString()">
                  {{ activityTime(card.activity.updated_at, now) }}
                </time>
              </RouterLink>
            </main>
          </section>
          <section class="scenario-section" aria-label="陪伴场景">
            <div class="content-heading">
              <h2>话题灵感</h2>
              <button class="text-button" type="button" @click="activeSection = 'agents'">认识伙伴 <Icon name="next" :size="14" /></button>
            </div>
            <div class="scenario-grid">
              <component v-for="scenario in companionTopics" :key="scenario.id"
                :is="primaryStory ? 'RouterLink' : 'span'" class="scenario-link"
                :to="primaryStory ? { path: '/chat', query: { conversation: primaryStory.id, channel: scenario.channel, topic: scenario.id } } : undefined">
                <span class="scenario-icon" :class="scenario.id"><Icon :name="scenario.id === 'daily' ? 'chat' : scenario.id === 'plan' ? 'heart' : 'book'" :size="20" /></span>
                <span><strong>{{ scenario.title }}</strong><small>{{ formatChannelTitle(scenario.channel, primaryStory?.channels?.[scenario.channel]?.title) }}</small></span>
                <Icon name="next" :size="16" />
              </component>
            </div>
          </section>
        </div>
      </template>

      <WorkbenchModules
        v-else
        :section="activeSection"
        :stories="stories"
        :world-id="stories[0]?.id || 'default'"
        :initial-scenario="String(route.query.scenario || '')"
        @open-settings="openSettings"
      />
      <p v-if="activeSection !== 'sessions' && status" class="feedback" role="status">{{ status }}</p>
    </div>

    <HomeSettings
      v-if="settings"
      :initial-tab="settingsTab"
      :world="stories[0]?.id || 'default'"
      @close="settings = false; load()"
    />

    <div v-if="guide" class="overlay">
      <section class="dialog guide" role="dialog" aria-modal="true" aria-labelledby="guideTitle">
        <h2 id="guideTitle">欢迎来到相伴</h2>
        <ol>
          <li>首次使用请在「设置 → 模型」配置并测试文字模型，可选配 Embedding 增强长期回忆。</li>
          <li>可以与三位伙伴群聊，也可以单独私聊，在各自设置中调整人设、关系和回复方式。</li>
          <li>前往「主动关怀」管理伙伴主动联系；设备通知由你单独授权。</li>
        </ol>
        <footer>
          <button type="button" @click="guide = false">知道了</button>
          <button type="button" class="primary" @click="guide = false; openSettings('模型')">去配置</button>
        </footer>
      </section>
    </div>
  </div>
</template>
