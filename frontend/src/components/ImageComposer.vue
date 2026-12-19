<script setup lang="ts">
import { AGENT_ROLES, names } from '../types';
import IconButton from './IconButton.vue';
import { ref } from 'vue';
import { useModal } from '../modal';
const props=defineProps<{initial:string;channel:string;busy:boolean;error:string}>();
const emit=defineEmits<{close:[];generate:[prompt:string,size:string,actor:string]}>();
const dialog=ref<HTMLElement>(),prompt=ref(props.initial),size=ref('1024x1024'),actor=ref(props.channel==='group'?'':props.channel);
useModal(dialog,()=>{if(!props.busy)emit('close');});
</script>
<template><div class="overlay" @click.self="!busy&&emit('close')"><form ref="dialog" class="dialog image-composer" role="dialog" aria-modal="true" aria-labelledby="imageTitle" @submit.prevent="emit('generate',prompt.trim(),size,actor)"><header><h2 id="imageTitle">生成图片</h2><IconButton icon="close" label="关闭" @click="emit('close')" :disabled="busy"/></header><label>想看到什么<textarea v-model="prompt" rows="4" maxlength="4000" placeholder="例如：一起散步时看到的花园，柔和的午后光线" required></textarea></label><div class="two-col"><label>画面比例<select v-model="size"><option value="1024x1024">方形 · 1:1</option><option value="1024x1536">竖图 · 2:3</option><option value="1536x1024">横图 · 3:2</option><option value="auto">自动</option></select></label><label v-if="channel==='group'">一起出镜的伙伴<select v-model="actor"><option value="">仅生成场景</option><option v-for="role in AGENT_ROLES" :key="role" :value="role">{{ names[role] }}</option></select></label></div><p class="muted">结合当前会话上下文异步生成图片并入库保存，生成期间可继续发送消息。</p><p class="image-error" role="status">{{error}}</p><footer><IconButton class="primary" icon="sparkles" label="生成一张" type="submit" :busy="busy" :disabled="!prompt.trim()"/></footer></form></div></template>
