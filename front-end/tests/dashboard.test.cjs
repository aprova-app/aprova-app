const { test } = require('node:test');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { tmpdir } = require('node:os');
const { join } = require('node:path');

const baseURL = process.env.TEST_BASE_URL || 'http://localhost:5176';
const resultado = (id, acertos, erros, dia = id) => ({
  id, correct_answers: acertos, incorrect_answers: erros, question_count: acertos + erros,
  accuracy_percentage: Math.round(10000 * acertos / (acertos + erros)) / 100,
  finished_at: `2026-01-${String(dia).padStart(2, '0')}T12:00:00Z`, kind: 'MOCK_EXAM', retake_of: null,
});
const historico = () => ({ completed_exams: 2, correct_answers: 11, incorrect_answers: 4,
  answered_questions: 15, accuracy_percentage: 73.33, subjects: [
    { subject_id: 42, name: 'matematica', answered_questions: 10, accuracy_percentage: 80 },
    { subject_id: 7, name: 'linguagens', answered_questions: 5, accuracy_percentage: 60 },
  ], recent_exams: [resultado(2, 4, 1), resultado(1, 7, 3)],
});

async function abrir(opcoes = {}) {
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
  const page = await browser.newPage();
  const estado = { usuario: { id: 1, nome: 'Aluno Sprint 4' }, dados: historico(), pontos: 10, falha: false, consultas: 0, ...opcoes };
  await page.route('**/api/**', async route => {
    const url = new URL(route.request().url());
    let status = 200, data = {};
    if (url.pathname.endsWith('/me/')) {
      status = estado.usuario ? 200 : 401;
      data = estado.usuario || { detail: 'Não autenticado' };
    } else if (url.pathname.endsWith('/token/refresh/')) {
      status = 401;
    } else if (url.pathname.endsWith('/logout/')) {
      estado.usuario = null;
    } else if (url.pathname.endsWith('/dashboard/')) {
      estado.consultas++;
      status = estado.falha ? 500 : 200;
      data = estado.falha ? { detail: 'Falha de teste' } : estado.dados;
    } else if (url.pathname.endsWith('/recommendation/')) data = { total_points: estado.pontos, subjects: [] };
    else if (url.pathname.endsWith('/daily-challenge/')) data = { status: 'AVAILABLE', question_count: 5 };
    else if (url.pathname.endsWith('/essay-options/')) data = { available: false };
    else if (url.pathname.endsWith('/history/')) data = { count: 2, page: 1, results: [
      { id: 2, status: 'COMPLETED', score_percentage: 80, points: 0, question_count: 10, parameters: { subject_ids: [4] }, created_at: '2026-01-02T12:00:00Z' },
      { id: 1, status: 'COMPLETED', score_percentage: 40, points: 0, question_count: 10, parameters: { subject_ids: [4] }, created_at: '2026-01-01T12:00:00Z' },
    ] };
    await route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(data) });
  });
  return { browser, page, estado };
}

test('início direciona ao perfil com totais ponderados e áreas reais', async () => {
  const { browser, page } = await abrir();
  try {
    await page.goto(`${baseURL}/painel`);
    await page.getByRole('heading', { name: /Bem-vindo, Aluno Sprint 4/ }).waitFor();
    await page.getByRole('region', { name: 'Atividades recentes' }).getByText('70% de acerto', { exact: true }).waitFor();
    assert.equal(await page.getByRole('region', { name: 'Resumo do desempenho' }).count(), 0);
    const areas = page.getByRole('region', { name: 'Acertos por matéria' });
    await areas.getByText('80%', { exact: true }).waitFor();
    await areas.getByText('60%', { exact: true }).waitFor();
    await page.getByRole('link', { name: 'Ver meu desempenho', exact: true }).click();
    await page.getByRole('heading', { level: 1, name: 'Perfil', exact: true }).waitFor();
    const resumo = page.getByRole('region', { name: 'Resumo do desempenho' });
    for (const [titulo, esperado] of [['Provas concluídas', '2'], ['Acertos', '11'], ['Erros', '4'], ['Taxa geral de acertos', '73,33%']]) {
      const card = resumo.getByRole('heading', { name: titulo, exact: true }).locator('..').locator('..');
      await card.getByText(esperado, { exact: true }).waitFor();
    }
    assert.equal(await page.getByRole('region', { name: 'Acertos por matéria' }).count(), 0);
    assert.equal(await page.getByText('Faça login para acompanhar seu histórico.', { exact: true }).count(), 0);
  } finally { await browser.close(); }
});

test('pontos atualizam ao retornar à janela sem recarregar a página', async () => {
  const { browser, page, estado } = await abrir();
  try {
    await page.goto(`${baseURL}/painel`);
    const card = page.getByRole('heading', { name: 'Pontuação', exact: true }).locator('..').locator('..');
    await card.getByText('10', { exact: true }).waitFor();
    estado.pontos = 90;
    await page.evaluate(() => window.dispatchEvent(new Event('focus')));
    await card.getByText('90', { exact: true }).waitFor();
  } finally { await browser.close(); }
});

test('numeração exibida é individual e links preservam os IDs globais', async () => {
  const original = { ...resultado(44, 1, 0, 1), number: 1 };
  const nova = { ...resultado(90, 1, 0, 2), number: 2, retake_of: 44, retake_number: 1 };
  const { browser, page } = await abrir({ dados: { ...historico(), recent_exams: [nova, original] } });
  try {
    await page.route('**/api/**', async route => {
      if (!route.request().url().includes('/mock-exams/history/')) return route.fallback();
      await route.fulfill({ json: { count: 2, page: 1, results: [
        { id: 90, number: 2, retake_number: 1, status: 'COMPLETED', parameters: { retake_of: 44 }, created_at: nova.finished_at, question_count: 1 },
        { id: 44, number: 1, status: 'COMPLETED', parameters: {}, created_at: original.finished_at, question_count: 1 },
      ] } });
    });
    await page.goto(`${baseURL}/painel`);
    const recentes = page.getByRole('region', { name: 'Atividades recentes' });
    await recentes.getByRole('heading', { name: 'Simulado #1', exact: true }).waitFor();
    assert.equal(await recentes.getByRole('link', { name: 'Ver resultado da prova #1', exact: true }).getAttribute('href'), '/resultado?simulado=44');
    await recentes.getByText('Nova tentativa da prova #1', { exact: true }).waitFor();
    await page.getByRole('link', { name: 'Ver meu desempenho', exact: true }).click();
    const evolucao = page.getByRole('region', { name: 'Evolução do desempenho' });
    await evolucao.getByRole('link', { name: 'Prova #1', exact: true }).waitFor();
    assert.equal(await evolucao.getByRole('link', { name: 'Prova #1', exact: true }).getAttribute('href'), '/resultado?simulado=44');
    await page.getByRole('link', { name: 'Ver histórico de provas', exact: true }).click();
    await page.getByRole('heading', { name: 'Simulado #1', exact: true }).waitFor();
    await page.getByRole('heading', { name: 'Simulado #2', exact: true }).waitFor();
    await page.getByText('Nova tentativa da prova #1', { exact: true }).waitFor();
    assert.equal(await page.getByRole('button', { name: 'Refazer prova #2', exact: true }).count(), 1);
  } finally { await browser.close(); }
});

test('CT02: visitante é redirecionado sem consultar estatísticas privadas', async () => {
  const { browser, page, estado } = await abrir({ usuario: null });
  try {
    await page.goto(`${baseURL}/painel`);
    await page.waitForURL('**/login');
    assert.equal(estado.consultas, 0);
    assert.equal(await page.getByRole('region', { name: 'Resumo do desempenho' }).count(), 0);
  } finally { await browser.close(); }
});

test('CT07: sem resultados mostra zero e estado vazio, sem atividades inventadas', async () => {
  const dados = { completed_exams: 0, answered_questions: 0, correct_answers: 0,
    incorrect_answers: 0, accuracy_percentage: 0, subjects: [], recent_exams: [] };
  const { browser, page } = await abrir({ dados });
  try {
    await page.goto(`${baseURL}/painel`);
    await page.getByText('Nenhuma prova concluída ainda.', { exact: true }).waitFor();
    await page.getByRole('link', { name: 'Ver meu desempenho', exact: true }).click();
    await page.getByRole('heading', { level: 1, name: 'Perfil', exact: true }).waitFor();
    const resumo = page.getByRole('region', { name: 'Resumo do desempenho' });
    await resumo.getByText('0%', { exact: true }).waitFor();
    assert.equal(await resumo.getByText('0', { exact: true }).count(), 3);
    assert.equal(await page.getByText('Nova matéria disponível', { exact: true }).count(), 0);
    assert.equal(await page.getByRole('link', { name: /Ver resultado da prova/ }).count(), 0);
  } finally { await browser.close(); }
});

test('perfil atualiza dados e preserva resultados ao recarregar e acessar novamente', async () => {
  const { browser, page, estado } = await abrir();
  try {
    await page.goto(`${baseURL}/perfil`);
    const taxa = page.getByRole('region', { name: 'Resumo do desempenho' });
    await taxa.getByText('73,33%', { exact: true }).waitFor();
    await page.reload();
    await taxa.getByText('73,33%', { exact: true }).waitFor();
    // Iniciar uma atividade sem resultado não altera o resumo retornado.
    await page.getByRole('link', { name: 'Ver histórico de provas', exact: true }).click();
    await page.goto(`${baseURL}/perfil`);
    await taxa.getByText('73,33%', { exact: true }).waitFor();
    estado.dados = { ...historico(), completed_exams: 3, answered_questions: 20,
      correct_answers: 15, incorrect_answers: 5, accuracy_percentage: 75,
      recent_exams: [resultado(3, 4, 1), ...historico().recent_exams] };
    await page.goto(`${baseURL}/perfil`);
    await taxa.getByText('75%', { exact: true }).waitFor();
    await taxa.getByRole('heading', { name: 'Provas concluídas', exact: true }).locator('..').locator('..').getByText('3', { exact: true }).waitFor();
    await page.getByRole('button', { name: 'Sair', exact: true }).click();
    await page.waitForURL('**/login');
    estado.usuario = { id: 1, nome: 'Aluno Sprint 4' };
    await page.goto(`${baseURL}/perfil`);
    await taxa.getByText('75%', { exact: true }).waitFor();
  } finally { await browser.close(); }
});

test('CT10: outra conta não recebe os indicadores exibidos na anterior', async () => {
  const { browser, page, estado } = await abrir();
  try {
    await page.goto(`${baseURL}/perfil`);
    await page.getByRole('region', { name: 'Resumo do desempenho' }).getByText('73,33%', { exact: true }).waitFor();
    await page.getByRole('button', { name: 'Sair', exact: true }).click();
    await page.waitForURL('**/login');
    estado.usuario = { id: 2, nome: 'Outra conta' };
    estado.dados = { ...historico(), completed_exams: 1, answered_questions: 10,
      correct_answers: 0, incorrect_answers: 10, accuracy_percentage: 0,
      subjects: [], recent_exams: [resultado(9, 0, 10)] };
    await page.goto(`${baseURL}/perfil`);
    await page.getByRole('heading', { name: 'Outra conta', exact: true }).waitFor();
    await page.getByRole('region', { name: 'Resumo do desempenho' }).getByText('0%', { exact: true }).waitFor();
    assert.equal(await page.getByText('73,33%', { exact: true }).count(), 0);
    assert.equal(await page.getByRole('link', { name: 'Ver resultado da prova #1', exact: true }).count(), 0);
  } finally { await browser.close(); }
});

test('CT11,12,13,16,17: histórico, evolução e atividades reais preservam as tentativas', async () => {
  const a = resultado(1, 4, 6), b = { ...resultado(2, 8, 2), retake_of: 1 };
  const { browser, page } = await abrir({ dados: { ...historico(), recent_exams: [b, a] } });
  try {
    await page.goto(`${baseURL}/painel`);
    const recentes = page.getByRole('region', { name: 'Atividades recentes' });
    await recentes.getByText('80% de acerto', { exact: true }).waitFor();
    await recentes.getByText('40% de acerto', { exact: true }).waitFor();
    const itens = recentes.getByRole('listitem');
    assert.match(await itens.nth(0).innerText(), /Simulado #2/);
    assert.match(await itens.nth(1).innerText(), /Simulado #1/);
    await recentes.getByText('Nova tentativa da prova #1', { exact: true }).waitFor();
    assert.equal(await recentes.getByRole('link', { name: 'Ver resultado da prova #2', exact: true }).getAttribute('href'), '/resultado?simulado=2');
    await page.getByRole('link', { name: 'Ver meu desempenho', exact: true }).click();
    await page.getByRole('heading', { level: 1, name: 'Perfil', exact: true }).waitFor();
    const evolucao = page.getByRole('region', { name: 'Evolução do desempenho' });
    await evolucao.getByRole('meter').first().waitFor();
    assert.equal(await evolucao.getByRole('meter').nth(0).getAttribute('aria-valuenow'), '40');
    assert.equal(await evolucao.getByRole('meter').nth(1).getAttribute('aria-valuenow'), '80');
    await page.getByRole('link', { name: 'Ver histórico de provas', exact: true }).click();
    await page.waitForURL('**/provas');
    await page.getByText('40% de acerto', { exact: true }).waitFor();
    await page.getByText('80% de acerto', { exact: true }).waitFor();
  } finally { await browser.close(); }
});

test('falha de API não mostra zero como sucesso e permite tentar novamente', async () => {
  const { browser, page, estado } = await abrir({ falha: true });
  try {
    await page.goto(`${baseURL}/perfil`);
    await page.getByRole('alert').filter({ hasText: 'Não foi possível carregar seu desempenho' }).waitFor();
    const resumo = page.getByRole('region', { name: 'Resumo do desempenho' });
    assert.equal(await resumo.getByText('--', { exact: true }).count(), 4);
    estado.falha = false;
    await page.getByRole('button', { name: 'Tentar novamente', exact: true }).click();
    await resumo.getByText('73,33%', { exact: true }).waitFor();
    assert.equal(await page.getByRole('alert').count(), 0);
  } finally { await browser.close(); }
});

test('CT18: dashboard legível e sem rolagem horizontal em computador e celular', async () => {
  const { browser, page } = await abrir();
  try {
    await page.goto(`${baseURL}/painel`);
    await page.getByRole('region', { name: 'Atividades recentes' }).getByRole('listitem').first().waitFor();
    for (const width of [1920, 1440, 768, 390, 320]) {
      await page.setViewportSize({ width, height: 950 });
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `Largura ${width}`);
      for (const nome of ['Resumo do desempenho', 'Evolução do desempenho']) {
        assert.equal(await page.getByRole('region', { name: nome }).count(), 0);
      }
      const desafio = await page.getByRole('heading', { name: 'Desafio diário', exact: true }).boundingBox();
      const iniciar = await page.getByRole('button', { name: 'Começar desafio', exact: true }).boundingBox();
      assert.ok(iniciar.y - desafio.y < 600, 'O card do desafio não deve ocupar a altura de toda a coluna');
      if ([1440, 390].includes(width)) {
        await page.screenshot({ path: join(tmpdir(), `aprova-dashboard-sprint4-${width}.png`), fullPage: true });
      }
    }
  } finally { await browser.close(); }
});

test('início mantém pontuação e desafio no topo, com atividades abaixo', async () => {
  const { browser, page } = await abrir();
  try {
    await page.setViewportSize({ width: 1440, height: 1000 });
    await page.goto(`${baseURL}/painel`);
    await page.getByRole('region', { name: 'Atividades recentes' }).getByRole('listitem').first().waitFor();
    const pontos = page.getByRole('heading', { name: 'Pontuação', exact: true }).locator('..').locator('..');
    const desafio = page.getByRole('heading', { name: 'Desafio diário', exact: true }).locator('..').locator('..');
    const atividades = page.getByRole('region', { name: 'Atividades recentes' });
    const materias = page.getByRole('region', { name: 'Acertos por matéria' });
    const posicaoMaterias = await materias.boundingBox();
    const [p, d, at] = await Promise.all([pontos, desafio, atividades].map(el => el.boundingBox()));
    assert.ok(at.x < posicaoMaterias.x && Math.abs(at.y - posicaoMaterias.y) < 2, 'Atividades à esquerda e matérias à direita');
    assert.ok(p.x < d.x && Math.abs(p.y - d.y) < 2, 'Pontuação à esquerda e desafio à direita devem iniciar no topo');
    assert.ok(at.y >= Math.max(p.y + p.height, d.y + d.height), 'Atividades devem ficar abaixo dos dois cards');
    assert.ok(d.y + d.height < 1000, 'O desafio deve estar visível na entrada');
    await page.setViewportSize({ width: 390, height: 950 });
    const dm = await desafio.boundingBox(), pm = await pontos.boundingBox();
    assert.ok(dm.y < pm.y && dm.y + dm.height < 950, 'No celular, o desafio vem primeiro e permanece visível');
  } finally { await browser.close(); }
});

test('perfil reúne indicadores e as dez últimas conclusões', async () => {
  const atividades = Array.from({ length: 10 }, (_, i) => resultado(i + 1, 5, 5)).reverse();
  const { browser, page } = await abrir({ dados: { completed_exams: 10, answered_questions: 100,
    correct_answers: 50, incorrect_answers: 50, accuracy_percentage: 50, subjects: [], recent_exams: atividades } });
  try {
    await page.goto(`${baseURL}/painel`);
    assert.equal(await page.getByRole('region', { name: 'Evolução do desempenho' }).count(), 0);
    await page.getByRole('link', { name: 'Ver meu desempenho', exact: true }).click();
    await page.waitForURL('**/perfil');
    await page.getByRole('heading', { level: 1, name: 'Perfil', exact: true }).waitFor();
    const resumo = page.getByRole('region', { name: 'Resumo do desempenho' });
    await resumo.getByText('50%', { exact: true }).waitFor();
    assert.equal(await resumo.getByText('50', { exact: true }).count(), 2);
    await resumo.getByText('10', { exact: true }).waitFor();
    assert.equal(await page.getByRole('region', { name: 'Evolução do desempenho' }).getByRole('meter').count(), 10);
    assert.equal(await page.getByRole('link', { name: 'Ver histórico de provas', exact: true }).getAttribute('href'), '/provas');
    for (const width of [1440, 390, 320]) {
      await page.setViewportSize({ width, height: 1000 });
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `Perfil em ${width}px`);
    }
  } finally { await browser.close(); }
});
