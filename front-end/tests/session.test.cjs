const { test } = require('node:test');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

const baseURL = process.env.TEST_BASE_URL || 'http://localhost:5176';

const historico = {
  completed_exams: 0, correct_answers: 0, incorrect_answers: 0, answered_questions: 0,
  accuracy_percentage: 0, subjects: [], recent_exams: [],
};

// Simula o access token expirado: toda chamada a /api/v1 da 401 ate o refresh acontecer.
async function abrir({ refreshOk }) {
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
  const page = await browser.newPage();
  const estado = { renovado: false, refreshes: 0, naoAutorizadas: 0 };
  await page.route('**/api/**', async route => {
    const url = new URL(route.request().url());
    let status = 200, data = {};
    if (url.pathname.endsWith('/me/')) {
      data = { id: 1, nome: 'Aluno Sessao' };
    } else if (url.pathname.endsWith('/token/refresh/')) {
      estado.refreshes++;
      // Atraso para que as chamadas paralelas do painel se sobreponham ao refresh.
      await new Promise(resolve => setTimeout(resolve, 150));
      status = refreshOk ? 200 : 401;
      estado.renovado = refreshOk;
    } else if (url.pathname.includes('/api/v1/') && !estado.renovado) {
      estado.naoAutorizadas++;
      status = 401;
      data = { detail: 'As credenciais de autenticação não foram fornecidas.' };
    } else if (url.pathname.endsWith('/dashboard/')) data = historico;
    else if (url.pathname.endsWith('/recommendation/')) data = { total_points: 0, subjects: [] };
    else if (url.pathname.endsWith('/daily-challenge/')) data = { status: 'AVAILABLE', question_count: 5 };
    else if (url.pathname.endsWith('/essay-options/')) data = { available: false };
    else if (url.pathname.endsWith('/history/')) data = { count: 0, page: 1, results: [] };
    await route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(data) });
  });
  return { browser, page, estado };
}

test('token expirado: chamadas paralelas fazem um único refresh e o painel carrega', async () => {
  const { browser, page, estado } = await abrir({ refreshOk: true });
  try {
    await page.goto(`${baseURL}/painel`);
    await page.getByRole('heading', { name: /Bem-vindo, Aluno Sessao/ }).waitFor();
    await page.waitForLoadState('networkidle');
    assert.ok(estado.naoAutorizadas >= 2, 'o painel deveria disparar chamadas paralelas');
    assert.equal(estado.refreshes, 1);
    assert.equal(new URL(page.url()).pathname, '/painel');
  } finally {
    await browser.close();
  }
});

test('refresh recusado encerra a sessão e leva ao login', async () => {
  const { browser, page } = await abrir({ refreshOk: false });
  try {
    await page.goto(`${baseURL}/painel`);
    await page.waitForURL(/\/login$/, { timeout: 10000 });
  } finally {
    await browser.close();
  }
});
