const { test } = require('node:test');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

// Ative somente apontando para um backend com banco temporario de testes.
const apiURL = process.env.TEST_REAL_API_URL;
const baseURL = process.env.TEST_BASE_URL || 'http://localhost:5175';

test('desafio diario: fluxo completo com API, cookies e banco reais', { skip: !apiURL }, async () => {
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
  try {
    const context = await browser.newContext();
    const page = await context.newPage();
    const csrfResponse = await context.request.get(`${apiURL}/api/usuarios/csrf/`);
    assert.equal(csrfResponse.status(), 200);
    const cookies = await context.cookies();
    const headers = { 'X-CSRFToken': cookies.find(cookie => cookie.name === 'csrftoken').value };
    const email = `desafio-${Date.now()}@example.com`;
    const password = 'Teste-diario-seguro-493!';
    const registro = await context.request.post(`${apiURL}/api/usuarios/registro/`, {
      headers, data: { nome: 'Aluno Teste', email, password, password2: password },
    });
    assert.equal(registro.status(), 201, await registro.text());
    const login = await context.request.post(`${apiURL}/api/usuarios/login/`, { headers, data: { email, password } });
    assert.equal(login.status(), 200, await login.text());

    await page.goto(`${baseURL}/painel`);
    await page.getByRole('button', { name: 'Começar desafio', exact: true }).click();
    await page.waitForURL('**/exercicios?simulado=*');
    const id = new URL(page.url()).searchParams.get('simulado');
    const detalhe = await context.request.get(`${apiURL}/api/v1/mock-exams/${id}/`);
    const simulado = await detalhe.json();
    assert.equal(detalhe.status(), 200);
    assert.equal(simulado.questions.length, 5);
    assert.equal(new Set(simulado.questions.map(q => q.id)).size, 5);
    assert.ok(!JSON.stringify(simulado).includes('in_correto'));
    for (let i = 0; i < 5; i++) {
      await page.getByText(`Questão ${i + 1} de 5`, { exact: true }).waitFor();
      await page.getByRole('radio').first().check();
      await page.getByRole('status').filter({ hasText: 'Salvando resposta' }).waitFor({ state: 'hidden' });
      if (i === 0) {
        await page.reload();
        await page.getByRole('radio').first().waitFor();
        assert.ok(await page.getByRole('radio').first().isChecked());
      }
      if (i < 4) await page.getByRole('button', { name: 'Próximo', exact: true }).click();
    }
    await page.getByRole('button', { name: /Finalizar/ }).click();
    await page.waitForURL(`**/resultado?simulado=${id}`);
    await page.getByText('+50 pontos conquistados', { exact: true }).waitFor();
    await page.reload();
    await page.getByText('+50 pontos conquistados', { exact: true }).waitFor();

    await page.goto(`${baseURL}/painel`);
    await page.getByRole('button', { name: 'Ver resultado', exact: true }).waitFor();
    await page.getByText('+50 pontos conquistados', { exact: true }).waitFor();
    const estado = await context.request.get(`${apiURL}/api/v1/daily-challenge/`);
    assert.equal((await estado.json()).status, 'COMPLETED');
    const historico = await context.request.get(`${apiURL}/api/v1/mock-exams/history/`);
    assert.equal((await historico.json()).results.find(item => item.id === Number(id)).points, 50);
    const pontos = await context.request.get(`${apiURL}/api/v1/practice/recommendation/`);
    assert.equal((await pontos.json()).total_points, 50);
    const repetir = await context.request.post(`${apiURL}/api/v1/daily-challenge/`, { headers, data: {} });
    assert.equal(repetir.status(), 200);
    assert.equal((await repetir.json()).id, Number(id));
    await page.goto(`${baseURL}/perfil`);
    await page.getByText('50', { exact: true }).first().waitFor();
    await page.goto(`${baseURL}/provas`);
    await page.getByRole('heading', { name: `Desafio diário #${id}`, exact: true }).waitFor();
    await page.getByText('+50 pontos', { exact: true }).waitFor();
    await page.getByRole('link', { name: 'Ver correção', exact: true }).click();
    await page.waitForURL(`**/resultado?simulado=${id}`);
    await page.getByText('+50 pontos conquistados', { exact: true }).waitFor();
  } finally { await browser.close(); }
});
