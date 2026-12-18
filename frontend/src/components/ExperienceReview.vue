<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import Icon from './Icon.vue';
import { auth } from '../api';
import { companionScenarios } from '../companions';
import { names } from '../types';

const props = defineProps<{ worldId: string; hasStory: boolean; initialScenario: string }>();
defineEmits<{ openUsage: [] }>();

const ratings = [
  { value: 3, title: '3 · 有效帮助', description: '满足预期，有明确帮助或自然的陪伴体验。' },
  { value: 2, title: '2 · 部分满足', description: '基本可用，但需要补充、澄清或存在轻度体验问题。' },
  { value: 1, title: '1 · 明显问题', description: '出现关键错误、重复套路、越权记忆、无效打扰或任务失败。' },
] as const;
type Score = typeof ratings[number]['value'];
interface ReviewRecord {
  id: string;
  date: string;
  world: string;
  scenario: string;
  dimension: string;
  channel: string;
  expected: string;
  score: Score;
  category: string;
  evidence: string;
  reason: string;
}

const scenarioId = ref(companionScenarios.find((item) => item.id === props.initialScenario)?.id || companionScenarios[0].id);
const scenario = computed(() => companionScenarios.find((item) => item.id === scenarioId.value) || companionScenarios[0]);
const score = ref<Score>();
const category = ref('');
const evidence = ref('');
const reason = ref('');
const status = ref('');
const records = ref<ReviewRecord[]>([]);
const key = computed(() => `account:${auth.scope}:companion-review:${props.worldId}`);
const problemCategories = ['偏好差异', '对话体验退化', '重复套路', '记忆错误', '权限问题', '无效主动', '功能故障', '任务未完成', '其他'];

watch(key, (storageKey) => {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey) || '[]');
    records.value = Array.isArray(saved) ? saved.filter((item) => item && ratings.some((rating) => rating.value === item.score) && typeof item.id === 'string') : [];
  } catch {
    records.value = [];
    status.value = '本机评测记录读取失败。';
  }
}, { immediate: true });

watch(score, (value) => { if (value === 3) category.value = ''; });
watch(scenarioId, () => {
  status.value = '';
  score.value = undefined;
  category.value = '';
  evidence.value = '';
  reason.value = '';
});

function save() {
  if (!score.value || !evidence.value.trim() || !reason.value.trim() || (score.value < 3 && !category.value)) return;
  const record: ReviewRecord = {
    id: crypto.randomUUID(), date: new Date().toISOString(), world: props.worldId,
    scenario: scenario.value.title, dimension: scenario.value.dimension, channel: scenario.value.channel,
    expected: scenario.value.expected, score: score.value, category: score.value === 3 ? '有效帮助' : category.value,
    evidence: evidence.value.trim(), reason: reason.value.trim(),
  };
  const updated = [record, ...records.value];
  try {
    localStorage.setItem(key.value, JSON.stringify(updated));
    records.value = updated;
    status.value = '已保存本次体验记录。';
    score.value = undefined;
    category.value = evidence.value = reason.value = '';
  } catch {
    status.value = '保存失败，请检查浏览器存储空间。';
  }
}

function exportRecords() {
  const blob = new Blob([JSON.stringify({ rubric: ratings, records: records.value }, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = '相伴-体验评测.json';
  link.click();
  URL.revokeObjectURL(url);
}
</script>

<template>
  <section class="module-section review-section">
    <div class="section-header">
      <div><h2>用真实对话观察陪伴体验</h2><p class="muted">逐轮记录行为、发生条件与判断依据，使用同一套评分标准归纳正向 Case 和 Bad Case。</p></div>
      <button type="button" @click="exportRecords" :disabled="!records.length"><Icon name="download" :size="16" /> 导出评测</button>
    </div>
    <div class="review-layout">
      <article class="surface-card review-scenario">
        <h3>体验场景</h3>
        <label>评测维度<select v-model="scenarioId"><option v-for="item in companionScenarios" :key="item.id" :value="item.id">{{ item.dimension }} · {{ item.title }}</option></select></label>
        <div class="scenario-details">
          <small>{{ names[scenario.channel] }} · {{ scenario.dimension }}</small>
          <h3>{{ scenario.title }}</h3>
          <blockquote>{{ scenario.prompt }}</blockquote>
          <ol><li v-for="step in scenario.steps" :key="step">{{ step }}</li></ol>
          <h4>预期表现</h4><p>{{ scenario.expected }}</p>
        </div>
        <RouterLink v-if="hasStory" class="primary scenario-launch" :to="{ path: '/chat', query: { conversation: worldId, channel: scenario.channel, scenario: scenario.id } }">打开真实聊天 <Icon name="next" :size="16" /></RouterLink>
        <p v-else class="muted">陪伴空间加载后即可进入聊天。</p>
      </article>
      <form class="surface-card review-form" @submit.prevent="save">
        <h3>记录本次体验</h3>
        <fieldset><legend>Rubric · 档位评分</legend>
          <label v-for="rating in ratings" :key="rating.value" class="rating-option" :class="{ selected: score === rating.value }">
            <input v-model="score" type="radio" :value="rating.value" name="review-rating" required />
            <span><strong>{{ rating.title }}</strong><small>{{ rating.description }}</small></span>
          </label>
        </fieldset>
        <label v-if="score && score < 3">问题分类<select v-model="category" required><option value="" disabled>选择观察到的主要问题</option><option v-for="item in problemCategories" :key="item">{{ item }}</option></select></label>
        <label>对话或截图证据<textarea v-model="evidence" rows="3" maxlength="5000" required placeholder="粘贴关键轮次、角色原话、发生时间或截图文件名（使用脱敏信息）" /></label>
        <label>判断依据<textarea v-model="reason" rows="3" maxlength="3000" required placeholder="预期与实际有什么差异？属于个人偏好还是可复现的产品问题？" /></label>
        <p v-if="status" class="feedback" role="status">{{ status }}</p>
        <button type="submit" class="primary" :disabled="!hasStory || !score || !evidence.trim() || !reason.trim() || (score < 3 && !category)">保存体验记录</button>
        <small>人工评分，记录保存在当前账号的本机浏览器中。退出登录前可导出 JSON 留档。</small>
      </form>
    </div>

    <article class="surface-card review-history">
      <div class="card-top"><h3>体验记录 <small>{{ records.length }} 条</small></h3><span class="muted">{{ records.filter((record) => record.score === 3).length }} 正向 · {{ records.filter((record) => record.score < 3).length }} 待改进</span></div>
      <p v-if="!records.length" class="muted">从一次真实聊天开始，记录首个有证据的体验案例。</p>
      <details v-for="record in records" :key="record.id" class="review-record">
        <summary><span><strong>{{ record.scenario }}</strong><small>{{ new Date(record.date).toLocaleString('zh-CN') }} · {{ record.category }}</small></span><span class="badge" :class="record.score === 3 ? 'success' : 'warning'">{{ record.score }} 分</span></summary>
        <dl><dt>预期表现</dt><dd>{{ record.expected }}</dd><dt>证据</dt><dd>{{ record.evidence }}</dd><dt>判断依据</dt><dd>{{ record.reason }}</dd></dl>
      </details>
    </article>

    <article class="surface-card engineering-benchmarks">
      <div class="card-top"><h3>已有工程基准</h3><button type="button" @click="$emit('openUsage')">查看实际模型用量</button></div>
      <p class="muted">仓库中合成数据基准的历史结果。陪伴体验仍需通过上面的人工场景复测。</p>
      <div class="kpi-grid">
        <div class="kpi-card"><small>混合记忆 Recall@3</small><strong>98.6%</strong><span>合成标注 69/70</span></div>
        <div class="kpi-card"><small>权限负例越权召回</small><strong>0/10</strong><span>同一合成基准</span></div>
        <div class="kpi-card"><small>20 轮前缀缓存命中率</small><strong>82.0%</strong><span>DeepSeek 合成重放</span></div>
      </div>
    </article>
  </section>
</template>
