const { test } = require('node:test');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { tmpdir } = require('node:os');
const { join } = require('node:path');

const baseURL = process.env.TEST_BASE_URL || 'http://localhost:5176';
const titulos = ['Ciências Humanas', 'Ciências da Natureza', 'Linguagens', 'Matemática'];

for (const modo of ['historico', 'sem-historico', 'erro']) {
  test(`painel: acertos por materia com ${modo}`, async () => {
    const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
    try {
      const page = await browser.newPage();
      let consultas = 0;
      await page.route('**/api/**', async route => {
        const url = route.request().url();
        let status = 200;
        let data = {};
        if (url.includes('/me/')) data = { id: 1, nome: 'Aluno' };
        else if (url.includes('/dashboard/')) {
          consultas++;
          if (modo === 'erro') { status = 500; data = { detail: 'Falha de teste' }; }
          else data = { completed_exams: 4, answered_questions: 18, correct_answers: 11,
            incorrect_answers: 7, accuracy_percentage: 61.11, recent_exams: [],
            subjects: modo === 'sem-historico' ? [] : [
              { subject_id: 42, name: 'matematica', answered_questions: 3, accuracy_percentage: 66.67 },
              { subject_id: 20, name: 'ciencias-natureza', answered_questions: 4, accuracy_percentage: 0 },
              { subject_id: 10, name: 'ciencias-humanas', answered_questions: 8, accuracy_percentage: 75 },
              { subject_id: 30, name: 'linguagens', answered_questions: 3, accuracy_percentage: 100 },
            ] };
        } else if (url.includes('/recommendation/')) data = { total_points: 50, subjects: [] };
        else if (url.includes('/daily-challenge/')) data = { status: 'AVAILABLE' };
        await route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(data) });
      });
      await page.goto(`${baseURL}/painel`);
      const regiao = page.getByRole('region', { name: 'Acertos por matéria' });
      if (modo === 'historico') {
        for (const [indice, percentual] of ['75%', '0%', '100%', '66,67%'].entries()) {
          const card = regiao.getByRole('heading', { name: titulos[indice], exact: true }).locator('..');
          await card.getByText(percentual, { exact: true }).waitFor();
          assert.equal(await card.getByText('de acerto', { exact: true }).count(), 1);
        }
      } else {
        await regiao.getByText(modo === 'erro' ? 'Indisponível' : 'Sem respostas', { exact: true }).first().waitFor();
        assert.equal(await regiao.getByText('--', { exact: true }).count(), 4);
      }
      assert.equal(await regiao.getByRole('heading', { level: 3 }).count(), 4);
      // O StrictMode executa o efeito duas vezes no servidor de desenvolvimento.
      assert.ok(consultas >= 1 && consultas <= 2);
      if (modo === 'historico') {
        for (const width of [1440, 390, 320]) {
          await page.setViewportSize({ width, height: 1000 });
          await regiao.scrollIntoViewIfNeeded();
          for (const titulo of titulos) {
            const heading = regiao.getByRole('heading', { name: titulo, exact: true });
            assert.ok(await heading.evaluate(el => el.scrollWidth <= el.clientWidth), titulo);
          }
          await page.screenshot({ path: join(tmpdir(), `aprova-materias-${width}.png`), fullPage: true });
        }
      }
    } finally { await browser.close(); }
  });
}
