import { test, expect } from '@playwright/test';

test('save a message, write a journal entry and keep the soundscape across routes', async ({ page }) => {
  await page.request.post('/api/auth/login', { data: { username: 'browser_admin', password: 'browser-test-password-123' } });
  await page.route('**/api/messages*', route => route.fulfill({ json: {
    messages: [{ id: 'quote1', role: 'assistant', content: '林晚：窗边的晚霞真好看。', created_at: 1234 }],
    unchanged: false, delta: false,
  } }));
  await page.goto('/');
  await page.locator('a.hero-action').click();
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  await button('收藏这句话').click();
  await expect(button('已收藏')).toBeVisible();
  await page.locator('a.back').click();
  await page.setViewportSize({ width: 390, height: 844 });
  await button('我的收藏').click();
  const panel = page.locator('dialog[open]');
  await expect(panel.getByText('窗边的晚霞真好看。')).toBeVisible();
  await page.getByLabel('搜索收藏').fill('晚霞');
  await button('搜索').click();
  await button('摘进今日日记').click();
  await expect(page.getByLabel('日记正文')).toHaveValue(/晚霞/);
  await button('开心').click();
  await button('保存日记').click();
  await expect(panel.getByText('已保存')).toBeVisible();
  expect(await panel.evaluate(el => el.scrollWidth - el.clientWidth)).toBeLessThanOrEqual(1);
  await button('上个月').click();
  await expect(page.getByLabel('日记正文')).toHaveValue('');
  await button('回到今天').click();
  await expect(page.getByLabel('日记正文')).toHaveValue(/晚霞/);
  await panel.getByText('环境音', { exact: true }).click();
  await button('窗边细雨').click();
  await button('15 分').click();
  await expect(panel.getByText(/后关闭/)).toBeVisible();
  await button('关闭面板').click();
  await page.locator('a.hero-action').click();
  await button('环境音').click();
  await expect(button('暂停环境音')).toBeVisible();
  await button('暂停环境音').click();
  await expect(button('播放环境音')).toBeVisible();
  await button('关闭面板').click();
  await page.reload();
  await expect(button('已收藏')).toBeVisible();
  await button('心情日记').click();
  await expect(page.getByLabel('日记正文')).toHaveValue(/晚霞/);
  page.on('dialog', box => box.accept());
  await button('删除日记').click();
  await expect(panel.getByText('已删除')).toBeVisible();
  await panel.getByText('我的收藏', { exact: true }).click();
  await button('取消收藏').click();
  await expect(panel.getByText(/点聊天消息旁/)).toBeVisible();
});
