const { test } = require('node:test');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const baseURL = process.env.TEST_BASE_URL || 'http://localhost:5176';

for (const falha of [false, true]) {
  test(`respostas parciais: ${falha ? 'falha de gravacao desfaz a marcacao' : 'reabre e recupera escolhas'}`, async () => {
    const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
    try {
      const page = await browser.newPage();
      const salvas = {};
      await page.route('**/api/**', async route => {
        const url = route.request().url();
        let data = {};
        let status = 200;
        if (url.includes('/me/')) data = { id: 1, nome: 'Aluno' };
        else if (url.includes('/answers/')) {
          const id = Number(url.match(/answers\/(\d+)/)[1]);
          assert.equal(route.request().method(), 'PUT');
          if (falha) { status = 500; data = { detail: 'Falha de teste' }; }
          else { salvas[id] = route.request().postDataJSON().alternative_id; data = { question_id: id, alternative_id: salvas[id] }; }
        } else if (url.includes('/result/')) { status = 404; }
        else if (url.includes('/mock-exams/')) data = { id: 12,
          answers: Object.entries(salvas).map(([id, alternativa]) => ({ question_id: Number(id), alternative_id: alternativa })),
          questions: [1, 2].map(id => ({ id, statement: `Questao ${id}`, alternatives: [
            { id: id * 10, letter: 'A', text: `Opcao A ${id}` }, { id: id * 10 + 1, letter: 'B', text: `Opcao B ${id}` },
          ] })),
        };
        await route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(data) });
      });
      await page.goto(`${baseURL}/exercicios?simulado=12`);
      // Na falha, a interface desfaz a escolha antes de check() confirmar o estado.
      // O clique testa a ação; a asserção abaixo verifica o retorno ao estado anterior.
      if (falha) await page.getByRole('radio').first().click();
      else await page.getByRole('radio').first().check();
      if (falha) {
        await page.getByRole('alert').filter({ hasText: 'Não foi possível salvar' }).waitFor();
        assert.equal(await page.getByRole('radio').first().isChecked(), false);
        assert.ok(await page.getByRole('button', { name: 'Finalizar Simulado' }).isDisabled());
      } else {
        await page.getByRole('status').filter({ hasText: 'Salvando' }).waitFor({ state: 'hidden' });
        await page.getByRole('button', { name: 'Próximo', exact: true }).click();
        await page.getByRole('radio').nth(1).check();
        await page.getByRole('status').filter({ hasText: 'Salvando' }).waitFor({ state: 'hidden' });
        await page.goto(`${baseURL}/painel`);
        await page.goto(`${baseURL}/exercicios?simulado=12`);
        await page.getByRole('radio').first().waitFor();
        assert.ok(await page.getByRole('radio').first().isChecked());
        await page.getByRole('button', { name: 'Próximo', exact: true }).click();
        assert.ok(await page.getByRole('radio').nth(1).isChecked());
        await page.reload();
        await page.getByRole('radio').first().waitFor();
        assert.ok(await page.getByRole('radio').first().isChecked());
      }
    } finally { await browser.close(); }
  });
}
