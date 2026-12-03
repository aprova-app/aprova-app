const { test } = require('node:test');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const baseURL = process.env.TEST_BASE_URL || 'http://localhost:5176';

async function abrir() {
  const browser = await chromium.launch({ channel: 'chrome' });
  const page = await browser.newPage();
  const estado = { excluido: false, falhar: false, pedidos: [], nome: 'Aluno' };
  await page.route('**/api/**', async route => {
    const req = route.request(), url = new URL(req.url());
    let status = 200, data = {};
    if (url.pathname.endsWith('/me/')) {
      if (req.method() === 'DELETE') {
        estado.pedidos.push(req.postDataJSON());
        if (estado.falhar) { status = 400; data = { password: ['Senha atual incorreta.'] }; }
        else { status = 204; estado.excluido = true; }
      } else if (estado.excluido) status = 401;
      else {
        if (req.method() === 'PATCH') {
          estado.pedidos.push(req.postDataJSON());
          estado.nome = req.postDataJSON().nome;
        }
        data = { id: 1, nome: estado.nome, email: 'aluno@example.com' };
      }
    } else if (url.pathname.endsWith('/token/refresh/')) status = 401;
    else if (url.pathname.endsWith('/dashboard/')) data = { completed_exams: 0, correct_answers: 0, incorrect_answers: 0, answered_questions: 0, accuracy_percentage: 0, subjects: [], recent_exams: [] };
    else if (url.pathname.endsWith('/recommendation/')) data = { total_points: 0, subjects: [] };
    await route.fulfill({ status, contentType: 'application/json', body: status === 204 ? '' : JSON.stringify(data) });
  });
  await page.goto(`${baseURL}/perfil`);
  await page.getByRole('heading', { level: 1, name: 'Perfil', exact: true }).waitFor();
  return { browser, page, estado };
}

test('exclusão exige senha e confirmação, permite cancelar e encerra acesso', async () => {
  const { browser, page, estado } = await abrir();
  try {
    await page.getByRole('button', { name: 'Excluir minha conta', exact: true }).click();
    const confirmar = page.getByRole('button', { name: 'Confirmar exclusão definitiva' });
    assert.equal(await confirmar.isDisabled(), true);
    await page.getByLabel('Senha atual', { exact: true }).fill('senha-teste');
    assert.equal(await confirmar.isDisabled(), true);
    await page.getByRole('checkbox').check();
    await page.getByRole('button', { name: 'Cancelar exclusão' }).click();
    assert.equal(estado.pedidos.length, 0);
    await page.getByRole('button', { name: 'Excluir minha conta', exact: true }).click();
    assert.equal(await page.getByLabel('Senha atual', { exact: true }).inputValue(), '');
    assert.equal(await confirmar.isDisabled(), true);
    await page.getByLabel('Senha atual', { exact: true }).fill('senha-teste');
    await page.getByRole('checkbox').check();
    await confirmar.click();
    await page.waitForURL('**/login');
    assert.deepEqual(estado.pedidos, [{ password: 'senha-teste', confirm: true }]);
    await page.goto(`${baseURL}/perfil`);
    await page.waitForURL('**/login');
  } finally { await browser.close(); }
});

test('erro na exclusão mantém o perfil e permite nova tentativa', async () => {
  const { browser, page, estado } = await abrir();
  try {
    estado.falhar = true;
    await page.getByRole('button', { name: 'Excluir minha conta', exact: true }).click();
    await page.getByLabel('Senha atual', { exact: true }).fill('errada');
    await page.getByRole('checkbox').check();
    await page.getByRole('button', { name: 'Confirmar exclusão definitiva' }).click();
    await page.getByRole('alert').getByText('Senha atual incorreta.', { exact: true }).waitFor();
    assert.equal(new URL(page.url()).pathname, '/perfil');
    estado.falhar = false;
    await page.getByLabel('Senha atual', { exact: true }).fill('senha-correta');
    await page.getByRole('button', { name: 'Confirmar exclusão definitiva' }).click();
    await page.waitForURL('**/login');
    assert.equal(estado.pedidos.length, 2);
  } finally { await browser.close(); }
});

test('perfil salva somente nome e mantém e-mail somente para leitura', async () => {
  const { browser, page, estado } = await abrir();
  try {
    assert.equal(await page.getByLabel('E-mail', { exact: false }).evaluate(el => el.readOnly), true);
    await page.getByLabel('Nome completo', { exact: true }).fill('Nome atualizado');
    await page.getByRole('button', { name: 'Salvar alterações' }).click();
    await page.getByText('Alterações salvas com sucesso.', { exact: true }).waitFor();
    assert.deepEqual(estado.pedidos, [{ nome: 'Nome atualizado' }]);
    await page.reload();
    await page.getByRole('heading', { name: 'Nome atualizado', exact: true }).waitFor();
  } finally { await browser.close(); }
});

test('resposta atrasada do perfil não restaura a sessão após sair', async () => {
  const { browser, page } = await abrir();
  try {
    let concluir, avisar;
    const liberacao = new Promise(resolve => { concluir = resolve; });
    const iniciada = new Promise(resolve => { avisar = resolve; });
    await page.route('**/api/**/me/', async route => {
      if (route.request().method() !== 'GET') return route.fallback();
      avisar();
      await liberacao;
      await route.fulfill({ json: { id: 1, nome: 'Resposta antiga', email: 'aluno@example.com' } });
    });
    await page.getByLabel('Nome completo', { exact: true }).fill('Nome atualizado');
    await page.getByRole('button', { name: 'Salvar alterações' }).click();
    await iniciada;
    await page.getByRole('button', { name: 'Sair', exact: true }).click();
    await page.waitForURL('**/login');
    const resposta = page.waitForResponse(r => r.url().endsWith('/me/') && r.request().method() === 'GET');
    concluir();
    await (await resposta).finished();
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    await page.evaluate(() => {
      history.pushState({}, '', '/perfil');
      window.dispatchEvent(new PopStateEvent('popstate'));
    });
    await page.waitForURL('**/login');
    assert.equal(await page.getByRole('heading', { level: 1, name: 'Perfil', exact: true }).count(), 0);
  } finally { await browser.close(); }
});
