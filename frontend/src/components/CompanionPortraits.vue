<script setup lang="ts">
import { AGENT_ROLES, companionPortraits, names, type AgentRole } from '../types';

withDefaults(defineProps<{ avatars?: Partial<Record<AgentRole, string>>; size?: 'small' | 'large' }>(), {
  size: 'small',
});
</script>

<template>
  <span class="companion-portraits" :class="size" :aria-label="AGENT_ROLES.map(role => names[role]).join('、')">
    <img v-for="role in AGENT_ROLES" :key="role" :src="avatars?.[role] || companionPortraits[role]" :alt="names[role]" />
  </span>
</template>
