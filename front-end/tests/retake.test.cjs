const { test } = require('node:test');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { tmpdir } = require('node:os');
const { join } = require('node:path');
const baseURL = process.env.TEST_BASE_URL || 'http://localhost:5176';

for (const falha of [false, true]) {
  test(`provas: refazer ${falha ? 'exibe erro' : 'abre nova tentativa'}`, async () => {
    const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
    try {
      const page = await browser.newPage();
      let posts = 0;
      await page.route('**/api/**', async route => {
        const url = route.request().url();
        let status = 200;
        let data = {};
        if (url.includes('/me/')) data = { id: 1, nome: 'Aluno' };
        else if (url.includes('/history/')) data = { count: 2, results: [
          { id: 1, parameters: {}, status: 'COMPLETED', question_count: 5, score_percentage: 80, points: 80, finished_at: '2026-10-21T10:00:00Z' },
          { id: 2, parameters: {}, status: 'CREATED', question_count: 5, created_at: '2026-10-21T11:00:00Z' },
        ] };
        else if (url.includes('/retake/')) {
          posts++;
          assert.equal(route.request().method(), 'POST');
          await new Promise(resolve => setTimeout(resolve, 500));
          status = falha ? 422 : 201;
          data = falha ? { detail: 'Questao indisponivel para refazer.' } : { id: 3, status: 'CREATED', retake_of: 1 };
        } else if (url.includes('/result/')) { status = 404; data = { detail: 'Sem resultado' }; }
        else if (url.includes('/mock-exams/3/')) data = { id: 3, questions: [
          { id: 10, statement: 'Questao da nova tentativa', alternatives: [{ id: 20, letter: 'A', text: 'Alternativa' }] },
        ] };
        await route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(data) });
      });
      await page.goto(`${baseURL}/provas`);
      const botao = page.getByRole('button', { name: 'Refazer prova #1', exact: true });
      await botao.waitFor();
      assert.equal(await page.getByRole('button', { name: 'Refazer prova #2' }).count(), 0);
      for (const width of [1440, 390]) {
        await page.setViewportSize({ width, height: 1000 });
        await page.screenshot({ path: join(tmpdir(), `aprova-refazer-${width}.png`), fullPage: true });
        assert.ok(await botao.evaluate(el => el.scrollWidth <= el.clientWidth));
      }
      await botao.click();
      assert.ok(await botao.isDisabled());
      if (falha) {
        await page.getByRole('alert').filter({ hasText: 'Questao indisponivel' }).waitFor();
        assert.ok(await botao.isEnabled());
        assert.ok(page.url().endsWith('/provas'));
      } else {
        await page.waitForURL('**/exercicios?simulado=3');
        await page.getByText('Questao da nova tentativa', { exact: true }).waitFor();
        assert.equal(await page.getByRole('radio').first().isChecked(), false);
      }
      assert.equal(posts, 1);
    } finally { await browser.close(); }
  });
}
