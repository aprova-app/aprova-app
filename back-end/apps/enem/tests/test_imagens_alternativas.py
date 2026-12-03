from django.test import SimpleTestCase

from apps.enem.views.catalogos import _normalize_alternative_asset, _normalize_asset_url


class ImagensAlternativasTest(SimpleTestCase):
    def test_imagem_em_markdown_preserva_caminho(self):
        self.assertEqual(
            _normalize_alternative_asset('![A](https://tactify.com.br/minio/aprova-images/2023/a.png)'),
            '![A](/minio/aprova-images/2023/a.png)',
        )

    def test_preserva_outros_hosts_texto_e_valores_vazios(self):
        for valor in (None, '', '-', '1500', 'https://example.org/imagem.png',
                      '/minio/aprova-images/2023/a.png'):
            with self.subTest(valor=valor):
                self.assertEqual(_normalize_alternative_asset(valor), valor)


class ImagensEnunciadoTest(SimpleTestCase):
    def test_minio_de_qualquer_host_tactify_vira_caminho_relativo(self):
        for origem in ('http://tactify.com.br', 'https://tactify.com.br',
                       'http://www.tactify.com.br', 'https://www.tactify.com.br'):
            with self.subTest(origem=origem):
                self.assertEqual(
                    _normalize_asset_url(f'Texto ![]({origem}/minio/aprova-images//2010/q.jpg) fim'),
                    'Texto ![](/minio/aprova-images//2010/q.jpg) fim',
                )

    def test_formula_latex_vira_texto(self):
        self.assertEqual(
            _normalize_asset_url(
                r'em que ![1 \leq i \leq 5](http://tactify.com.br/minio/aprova-images//2018/q/a.latex) e'),
            r'em que 1 \leq i \leq 5 e',
        )

    def test_mantem_url_legada_e_valores_vazios(self):
        self.assertEqual(_normalize_asset_url('https://tactify.com.br/aprovapp/2023/q.png'),
                         'https://enem.dev/2023/q.png')
        self.assertIsNone(_normalize_asset_url(None))
        self.assertEqual(_normalize_asset_url('http://www.agricultura.gov.br/'),
                         'http://www.agricultura.gov.br/')
