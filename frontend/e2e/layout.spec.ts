import { test, expect } from '@playwright/test';

for (const width of [1360, 390]) {
  test('inbox keeps its layout while loading at ' + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    const documents: string[] = [];
    let messageReads = 0;
    let authReads = 0;
    page.on('request', request => {
      if (request.resourceType() === 'document') documents.push(request.url());
      if (new URL(request.url()).pathname === '/api/messages') messageReads++;
      if (new URL(request.url()).pathname === '/api/auth/status') authReads++;
    });
    let resume!: () => void;
    const gate = new Promise<void>(resolve => { resume = resolve; });
    await page.route('**/api/conversations', async route => {
      await gate;
      await route.continue();
    });
    await page.goto('/login');
    await page.getByLabel('用户名').fill('browser_admin');
    await page.locator('#loginPassword').fill('browser-test-password-123');
    await page.locator('form button.primary').click();
    await expect(page.locator('.story-placeholder')).toHaveCount(4);
    const positions = () => page.locator('.companion-hero, .story-list, .scenario-grid').evaluateAll(
      nodes => nodes.map(node => {
        const { x, y, width, height } = node.getBoundingClientRect();
        return [x, y, width, height].map(Math.round);
      }),
    );
    const initial = await positions();
    resume();
    await expect(page.locator('.story')).toHaveCount(4);
    expect(await positions()).toEqual(initial);
    expect(documents).toHaveLength(1);
    expect(authReads).toBe(1);
    let releaseMessages!: () => void;
    const historyGate = new Promise<void>(resolve => { releaseMessages = resolve; });
    await page.route('**/api/messages', async route => {
      await historyGate;
      await route.continue();
    });
    const history = page.waitForResponse(response => response.url().endsWith('/api/messages'));
    await page.locator('.hero-action').click();
    await expect(page.locator('.chat-welcome')).toBeVisible();
    await expect(page.getByText('正在同步会话记录…')).toHaveCount(0);
    releaseMessages();
    await history;
    await page.route('**/api/conversations', route => route.abort());
    await page.getByRole('link', { name: '返回主页' }).click();
    await expect(page.locator('.story')).toHaveCount(4);
    expect(messageReads).toBe(1);
    const profile = page.waitForResponse(response => response.url().includes('/api/conversation/profile?include_avatars'));
    await page.goto('/chat?conversation=default&channel=yan');
    const data = await (await profile).json();
    expect(data.role_avatars['乔一']).toBeTruthy();
    await expect(page.locator('.chat-title-name')).toHaveText('乔一');
  });
}
