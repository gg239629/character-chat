<script setup lang="ts">
import { computed, ref } from 'vue';
import IconButton from './IconButton.vue';
import type { Scope } from '../api';
import { names, AGENT_ROLES, companionPortraits } from '../types';

const props = defineProps<{
  scope: Scope;
  messageCount: number;
  running: boolean;
  hasFailure: boolean;
  lastSpeakerName: string;
  avatars: Record<string, string>;
  sceneState: Record<string, string>;
}>();

const emit = defineEmits<{ close: []; openSettings: [tab: string] }>();
const tab = ref<'companions' | 'memory'>('companions');
const members = computed(() => props.scope.channel === 'group' ? AGENT_ROLES : AGENT_ROLES.filter((role) => role === props.scope.channel));
</script>

<template>
  <aside class="inspector-drawer" aria-label="陪伴详情">
    <div class="inspector-head">
      <strong>陪伴详情</strong>
      <IconButton icon="close" label="关闭陪伴详情" @click="emit('close')" />
    </div>
    <div class="inspector-tabs">
      <nav class="tabs" aria-label="详情维度">
        <button type="button" :class="{ active: tab === 'companions' }" @click="tab = 'companions'">伙伴</button>
        <button type="button" :class="{ active: tab === 'memory' }" @click="tab = 'memory'">记忆</button>
      </nav>
    </div>
    <div class="inspector-body">
      <template v-if="tab === 'companions'">
        <section class="inspector-card">
          <h4>聊天中的伙伴 <small>{{ members.length }} 位</small></h4>
          <div v-for="role in members" :key="role" class="inspector-member">
            <img :src="avatars[names[role]] || companionPortraits[role]" :alt="names[role]" />
            <div><strong>{{ names[role] }}</strong><small>{{ sceneState[names[role]] && sceneState[names[role]] !== '未知' ? sceneState[names[role]] : '暂无场景活动记录' }}</small></div>
            <span v-if="lastSpeakerName === names[role]" class="badge accent">最近发言</span>
          </div>
          <small v-if="members.some(role => sceneState[names[role]] && sceneState[names[role]] !== '未知')">最近的模拟活动</small>
        </section>
        <section class="inspector-card">
          <h4>本次聊天</h4>
          <div class="layer-list">
            <div class="layer-row"><span>对话类型</span><span>{{ scope.channel === 'group' ? '多人群聊' : '独立私聊' }}</span></div>
            <div class="layer-row"><span>当前显示消息</span><span>{{ messageCount }} 条</span></div>
            <div class="layer-row">
              <span>回复状态</span>
              <span class="status-pill" :class="hasFailure ? 'danger' : running ? 'accent' : 'idle'">
                <i class="status-dot" />{{ hasFailure ? '回复失败' : running ? '等待回复中' : '等待新消息' }}
              </span>
            </div>
          </div>
          <button v-if="scope.channel === 'group'" type="button" @click="emit('openSettings', '群聊')">设置讨论目标模式</button>
          <button v-else type="button" @click="emit('openSettings', '人物')">调整伙伴人设与关系</button>
        </section>
      </template>
      <template v-else-if="tab === 'memory'">
        <section class="inspector-card">
          <h4>聊天记忆</h4>
          <p class="muted">可以在对话中更新约定与偏好，也可以导出近期聊天记录。</p>
          <button type="button" @click="emit('openSettings', '显示')">导出近期记忆</button>
        </section>
        <section class="inspector-card">
          <h4>私聊范围</h4>
          <p class="muted">{{ scope.channel === 'group' ? '大家可以看到群聊中的公开消息。' : '当前聊天仅在你与这位伙伴之间。' }}</p>
          <button v-if="scope.channel !== 'group'" type="button" @click="emit('openSettings', '人物')">编辑关系与偏好背景</button>
        </section>
      </template>
    </div>
  </aside>
</template>
