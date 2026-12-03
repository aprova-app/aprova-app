const { test } = require('node:test');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const baseURL = process.env.TEST_BASE_URL || 'http://localhost:5176';

test('quantidade por materia ignora materias removidas e preserva as selecionadas', async () => {
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
  try {
    const page = await browser.newPage();
    await page.route('**/api/**', async route => {
      const url = route.request().url();
      const data = url.includes('/me/') ? { id: 1, nome: 'Aluno' } : url.includes('/csrf/') ? {} : [];
      await route.fulfill({ contentType: 'application/json', body: JSON.stringify(data) });
    });
    await page.goto(`${baseURL}/simulado`);
    await page.getByRole('checkbox', { name: 'Matemática', exact: true }).check();
    await page.getByRole('checkbox', { name: 'Linguagens', exact: true }).check();
    await page.getByRole('radio', { name: 'Por matéria', exact: true }).check();
    const matematica = page.locator('#quantidade-matematica');
    const linguagens = page.locator('#quantidade-linguagens');
    assert.equal(await matematica.inputValue(), '10');
    assert.equal(await linguagens.inputValue(), '10');
    await matematica.fill('7');
    await page.getByRole('checkbox', { name: 'Linguagens', exact: true }).uncheck();
    assert.equal(await linguagens.count(), 0);
    assert.equal(await matematica.inputValue(), '7');
    await page.getByRole('checkbox', { name: 'Ciências Humanas', exact: true }).check();
    assert.equal(await page.locator('#quantidade-ciencias-humanas').inputValue(), '1');
    await page.getByRole('radio', { name: 'Total aleatório', exact: true }).check();
    assert.equal(await page.locator('#quantidade-total').inputValue(), '20');
  } finally { await browser.close(); }
});

test('historico limpa a pagina anterior enquanto busca outra e mostra erros', async () => {
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
  try {
    const page = await browser.newPage();
    await page.route('**/api/**', async route => {
      const url = route.request().url();
      let status = 200;
      let data = url.includes('/me/') ? { id: 1, nome: 'Aluno' } : {};
      if (url.includes('/history/')) {
        if (url.includes('page=2')) {
          await new Promise(resolve => setTimeout(resolve, 400));
          status = 500;
          data = { detail: 'Falha ao carregar pagina' };
        } else data = { count: 21, results: [{ id: 321, parameters: {}, status: 'CREATED', question_count: 5, created_at: '2026-10-20T10:00:00Z' }] };
      }
      await route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(data) });
    });
    await page.goto(`${baseURL}/provas`);
    await page.getByRole('heading', { name: 'Simulado #321' }).waitFor();
    await page.getByRole('button', { name: 'Próxima página' }).click();
    await page.getByRole('status').filter({ hasText: 'Carregando provas' }).waitFor();
    assert.equal(await page.getByRole('heading', { name: 'Simulado #321' }).count(), 0);
    await page.getByRole('alert').filter({ hasText: 'Falha ao carregar pagina' }).waitFor();
  } finally { await browser.close(); }
});
