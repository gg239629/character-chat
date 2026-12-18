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
const tab = ref<'companions' | 'memory' | 'mechanism'>('companions');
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
        <button type="button" :class="{ active: tab === 'mechanism' }" @click="tab = 'mechanism'">协作机制</button>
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
          <small>场景活动为角色模拟状态，取自最近一次资料读取。</small>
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
          <h4>伙伴如何记得你</h4>
          <div class="layer-list">
            <div class="layer-row"><span>角色档案</span><span>个性与关系背景</span></div>
            <div class="layer-row"><span>长期摘要</span><span>归档经历</span></div>
            <div class="layer-row"><span>近期对话</span><span>本次聊天</span></div>
            <div class="layer-row"><span>相关历史</span><span>按需要召回</span></div>
          </div>
          <p class="muted">词法检索默认可用；配置 Embedding 后可使用混合检索。你可以直接在对话中更正约定和偏好，观察之后是否准确记住。</p>
          <button type="button" @click="emit('openSettings', '显示')">导出近期记忆</button>
        </section>
        <section class="inspector-card">
          <h4>私密边界 <span class="badge">权限过滤</span></h4>
          <p class="muted">{{ scope.channel === 'group' ? '群聊调度读取公开背景。每位获准角色独立生成回复，并遵守自己的私聊保密约定。' : '当前私聊向本人开放，其余伙伴没有该私聊的直接读取权限。' }}</p>
          <button v-if="scope.channel !== 'group'" type="button" @click="emit('openSettings', '人物')">编辑关系与偏好背景</button>
        </section>
      </template>
      <template v-else>
        <section class="inspector-card">
          <h4>多 Agent 协作</h4>
          <p class="muted">{{ scope.channel === 'group' ? 'LangGraph 根据公开对话提名候选角色，由各自模型决定是否发言。真实回复落库后再判断下一位，有效避免固定轮流发言。' : '私聊由当前伙伴独立生成，模型、个性与记忆按角色作用域加载。' }}</p>
        </section>
        <section class="inspector-card">
          <h4>长对话与可靠消息</h4>
          <p class="muted">四层上下文、Token 预算、历史整轮压缩、权限过滤与异步持久投递共同支撑持续聊天。SSE 信号通知前端增量同步。</p>
          <button type="button" @click="emit('openSettings', '模型')">模型配置</button>
        </section>
      </template>
    </div>
  </aside>
</template>
