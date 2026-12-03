const { test } = require('node:test');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

const baseURL = process.env.TEST_BASE_URL || 'http://localhost:5186';
const texto = 'Texto fictício sobre o acesso à leitura no Brasil. '.repeat(10);
const feedback = { topic_adherence: 'ON_TOPIC', topic_feedback: 'Atende ao tema.', summary: 'Texto organizado.',
  criteria: ['linguagem', 'tema', 'argumentacao', 'coesao', 'intervencao'].map(criterion => ({ criterion, score: 160, feedback: 'Bom desenvolvimento.' })),
  strengths: ['Clareza'], suggestions: ['Amplie os argumentos.'] };

async function preparar(page, { associado = false, disponivel = true } = {}) {
  const estado = { analises: 0, finalizado: false, payload: null, original: null,
    redacao: { id: 1, topic_id: 1, mock_exam_id: associado ? 10 : null, text: '', version: 1, status: 'DRAFT',
      analysis_attempts: 0, topic: { theme: 'Caminhos para ampliar o acesso à leitura no Brasil', is_mock: true }, storage_mode: 'mock' } };
  await page.route('**/api/**', async route => {
    const url = new URL(route.request().url());
    const path = url.pathname;
    const method = route.request().method();
    let data = {}, status = 200;
    if (path.endsWith('/me/')) data = { id: 1, nome: 'Aluno' };
    else if (path.endsWith('/exams/')) data = [{ id: 1, name: 'ENEM 2023' }];
    else if (path.endsWith('/editions/')) data = [{ id: 1, name: '2023' }];
    else if (path.endsWith('/subjects/')) data = [{ id: 4, name: 'Matemática' }];
    else if (path.endsWith('/languages/')) data = [{ id: 3, name: '-' }];
    else if (path.endsWith('/difficulty-levels/')) data = [{ id: 2, name: 'Médio' }];
    else if (path.endsWith('/essay-options/')) data = { available: disponivel };
    else if (path.endsWith('/practice/recommendation/')) data = { total_points: 20, subjects: [] };
    else if (path.endsWith('/essays/') && method === 'POST') { data = estado.redacao; status = 201; }
    else if (path.endsWith('/essays/')) data = { count: 1, results: [estado.redacao] };
    else if (/\/essays\/\d+\/retake\/$/.test(path)) {
      estado.original = structuredClone(estado.redacao);
      estado.redacao = { ...estado.redacao, id: 2, previous_attempt_id: 1, status: 'DRAFT', text: '', points: null, version: 1 };
      data = estado.redacao; status = 201;
    } else if (/\/essays\/\d+\/(analyze|retry-analysis)\/$/.test(path)) {
      estado.analises++;
      if (!associado && estado.analises === 1) {
        estado.redacao = { ...estado.redacao, status: 'FAILED', analysis_attempts: 1 };
        data = { detail: 'Análise temporariamente indisponível.' }; status = 503;
      } else { estado.redacao = { ...estado.redacao, status: 'COMPLETED', estimated_score: 800, points: 80, feedback }; data = estado.redacao; }
    } else if (/\/essays\/\d+\/submit\/$/.test(path)) {
      const payload = route.request().postDataJSON();
      assert.equal(payload.ai_processing_consent, true);
      estado.redacao = { ...estado.redacao, ...payload, status: 'PENDING', version: estado.redacao.version + 1 }; data = estado.redacao; status = 202;
    } else if (/\/essays\/\d+\/$/.test(path)) {
      if (method === 'PATCH') {
        const payload = route.request().postDataJSON();
        estado.redacao = { ...estado.redacao, ...payload, text: payload.text.trim(), version: estado.redacao.version + 1 };
      }
      data = estado.redacao;
    } else if (path.endsWith('/mock-exams/history/')) data = { count: 0, results: [] };
    else if (path.endsWith('/mock-exams/') && method === 'POST') {
      estado.geracao = route.request().postDataJSON(); data = { id: 10 }; status = 201;
    }
    else if (path.endsWith('/mock-exams/10/submit/')) {
      estado.payload = route.request().postDataJSON();
      assert.equal(estado.payload.essay.ai_processing_consent, true);
      estado.finalizado = true;
      estado.redacao = { ...estado.redacao, ...estado.payload.essay, status: 'PENDING' };
      data = { id: 10 }; status = 201;
    } else if (path.endsWith('/mock-exams/10/result/')) {
      status = estado.finalizado ? 200 : 404;
      data = estado.finalizado ? { total_questions: 1, correct_answers: 1, incorrect_answers: 0, score_percentage: 100, points: 20,
        answers: [{ question_id: 1, selected_alternative_id: 10, correct_alternative_id: 10 }] } : { detail: 'Ainda não finalizado.' };
    } else if (path.endsWith('/mock-exams/10/')) data = { id: 10, parameters: { include_essay: true }, essay: estado.redacao,
      questions: [{ id: 1, nr_ordem: 1, statement: 'Questão de demonstração', alternatives: [{ id: 10, letter: 'A', text: 'Alternativa de teste' }] }], answers: [] };
    await route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(data) });
  });
  return estado;
}

test('redação avulsa: salva, retoma, autoriza pelo envio e preserva texto após falha', async () => {
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
  try {
    const page = await browser.newPage();
    const estado = await preparar(page);
    await page.goto(`${baseURL}/exercicios`);
    await page.getByRole('button', { name: 'Começar redação', exact: true }).click();
    await page.getByLabel('Seu texto', { exact: true }).fill('Texto curto');
    assert.equal(await page.getByRole('button', { name: 'Enviar para análise por IA', exact: true }).isDisabled(), true);
    await page.getByLabel('Seu texto', { exact: true }).fill(texto);
    assert.equal(await page.getByRole('checkbox').count(), 0);
    await page.getByRole('button', { name: 'Salvar rascunho', exact: true }).click();
    await page.getByRole('status').filter({ hasText: 'Rascunho salvo.' }).waitFor();
    await page.reload();
    await page.getByLabel('Seu texto', { exact: true }).waitFor();
    assert.equal(await page.getByLabel('Seu texto', { exact: true }).inputValue(), texto.trim());
    await page.getByRole('button', { name: 'Enviar para análise por IA', exact: true }).click();
    await page.getByRole('button', { name: 'Solicitar análise', exact: true }).click();
    await page.getByRole('button', { name: 'Tentar análise novamente', exact: true }).waitFor();
    assert.equal(estado.redacao.text, texto.trim());
    await page.getByRole('button', { name: 'Tentar análise novamente', exact: true }).click();
    await page.getByText('800 / 1000', { exact: true }).waitFor();
    assert.equal(estado.analises, 2);
    await page.getByRole('link', { name: 'Minhas provas' }).click();
    await page.getByRole('button', { name: 'Refazer redação', exact: true }).click();
    await page.getByLabel('Seu texto', { exact: true }).waitFor();
    assert.equal(await page.getByLabel('Seu texto', { exact: true }).inputValue(), '');
    assert.equal(estado.original.status, 'COMPLETED');
  } finally { await browser.close(); }
});

test('simulado: redação aparece após questões e resultado objetivo é preservado', async () => {
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
  try {
    const page = await browser.newPage();
    const estado = await preparar(page, { associado: true });
    await page.goto(`${baseURL}/exercicios?simulado=10`);
    await page.getByRole('radio').check();
    await page.getByRole('button', { name: 'Continuar para redação', exact: true }).click();
    await page.getByLabel('Seu texto', { exact: true }).fill(texto);
    await page.getByRole('button', { name: 'Finalizar simulado e enviar para análise por IA', exact: true }).click();
    await page.getByRole('heading', { name: 'Resultado do Simulado', exact: true }).waitFor();
    assert.equal(estado.payload.essay.text, texto.trim());
    assert.equal(estado.payload.answers[0].alternative_id, 10);
    await page.getByRole('button', { name: 'Solicitar análise', exact: true }).click();
    await page.getByText('+100 pontos conquistados', { exact: true }).waitFor();
    assert.equal(estado.analises, 1);
  } finally { await browser.close(); }
});

test('geração envia include_essay e permite escrever em tela pequena', async () => {
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    const estado = await preparar(page, { associado: true });
    await page.goto(`${baseURL}/simulado`);
    await page.getByLabel('Exame', { exact: true }).selectOption('1');
    await page.getByRole('checkbox', { name: 'Matemática', exact: true }).check();
    await page.getByRole('radio', { name: 'Médio', exact: true }).check();
    await page.getByRole('checkbox', { name: /Incluir redação/ }).check();
    await page.getByRole('button', { name: 'Gerar simulado', exact: true }).click();
    await page.waitForURL('**/exercicios?simulado=10');
    await page.getByText('Questão de demonstração', { exact: true }).waitFor();
    await page.getByRole('radio').check();
    await page.getByRole('button', { name: 'Continuar para redação', exact: true }).click();
    await page.getByLabel('Seu texto', { exact: true }).fill(texto);
    assert.equal(estado.geracao.include_essay, true);
    assert.deepEqual(estado.geracao.subject_ids, [4]);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth), false);
    if (process.env.ESSAY_SCREENSHOT) await page.screenshot({ path: process.env.ESSAY_SCREENSHOT, fullPage: true });
  } finally { await browser.close(); }
});

test('recurso desligado mantém prática sem oferecer redação', async () => {
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
  try {
    const page = await browser.newPage();
    await preparar(page, { disponivel: false });
    await page.goto(`${baseURL}/exercicios`);
    await page.getByRole('button', { name: 'Iniciar prática', exact: true }).waitFor();
    assert.equal(await page.getByRole('button', { name: 'Começar redação', exact: true }).count(), 0);
  } finally { await browser.close(); }
});

test('texto e feedback com HTML são exibidos sem executar scripts', async () => {
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
  try {
    const page = await browser.newPage();
    const estado = await preparar(page);
    const html = '<img src="x" onerror="window.executouRedacao=true">';
    estado.redacao = { ...estado.redacao, text: html, status: 'COMPLETED', estimated_score: 800, points: 80,
      feedback: { ...feedback, summary: html } };
    await page.goto(`${baseURL}/redacao?id=1`);
    await page.getByText('800 / 1000', { exact: true }).waitFor();
    await page.getByText('Ver texto enviado', { exact: true }).click();
    assert.equal(await page.getByText(html, { exact: true }).count(), 2);
    assert.equal(await page.locator('section img').count(), 0);
    assert.equal(await page.evaluate(() => window.executouRedacao), undefined);
    assert.equal(estado.analises, 0);
  } finally { await browser.close(); }
});

test('resultado já corrigido em outra aba atualiza os pontos sem nova análise', async () => {
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
  try {
    const page = await browser.newPage();
    const estado = await preparar(page, { associado: true });
    estado.finalizado = true;
    const pendente = { ...estado.redacao, status: 'PENDING' };
    estado.redacao = { ...estado.redacao, status: 'COMPLETED', estimated_score: 800, points: 80, feedback };
    await page.route('**/mock-exams/10/', route => route.fulfill({ status: 200,
      contentType: 'application/json', body: JSON.stringify({ id: 10, parameters: { include_essay: true }, essay: pendente,
        questions: [{ id: 1, nr_ordem: 1, statement: 'Questão de demonstração', alternatives: [{ id: 10, letter: 'A', text: 'Alternativa de teste' }] }] }) }));
    await page.goto(`${baseURL}/resultado?simulado=10`);
    await page.getByText('+100 pontos conquistados', { exact: true }).waitFor();
    assert.equal(estado.analises, 0);
  } finally { await browser.close(); }
});

test('última tentativa interrompida pode ser encerrada sem quarta chamada à IA', async () => {
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
  try {
    const page = await browser.newPage();
    const estado = await preparar(page);
    estado.redacao = { ...estado.redacao, status: 'ANALYZING', analysis_attempts: 3,
      analysis_started_at: new Date(Date.now() - 180000).toISOString() };
    let recuperacoes = 0;
    await page.route('**/essays/1/retry-analysis/', route => {
      recuperacoes++;
      estado.redacao = { ...estado.redacao, status: 'FAILED' };
      return route.fulfill({ status: 409, contentType: 'application/json', body: JSON.stringify({ detail: 'Limite de três tentativas atingido.' }) });
    });
    await page.goto(`${baseURL}/redacao?id=1`);
    await page.getByRole('button', { name: 'Recuperar análise interrompida', exact: true }).click();
    await page.getByRole('status').filter({ hasText: 'Seu texto foi preservado.' }).waitFor();
    assert.equal(await page.getByRole('button', { name: 'Tentar análise novamente', exact: true }).isDisabled(), true);
    assert.equal(recuperacoes, 1);
    assert.equal(estado.analises, 0);
  } finally { await browser.close(); }
});

test('editor conta caracteres Unicode como o backend e bloqueia excesso', async () => {
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
  try {
    const page = await browser.newPage();
    await preparar(page);
    await page.goto(`${baseURL}/redacao?id=1`);
    const campo = page.getByLabel('Seu texto', { exact: true });
    const enviar = page.getByRole('button', { name: 'Enviar para análise por IA', exact: true });
    await campo.fill('😀'.repeat(299));
    await page.getByText(/^299 \/ 12\.000 caracteres/).waitFor();
    assert.equal(await enviar.isDisabled(), true);
    await campo.fill('😀'.repeat(300));
    assert.equal(await enviar.isEnabled(), true);
    await campo.fill('😀'.repeat(12000));
    await page.getByText(/^12000 \/ 12\.000 caracteres/).waitFor();
    assert.equal(await enviar.isEnabled(), true);
    await campo.fill('a'.repeat(12001));
    await page.getByRole('alert').filter({ hasText: 'ultrapassa o limite' }).waitFor();
    assert.equal(await enviar.isDisabled(), true);
    assert.equal(await page.getByRole('button', { name: 'Salvar rascunho', exact: true }).isDisabled(), true);
  } finally { await browser.close(); }
});

test('histórico permite recuperar falhas e limpa a mensagem após carregar', async () => {
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome', headless: true });
  try {
    const page = await browser.newPage();
    const estado = await preparar(page);
    let fase = 'opcoes', listagens = 0;
    await page.route('**/essay-options/', route => {
      return route.fulfill({ status: fase === 'opcoes' ? 503 : 200, contentType: 'application/json',
        body: JSON.stringify(fase === 'opcoes' ? { detail: 'Falha ao consultar disponibilidade.' } : { available: true }) });
    });
    await page.route(/\/essays\/\?limit=/, route => {
      listagens++;
      return route.fulfill({ status: fase === 'lista' ? 503 : 200, contentType: 'application/json',
        body: JSON.stringify(fase === 'lista' ? { detail: 'Falha ao consultar histórico.' } : { count: 1, results: [estado.redacao] }) });
    });
    await page.goto(`${baseURL}/provas`);
    await page.getByRole('alert').filter({ hasText: 'Falha ao consultar disponibilidade.' }).waitFor();
    fase = 'lista';
    await page.getByRole('button', { name: 'Tentar carregar redações novamente', exact: true }).click();
    await page.getByRole('alert').filter({ hasText: 'Falha ao consultar histórico.' }).waitFor();
    fase = 'sucesso';
    await page.getByRole('button', { name: 'Tentar carregar redações novamente', exact: true }).click();
    await page.getByRole('heading', { name: 'Redação #1', exact: true }).waitFor();
    assert.equal(await page.getByRole('alert').count(), 0);
    assert.equal(listagens, 2);
  } finally { await browser.close(); }
});
