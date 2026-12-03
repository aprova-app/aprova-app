const { test } = require('node:test');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

const baseURL = process.env.TEST_BASE_URL || 'http://localhost:5174';

for (const status of ['AVAILABLE', 'IN_PROGRESS', 'COMPLETED']) {
  test(`desafio diario: ${status} usa o fluxo de simulados`, async () => {
    const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
    try {
      const page = await browser.newPage();
      let posts = 0;
      await page.route('**/api/**', async route => {
        const url = route.request().url();
        let data = {};
        let code = 200;
        if (url.includes('/me/')) data = { id: 1, nome: 'Aluno' };
        else if (url.includes('/daily-challenge/')) {
          const post = route.request().method() === 'POST';
          if (post) { posts++; await new Promise(resolve => setTimeout(resolve, 100)); }
          data = { id: post || status !== 'AVAILABLE' ? 12 : null, status: post && status === 'AVAILABLE' ? 'IN_PROGRESS' : status,
            question_count: 5, reward_points: 50, points: status === 'COMPLETED' ? 50 : 0 };
        } else if (url.includes('/recommendation/')) data = { total_points: 50 };
        else if (url.includes('/result/')) {
          code = status === 'COMPLETED' ? 200 : 404;
          data = { total_questions: 1, correct_answers: 1, score_percentage: 100, points: 50,
            answers: [{ question_id: 1, selected_alternative_id: 10, correct_alternative_id: 10 }] };
        } else if (url.includes('/mock-exams/12/')) data = { id: 12, questions: [
          { id: 1, statement: 'Questao do desafio', alternatives: [{ id: 10, letter: 'A', text: 'Resposta' }] },
        ] };
        await route.fulfill({ status: code, contentType: 'application/json', body: JSON.stringify(data) });
      });
      await page.goto(`${baseURL}/painel`);
      const label = status === 'COMPLETED' ? 'Ver resultado' : status === 'IN_PROGRESS' ? 'Continuar desafio' : 'Começar desafio';
      const botao = page.getByRole('button', { name: label, exact: true });
      await botao.waitFor();
      if (status === 'COMPLETED') await page.getByText('+50 pontos conquistados', { exact: true }).waitFor();
      for (const viewport of [{ width: 1440, height: 1000 }, { width: 390, height: 844 }]) {
        await page.setViewportSize(viewport);
        await page.getByRole('heading', { name: 'Desafio diário', exact: true }).scrollIntoViewIfNeeded();
        assert.ok(await botao.isVisible());
        assert.ok(await botao.evaluate(el => el.scrollWidth <= el.clientWidth));
        await page.screenshot({ path: `${process.env.TEMP || '/tmp'}/desafio-${status}-${viewport.width}.png` });
      }
      await botao.click();
      await page.waitForURL(`**/${status === 'COMPLETED' ? 'resultado' : 'exercicios'}?simulado=12`);
      await page.getByText('Questao do desafio', { exact: true }).waitFor();
      assert.equal(posts, 1);
    } finally { await browser.close(); }
  });
}

test('desafio diario: informa erro de criacao e permite tentar novamente', async () => {
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
  try {
    const page = await browser.newPage();
    await page.route('**/api/**', async route => {
      const url = route.request().url();
      const falha = url.includes('/daily-challenge/') && route.request().method() === 'POST';
      const data = falha ? { detail: 'Nao existem questoes suficientes.' }
        : url.includes('/me/') ? { id: 1, nome: 'Aluno' }
        : url.includes('/daily-challenge/') ? { status: 'AVAILABLE' } : {};
      await route.fulfill({ status: falha ? 422 : 200, contentType: 'application/json', body: JSON.stringify(data) });
    });
    await page.goto(`${baseURL}/painel`);
    await page.getByRole('button', { name: 'Começar desafio' }).click();
    await page.getByRole('alert').filter({ hasText: 'Nao existem questoes suficientes.' }).waitFor();
    assert.ok(await page.getByRole('button', { name: 'Tentar novamente' }).isEnabled());
    assert.ok(page.url().endsWith('/painel'));
  } finally { await browser.close(); }
});
