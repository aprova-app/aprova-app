const { test } = require('node:test');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

const baseURL = process.env.TEST_BASE_URL || 'http://localhost:12000';

for (const tela of ['exercicios', 'resultado']) {
  for (const status of [403, 404]) {
    test(`${tela}: HTTP ${status} ao trocar simulado nao conserva dados anteriores`, async () => {
      const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
      try {
        const page = await browser.newPage();
        await page.route('**/api/**', async route => {
          const url = route.request().url();
          let code = 200;
          let data = {};
          if (url.includes('/me/')) data = { id: 1, nome: 'Aluno' };
          else if (url.includes('/999/')) { code = status; data = { detail: 'Falha no novo simulado' }; }
          else if (url.includes('/result/')) {
            code = tela === 'exercicios' ? 404 : 200;
            data = { total_questions: 1, correct_answers: 1, score_percentage: 100, points: 20,
              answers: [{ question_id: 1, selected_alternative_id: 10, correct_alternative_id: 10 }] };
          } else if (url.includes('/mock-exams/')) data = { id: 1, questions: [
            { id: 1, nr_ordem: 1, statement: 'Questao anterior', alternatives: [{ id: 10, letter: 'A', text: 'Resposta anterior' }] },
          ] };
          await route.fulfill({ status: code, contentType: 'application/json', body: JSON.stringify(data) });
        });
        await page.goto(`${baseURL}/${tela}?simulado=1`);
        await page.getByText('Questao anterior', { exact: true }).waitFor();
        await page.evaluate(telaAtual => {
          history.pushState({}, '', `/${telaAtual}?simulado=999`);
          dispatchEvent(new PopStateEvent('popstate'));
        }, tela);
        await page.getByRole('alert').filter({ hasText: 'Falha no novo simulado' }).waitFor();
        assert.equal(await page.getByText('Questao anterior', { exact: true }).count(), 0);
        assert.equal(await page.getByRole('radio').count(), 0);
        assert.equal(await page.getByText('+20 pontos conquistados', { exact: true }).count(), 0);
      } finally { await browser.close(); }
    });
  }
}
