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
      <div><h2>三位伙伴，不同的相处方式</h2><p class="muted">每位伙伴都有独立的人设、关系背景、记忆和模型配置。你可以按自己的习惯调整。</p></div>
      <button type="button" @click="emit('openSettings', '模型')">默认模型设置</button>
    </div>
    <div v-if="story" class="card-grid companion-card-grid">
      <article v-for="agent in agents" :key="agent.role" :class="'companion-card ' + agent.role">
        <div class="companion-cover"><img :src="agent.avatar" :alt="agent.title" /><span>{{ agent.caption }}</span></div>
        <div class="companion-card-copy">
          <h3>{{ agent.title }}</h3>
          <p>{{ agent.invitation }}</p>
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
      <div><h3>大家一起</h3><p class="muted">群聊中的每位伙伴会独立决定接话或保持安静。需要共同完成计划时，可以打开目标模式，让讨论围绕你的目标推进。</p></div>
      <div v-if="story" class="card-actions">
        <RouterLink class="primary" :to="chatLink('group')">进入群聊</RouterLink>
        <RouterLink :to="chatLink('group', '群聊')">目标模式设置</RouterLink>
      </div>
    </article>
  </section>

  <section v-else-if="section === 'memory'" class="module-section">
    <div class="section-header">
      <div><h2>记住你在意的事</h2><p class="muted">伙伴会在获准的聊天中检索历史、理解偏好，并结合更新后的信息回应你。</p></div>
      <button type="button" @click="emit('openSettings', '模型')">记忆模型配置</button>
    </div>
    <div class="card-grid">
      <article class="surface-card memory-feature">
        <span class="feature-icon"><Icon name="database" :size="24" /></span>
        <h3>长期回忆</h3><p class="muted">近期对话与归档事实按相关性召回。旧约定被更正后，应优先使用最新明确事实。</p>
      </article>
      <article class="surface-card memory-feature">
        <span class="feature-icon"><Icon name="user" :size="24" /></span>
        <h3>相处偏好</h3><p class="muted">可以在聊天中告诉伙伴称呼、兴趣或交流习惯，也可在人物设置填写关系背景。</p>
      </article>
      <article class="surface-card memory-feature">
        <span class="feature-icon"><Icon name="shield" :size="24" /></span>
        <h3>私聊边界</h3><p class="muted">每位角色有自己的私聊范围，群聊公开内容可以共享。伙伴自己的私聊秘密也应尊重保密约定。</p>
      </article>
    </div>
    <div class="card-grid two">
      <article v-if="story" class="surface-card">
        <h3>管理记忆档案</h3>
        <p class="muted">选择一个对话，打开近期记忆导出或清理显示设置。导出包含当前会话的近期记录和场景状态。</p>
        <label>选择聊天<select v-model="currentChannel"><option v-for="(name, channel) in names" :key="channel" :value="channel">{{ name }}</option></select></label>
        <div class="card-actions">
          <RouterLink class="primary" :to="chatLink(currentChannel, '显示')">查看记忆管理</RouterLink>
          <RouterLink :to="chatLink(currentChannel)">回到对话</RouterLink>
        </div>
      </article>
      <article class="surface-card">
        <h3>检索与数据设置</h3>
        <p class="muted">默认支持 BM25 词法检索，配置 Embedding 可启用混合检索。重置陪伴空间会清除当前空间的历史、记忆和待办。</p>
        <div class="card-actions"><button type="button" @click="emit('openSettings', '模型')">配置 Embedding</button><button type="button" @click="emit('openSettings', '数据')">数据管理</button></div>
      </article>
    </div>
  </section>

  <section v-else-if="section === 'care'" class="module-section">
    <div class="section-header">
      <div><h2>让关心发生在合适的时候</h2><p class="muted">伙伴可以在已有关系和上下文中决定是否主动联系，也可以在你忙的时候暂停。</p></div>
    </div>
    <article class="surface-card care-control">
      <span class="feature-icon"><Icon name="bell" :size="25" /></span>
      <div>
        <h3>伙伴主动联系</h3>
        <p v-if="initiative !== undefined" class="status-pill" :class="initiative ? 'success' : 'idle'"><i class="status-dot" />{{ initiative ? '允许主动联系' : '已暂停主动联系' }}</p>
        <p v-else class="muted">{{ careError || '正在读取当前空间设置…' }}</p>
        <p class="muted">在消息设置中开启或暂停后台主动联系与角色间自发协同。手动聊天和明确委托仍能使用。</p>
      </div>
      <button type="button" class="primary" @click="emit('openSettings', '消息')" :disabled="!story">管理主动消息</button>
    </article>
    <div class="card-grid two">
      <article class="surface-card">
        <h3>主动联系如何发生</h3>
        <div class="care-steps">
          <div><span>1</span><p><strong>了解聊天背景</strong><small>从本人记忆、公开对话和近期活动判断是否值得联系。</small></p></div>
          <div><span>2</span><p><strong>决定是否联系</strong><small>角色自主选择对象和下次考虑时间，可继续等待。</small></p></div>
          <div><span>3</span><p><strong>实际送达消息</strong><small>后台投递后产生真实聊天记录和未读提示；设备通知需单独授权。</small></p></div>
        </div>
      </article>
      <article class="surface-card">
        <h3>体验主动关怀</h3>
        <p class="muted">建立私聊后可以说明自己的日程或希望保持安静的时间，随后观察主动消息的内容、时间和重复情况。主动联系时间由角色与后台调度决定。</p>
        <p class="muted">打开最近聊天可查看实际消息时间；体验评测中可以记录有效帮助、重复套路和无效打扰。</p>
        <div class="card-actions">
          <RouterLink v-if="story" class="primary" :to="{ path: '/chat', query: { conversation: worldId, channel: 'wan', scenario: 'care' } }">体验主动关怀</RouterLink>
          <RouterLink :to="{ path: '/', query: { section: 'eval' } }">记录体验</RouterLink>
        </div>
      </article>
    </div>
  </section>

  <ExperienceReview v-else :world-id="worldId" :has-story="!!story" :initial-scenario="initialScenario" @open-usage="emit('openSettings', '用量')" />
</template>
