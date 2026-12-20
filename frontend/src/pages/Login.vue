<script setup lang="ts">
import { ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { api, auth, bootstrap, json } from '../api';
import type { Auth } from '../types';

const route = useRoute();
const router = useRouter();
const mode = ref<'login' | 'register'>('login');
const username = ref('');
const password = ref('');
const repeat = ref('');
const invite = ref('');
const show = ref(false);
const busy = ref(false);
const status = ref('');

async function submit() {
  if (busy.value) return;
  if (mode.value === 'register' && password.value !== repeat.value) {
    status.value = '两次密码不一致';
    return;
  }
  busy.value = true;
  status.value = '';
  try {
    let endpoint = '';
    if (mode.value === 'login' && 'serviceWorker' in navigator) {
      const reg = await navigator.serviceWorker.getRegistration('/');
      const sub = await reg?.pushManager?.getSubscription();
      endpoint = sub?.endpoint || '';
      if (sub && !(await sub.unsubscribe())) {
        throw Error('旧通知未能关闭，请重试');
      }
    }
    const result = await api<{ session?: Auth }>('/api/auth/' + mode.value, {
      method: 'POST',
      body: json({
        username: username.value,
        password: password.value,
        invite_code: invite.value,
        endpoint,
      }),
    });
    if (mode.value === 'register') {
      mode.value = 'login';
      password.value = repeat.value = invite.value = '';
      status.value = '注册成功，请登录。';
    } else {
      localStorage.setItem('companion-notifications-disabled', 'true');
      localStorage.removeItem('companion-web-push');
      localStorage.setItem('chat-account-changed', String(Date.now()));
      const url = new URL(String(route.query.next || '/'), location.origin);
      if (result.session) Object.assign(auth, result.session);
      else await bootstrap(true);
      await router.replace(
        url.origin === location.origin && ['/', '/chat'].includes(url.pathname)
          ? url.pathname + url.search
          : '/',
      );
    }
  } catch (e) {
    status.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <main class="login">
    <div class="login-shell">
      <section class="login-intro" aria-label="平台简介">
        <img class="lake" :src="'/web/lake.svg'" alt="" />
        <span class="login-brand"><img :src="'/web/xiangban.svg'" alt="" width="38" height="38" />相伴</span>
        <h2>每一段日常，<br />都值得被记住。</h2>
      </section>

      <form class="login-card" @submit.prevent="submit">
        <h1>{{ mode === 'login' ? '欢迎回来' : '加入相伴' }}</h1>

        <nav v-if="auth.registration_mode !== 'closed'" class="tabs" aria-label="账号操作">
          <button type="button" :class="{ active: mode === 'login' }" @click="mode = 'login'; status = ''" :disabled="busy">
            登录
          </button>
          <button
            type="button"
            :class="{ active: mode === 'register' }"
            @click="mode = 'register'; status = ''"
            :disabled="busy"
          >
            注册
          </button>
        </nav>

        <label>
          用户名
          <input
            v-model.trim="username"
            placeholder="请输入用户名"
            autocomplete="username"
            required
            minlength="3"
            maxlength="40"
            pattern="[a-zA-Z0-9_\-]+"
          />
        </label>

        <label for="loginPassword">密码</label>
        <div class="password" style="margin-bottom: 16px">
          <input
            id="loginPassword"
            v-model="password"
            :placeholder="mode === 'login' ? '请输入密码' : '至少 10 个字符'"
            :type="show ? 'text' : 'password'"
            :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"
            :minlength="mode === 'register' ? 10 : 1"
            maxlength="128"
            required
          />
          <button type="button" @click="show = !show">{{ show ? '隐藏' : '显示' }}</button>
        </div>

        <template v-if="mode === 'register'">
          <label>
            确认密码
            <input v-model="repeat" type="password" autocomplete="new-password" required />
          </label>
          <label v-if="auth.registration_mode === 'invite'">
            邀请码
            <input v-model.trim="invite" required autocomplete="off" />
          </label>
        </template>

        <p role="status" class="feedback">{{ status }}</p>

        <button class="primary wide" :disabled="busy" :aria-busy="busy">
          {{ busy ? (mode === 'login' ? '登录中…' : '创建中…') : (mode === 'login' ? '登录' : '创建账号') }}
        </button>

        <p v-if="mode === 'login'" class="muted" style="margin: 14px 0 0; text-align: center">忘记密码？请联系管理员重置。</p>
      </form>
    </div>
  </main>
</template>
