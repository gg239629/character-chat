<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import Icon from './Icon.vue';
import CompanionPortraits from './CompanionPortraits.vue';
import ExperienceReview from './ExperienceReview.vue';
import { api } from '../api';
import { companionIntroductions } from '../companions';
import { AGENT_ROLES, companionPortraits, formatChannelTitle, names, type Channel, type Story } from '../types';

export type WorkbenchSection = 'sessions' | 'agents' | 'memory' | 'care' | 'eval';

const props = defineProps<{
  section: Exclude<WorkbenchSection, 'sessions'>;
  stories: Story[];
  worldId: string;
  initialScenario: string;
}>();
const emit = defineEmits<{ openSettings: [tab: string] }>();
const story = computed(() => props.stories.find((item) => item.id === props.worldId));
const currentChannel = ref<Channel>('wan');
const initiative = ref<boolean>();
const careError = ref('');

const agents = computed(() => AGENT_ROLES.map((role) => {
  const profile = story.value?.channels?.[role];
  return {
    role,
    title: formatChannelTitle(role, profile?.title),
    avatar: profile?.display_avatar || profile?.avatar || companionPortraits[role],
    ...companionIntroductions[role],
  };
}));

function chatLink(channel: Channel, settings?: string) {
  return { path: '/chat', query: { conversation: props.worldId, channel, ...(settings ? { settings } : {}) } };
}

let careRequest = 0;
watch(() => [props.section, props.worldId, props.stories] as const, async ([section, worldId, stories]) => {
  const request = ++careRequest;
  if (section !== 'care' || !stories.length) return;
  careError.value = '';
  try {
    const result = await api<{ initiative_enabled: boolean }>('/api/home/settings', {}, { world: worldId, channel: 'group' });
    if (request === careRequest) initiative.value = result.initiative_enabled;
  } catch (e) {
    if (request === careRequest) {
      initiative.value = undefined;
      careError.value = (e as Error).message;
    }
  }
}, { immediate: true });
</script>

<template>
  <section v-if="section === 'agents'" class="module-section">
    <div class="section-header">
      <div><h2>我的伙伴</h2><p class="muted">选择一位伙伴，开始聊天。</p></div>
    </div>
    <div v-if="story" class="card-grid companion-card-grid">
      <article v-for="agent in agents" :key="agent.role" :class="'companion-card ' + agent.role">
        <div class="companion-cover"><img :src="agent.avatar" :alt="agent.title" /></div>
        <div class="companion-card-copy">
          <h3>{{ agent.title }}</h3>
          <p>{{ agent.caption }}</p>
          <div class="card-actions">
            <RouterLink class="primary" :to="chatLink(agent.role)">开始私聊</RouterLink>
            <RouterLink :to="chatLink(agent.role, '人物')">调整人设</RouterLink>
          </div>
        </div>
      </article>
    </div>
    <p v-else class="muted empty">正在读取伙伴资料…</p>
    <article class="surface-card collaboration-card">
      <CompanionPortraits :avatars="Object.fromEntries(agents.map((agent) => [agent.role, agent.avatar]))" />
      <div><h3>大家一起</h3><p class="muted">和三位伙伴一起聊聊。</p></div>
      <div v-if="story" class="card-actions">
        <RouterLink class="primary" :to="chatLink('group')">进入群聊</RouterLink>
        <RouterLink :to="chatLink('group', '群聊')">目标模式设置</RouterLink>
      </div>
    </article>
  </section>

  <section v-else-if="section === 'memory'" class="module-section">
    <div class="section-header">
      <div><h2>记忆与偏好</h2><p class="muted">管理你的聊天记忆和相处习惯。</p></div>
    </div>
    <div class="card-grid">
      <article class="surface-card memory-feature">
        <span class="feature-icon"><Icon name="database" :size="24" /></span>
        <h3>长期回忆</h3><p class="muted">记得聊天中提过的重要小事。</p>
      </article>
      <article class="surface-card memory-feature">
        <span class="feature-icon"><Icon name="user" :size="24" /></span>
        <h3>相处偏好</h3><p class="muted">称呼、兴趣和交流习惯。</p>
      </article>
      <article class="surface-card memory-feature">
        <span class="feature-icon"><Icon name="shield" :size="24" /></span>
        <h3>私聊边界</h3><p class="muted">每位伙伴拥有独立的私聊记录。</p>
      </article>
    </div>
    <div class="card-grid two">
      <article v-if="story" class="surface-card">
        <h3>管理记忆档案</h3>
        <p class="muted">选择聊天，查看或导出近期记录。</p>
        <label>选择聊天<select v-model="currentChannel"><option v-for="(name, channel) in names" :key="channel" :value="channel">{{ name }}</option></select></label>
        <div class="card-actions">
          <RouterLink class="primary" :to="chatLink(currentChannel, '显示')">查看记忆管理</RouterLink>
          <RouterLink v-if="currentChannel !== 'group'" :to="chatLink(currentChannel, '人物')">相处偏好</RouterLink>
          <RouterLink v-else :to="chatLink(currentChannel)">回到对话</RouterLink>
        </div>
      </article>
      <article class="surface-card">
        <h3>数据管理</h3>
        <p class="muted">管理当前陪伴空间的历史与记忆。</p>
        <div class="card-actions"><button type="button" @click="emit('openSettings', '数据')">数据设置</button></div>
      </article>
    </div>
  </section>

  <section v-else-if="section === 'care'" class="module-section">
    <div class="section-header">
      <div><h2>主动关怀</h2><p class="muted">按你的生活节奏管理联系。</p></div>
    </div>
    <article class="surface-card care-control">
      <span class="feature-icon"><Icon name="bell" :size="25" /></span>
      <div>
        <h3>伙伴主动联系</h3>
        <p v-if="initiative !== undefined" class="status-pill" :class="initiative ? 'success' : 'idle'"><i class="status-dot" />{{ initiative ? '允许主动联系' : '已暂停主动联系' }}</p>
        <p v-else class="muted">{{ careError || '正在读取当前空间设置…' }}</p>
        <p class="muted">暂停时仍可以随时发起聊天。</p>
      </div>
      <button type="button" class="primary" @click="emit('openSettings', '消息')" :disabled="!story">管理主动消息</button>
    </article>
    <article v-if="story" class="surface-card collaboration-card">
      <div><h3>告诉伙伴你的安排</h3><p class="muted">有什么日程或交流偏好，可以直接在聊天里告诉她。</p></div>
      <RouterLink class="primary plain-action" :to="chatLink('wan')">进入聊天</RouterLink>
    </article>
  </section>

  <ExperienceReview v-else :world-id="worldId" :has-story="!!story" :initial-scenario="initialScenario" />
</template>
