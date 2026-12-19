import { test,expect } from '@playwright/test';
test.beforeEach(async({page})=>{await page.request.post('/api/auth/login',{data:{username:'browser_admin',password:'browser-test-password-123'}});await page.addInitScript(()=>{const now=new Date();localStorage.setItem('chat-usage-guide:'+'4c1029697ee358715d3a14a2'+':'+now.toLocaleDateString(),'shown');});});
async function closeGuide(page:import('@playwright/test').Page){await expect(page.locator('.story')).toHaveCount(4);const guide=page.getByRole('button',{name:'知道了'});if(await guide.isVisible())await guide.click();}
test('homepage and chat settings inherit models without losing controls',async({page})=>{
 await page.goto('/');await closeGuide(page);await expect(page.locator('.story')).toHaveCount(4);
 await page.locator('.story').filter({hasText:'乔一'}).first().click();await expect(page.getByRole('button',{name:'发送',exact:true})).toBeVisible();
 await page.getByRole('button',{name:'设置',exact:true}).click();const modal=page.getByRole('dialog');
 const inherit=modal.getByRole('switch',{name:'使用主页默认模型'});await expect(inherit).toBeChecked();
 await expect(modal.getByLabel('接口地址')).toBeDisabled();await inherit.uncheck();await expect(modal.getByLabel('接口地址')).toBeEnabled();
 await modal.getByRole('button',{name:'资料',exact:true}).click();await expect(modal.getByLabel('会话名称')).toBeVisible();
 await page.screenshot({path:'../.test-tmp/settings-desktop.png'});
 await modal.getByRole('button',{name:'关闭',exact:true}).click();await expect(page.getByRole('link',{name:'返回主页'})).toBeVisible();
});
test('messages can be sent consecutively and clear survives reentry',async({page})=>{
 await page.goto('/chat?conversation=default&channel=yan');await expect(page.getByRole('button',{name:'发送',exact:true})).toBeVisible();
 const input=page.getByRole('textbox',{name:'输入消息'});
 await input.fill('第一条浏览器测试');await page.getByRole('button',{name:'发送',exact:true}).click();
 await input.fill('第二条浏览器测试');await page.getByRole('button',{name:'发送',exact:true}).click();
 await expect(page.locator('.message.mine')).toHaveCount(2);await expect(page.locator('.message.pending')).toHaveCount(0,{timeout:10000});
 await page.getByRole('button',{name:'设置',exact:true}).click();await page.getByRole('dialog').getByRole('button',{name:'显示',exact:true}).click();await page.getByRole('button',{name:'清空当前显示',exact:true}).click();await expect(page.locator('.message')).toHaveCount(0);await page.reload();await expect(page.locator('.message')).toHaveCount(0);
});
test('MCP authorization and mobile layout',async({page})=>{
 await page.setViewportSize({width:390,height:844});await page.goto('/');await closeGuide(page);
 await page.getByRole('button',{name:'设置',exact:true}).first().click();const modal=page.getByRole('dialog');
 await modal.getByRole('button',{name:'MCP',exact:true}).click();await modal.getByLabel('客户端名称').fill('浏览器回归客户端');await modal.getByLabel('每日 Token 预算（0 不限制）').fill('5000');await modal.getByRole('button',{name:'生成密钥',exact:true}).click();await expect(modal.getByRole('textbox',{name:'MCP 密钥'})).toHaveValue(/^ccm_/);
 await modal.getByRole('button',{name:'已授权客户端',exact:true}).click();await expect(modal.getByText('浏览器回归客户端')).toBeVisible();await modal.getByRole('button',{name:'撤销',exact:true}).first().click();await expect(modal.getByRole('button',{name:'已撤销',exact:true}).first()).toBeVisible();
 expect(await modal.evaluate(e=>e.scrollHeight<=e.clientHeight+1)).toBe(true);
 await page.screenshot({path:'../.test-tmp/settings-mobile.png'});
});
test('Vue registration and login enter an independent account',async({page,context})=>{
 await context.clearCookies();await page.goto('/login');
 await expect(page.getByRole('heading', { name: '欢迎回来' })).toBeVisible();
 await page.screenshot({path:'../.test-tmp/companion-login-desktop.png'});
 await page.getByRole('button',{name:'注册',exact:true}).click();
 await page.getByLabel('用户名',{exact:true}).fill('new_browser_user');
 await page.getByLabel('密码',{exact:true}).fill('new-browser-password-123');
 await page.getByLabel('确认密码',{exact:true}).fill('new-browser-password-123');
 await page.getByRole('button',{name:'创建账号',exact:true}).click();
 await expect(page.getByRole('status')).toContainText('注册成功');
 await page.getByLabel('密码',{exact:true}).fill('new-browser-password-123');
 await page.getByRole('button',{name:'登录',exact:true}).last().click();
 await expect(page).toHaveURL(/\/$/);await closeGuide(page);
 await expect(page.locator('.story')).toHaveCount(4);
 await expect(page.getByRole('button',{name:'new_browser_user',exact:true})).toBeVisible();
});

test('SSE delivers a background message without waiting for fallback polling',async({page})=>{
 const connected=page.waitForResponse(r=>r.url().endsWith('/api/events'));
 await page.goto('/');await closeGuide(page);await connected;
 const result=await page.request.post('/__test__/message');expect(result.ok()).toBe(true);
 await expect(page.locator('.story').filter({hasText:'今天一起去植物园吧。'})).toHaveCount(1,{timeout:5000});
});

test('dismissed failed images stay closed after refresh and reentry',async({page})=>{
 const seed=await page.request.post('/__test__/failed-image');expect(seed.ok()).toBe(true);
 await page.goto('/chat?conversation=default&channel=liu');
 const card=page.locator('.image-task').filter({hasText:'test failure'});await expect(card).toBeVisible();
 await card.getByRole('button',{name:'关闭',exact:true}).click();await expect(card).toHaveCount(0);
 await page.reload();await expect(page.getByRole('button',{name:'图片',exact:true})).toBeVisible();await expect(card).toHaveCount(0);
 await page.goto('/');await page.goto('/chat?conversation=default&channel=liu');await expect(page.getByRole('button',{name:'图片',exact:true})).toBeVisible();await expect(card).toHaveCount(0);
});

test('companion scenarios open a real channel and manual evidence survives reload', async ({ page }) => {
  await page.setViewportSize({ width: 1380, height: 900 });
  await page.goto('/');
  await closeGuide(page);
  await expect(page.getByRole('heading', { name: /今天想聊些什么/ })).toBeVisible();
  await page.screenshot({ path: '../.test-tmp/companion-home-desktop.png', fullPage: true });
  await page.getByRole('button', { name: '我的伙伴', exact: true }).click();
  await expect(page.locator('.companion-card')).toHaveCount(3);
  await page.screenshot({ path: '../.test-tmp/companion-agents-desktop.png', fullPage: true });
  await page.getByRole('link', { name: '聊天偏好' }).first().click();
  await expect(page.getByRole('dialog').getByLabel('伙伴人设与交流风格')).toBeVisible();
  await page.getByRole('button', { name: '关闭', exact: true }).click();
  await page.goto('/');
  await closeGuide(page);
  await expect(page.getByRole('button', { name: '体验评测', exact: true })).toHaveCount(0);
  await page.getByRole('link', { name: /记住一件小事/ }).click();
  await expect(page).toHaveURL(/topic=memory/);
  await expect(page.getByRole('textbox', { name: '输入消息' })).toHaveValue(/重要的小事/);
  await expect(page.getByRole('link', { name: '记录体验' })).toHaveCount(0);
  await page.goto('/?section=eval');
  await page.getByLabel('评测维度').selectOption('memory');
  await page.getByRole('link', { name: '打开真实聊天' }).click();
  await expect(page).toHaveURL(/channel=yan&scenario=memory/);
  await expect(page.getByRole('textbox', { name: '输入消息' })).toHaveValue(/Q7M9/);
  await page.screenshot({ path: '../.test-tmp/companion-chat-desktop.png', fullPage: true });
  await page.getByRole('link', { name: '记录体验' }).click();
  await expect(page.getByLabel('评测维度')).toHaveValue('memory');
  expect((await page.getByRole('radio', { name: /1 · 明显问题/ }).boundingBox())?.width).toBeLessThan(30);
  await page.getByRole('radio', { name: /1 · 明显问题/ }).check();
  await page.getByLabel('问题分类').selectOption('记忆错误');
  await page.getByLabel('对话或截图证据').fill('浏览器测试：模拟证据 Q7M9');
  await page.getByLabel('判断依据').fill('浏览器测试：验证人工记录功能');
  await page.getByRole('button', { name: '保存体验记录' }).click();
  await expect(page.getByText('已保存本次体验记录。')).toBeVisible();
  await page.reload();
  await expect(page.locator('.review-record')).toHaveCount(1);
  await page.locator('.review-record summary').click();
  await expect(page.getByText('浏览器测试：模拟证据 Q7M9')).toBeVisible();
  const downloadPromise = page.waitForEvent('download');
  await page.getByRole('button', { name: '导出评测' }).click();
  expect((await downloadPromise).suggestedFilename()).toBe('相伴-体验评测.json');
  await page.screenshot({ path: '../.test-tmp/companion-review-desktop.png', fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.screenshot({ path: '../.test-tmp/companion-review-mobile.png', fullPage: true });
  await page.goto('/');
  await closeGuide(page);
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.screenshot({ path: '../.test-tmp/companion-home-mobile.png', fullPage: true });
});

test('private drafts survive topic links and IME confirmation without sending', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 760 });
  await page.goto('/');
  await page.locator('.story').filter({ hasText: '林晚' }).last().click();
  const editor = page.getByRole('textbox', { name: '输入消息' });
  await editor.fill('上周的照片还在吗');
  await editor.dispatchEvent('keydown', { key: 'Enter', isComposing: true });
  await expect(editor).toHaveValue('上周的照片还在吗');
  await page.getByRole('link', { name: '返回主页' }).click();
  await expect(page.locator('.story .draft-label')).toHaveCount(1);
  await page.getByLabel('筛选会话').fill('照片还在');
  await expect(page.locator('.story')).toHaveCount(1);
  await page.getByRole('link', { name: /聊聊今天/ }).click();
  await expect(editor).toHaveValue('上周的照片还在吗');
  await page.reload();
  await expect(editor).toHaveValue('上周的照片还在吗');
  await editor.clear();
  await page.getByRole('link', { name: '返回主页' }).click();
  await expect(page.locator('.story')).toHaveCount(4);
  await expect(page.locator('.draft-label')).toHaveCount(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});
