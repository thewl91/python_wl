import asyncio
from playwright.async_api import async_playwright

BASE = 'http://127.0.0.1:8943/index-test.html'

async def set_code(page, txt):
    await page.evaluate("""(t) => {
      const c = document.getElementById('code');
      c.value = t;
      c.dispatchEvent(new Event('input', {bubbles: true}));
    }""", txt)
    await page.wait_for_timeout(300)

async def run_and_wait(page, needle, timeout=15000):
    await page.click('#run')
    await page.wait_for_function(
        """(n) => document.getElementById('out').textContent.includes(n)""",
        arg=needle, timeout=timeout)

async def wait_for_output(page, needle, timeout=15000):
    # espera o texto aparecer SEM clicar em Executar (o programa ja esta rodando)
    await page.wait_for_function(
        """(n) => document.getElementById('out').textContent.includes(n)""",
        arg=needle, timeout=timeout)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        errors = []
        page = await b.new_page(viewport={'width': 390, 'height': 844})
        page.on('pageerror', lambda e: errors.append('PAGE:' + str(e)))
        page.on('console', lambda m: errors.append('CONSOLE:' + m.text) if m.type == 'error' else None)
        await page.goto(BASE, wait_until='domcontentloaded')

        # 1 - carrega e o interpretador fica pronto
        await page.wait_for_function("() => window.Sk && window.Sk.builtinFiles", timeout=20000)
        await page.wait_for_function("() => window.skReady", timeout=20000)
        ok = await page.evaluate("() => window.skReady.then(v => v)")
        st = await page.text_content('#st')
        print('1 interpretador pronto:', ok, '| status:', st)
        assert ok, 'FALHOU: Skulpt nao carregou'
        # 1b - nome WL Estúdio Python, favicon da logo e zoom travado
        assert await page.title() == 'WL Estúdio Python', 'FALHOU: titulo da aba nao e WL Estúdio Python'
        assert (await page.text_content('h1')).strip() == 'WL Estúdio Python', 'FALHOU: h1 nao e WL Estúdio Python'
        fav = await page.evaluate("() => { const l = document.querySelector('link[rel=icon]'); return l ? l.href.slice(0, 30) : null; }")
        assert fav and fav.startswith('data:image/jpeg;base64,'), 'FALHOU: favicon nao e a logo'
        assert await page.evaluate("() => !!document.querySelector('link[rel=apple-touch-icon]')"), 'FALHOU: apple-touch-icon ausente'
        vp = await page.evaluate("() => document.querySelector('meta[name=viewport]').content")
        assert 'user-scalable=no' in vp and 'maximum-scale=1' in vp, f'FALHOU: viewport permite zoom: {vp}'
        assert 'WL Estúdio Python' in await page.input_value('#code'), 'FALHOU: exemplo de entrada sem WL Estúdio Python'
        print('1b nome + favicon + sem zoom OK')

        # 2 - print simples
        await set_code(page, "print('ola')")
        await run_and_wait(page, 'ola')
        print('2 print(ola) OK')

        # 3 - math e random
        await set_code(page, "import math, random\nprint(math.sqrt(16))\nprint(random.randint(1, 1))")
        await run_and_wait(page, '4.0')
        out = await page.text_content('#out')
        print('3 math+random OK:', '1' in out)
        assert '1' in out

        # 4 - input() via modal
        await set_code(page, 'n = int(input("Digite: "))\nprint("voce digitou", n)')
        await page.click('#run')
        await page.wait_for_selector('#mod:not([hidden])', timeout=10000)
        await page.fill('#minp', '42')
        await page.click('#mok')
        await page.wait_for_function(
            "() => document.getElementById('out').textContent.includes('voce digitou 42')",
            timeout=15000)
        print('4 input() via modal OK')

        # 5 - turtle desenha
        await page.select_option('#ex', 'Tartaruga — quadrado')
        await page.wait_for_timeout(400)
        assert 'turtle' in await page.input_value('#code'), 'FALHOU: exemplo de turtle nao carregou'
        await page.click('#run')
        await page.wait_for_function(
            """() => {
              const box = document.getElementById('turtle-box');
              if (box.hidden) return false;
              const cv = document.querySelector('#turtle-canvas canvas');
              if (!cv) return false;
              const ctx = cv.getContext('2d');
              const d = ctx.getImageData(0, 0, cv.width, cv.height).data;
              let n = 0;
              for (let i = 3; i < d.length; i += 4) { if (d[i] > 0) n++; }
              return n > 20;
            }""", timeout=20000)
        print('5 turtle desenhou (pixels nao-transparentes no canvas) OK')

        # 6 - sugestoes ao digitar
        await set_code(page, 'pri')
        await page.evaluate("""() => {
          const c = document.getElementById('code');
          c.focus(); c.setSelectionRange(3, 3);
          c.dispatchEvent(new Event('input', {bubbles: true}));
        }""")
        await page.wait_for_function(
            "() => [...document.querySelectorAll('#sug button')].some(b => b.textContent.includes('print'))",
            timeout=5000)
        print('6 sugestoes aparecem (print) OK')

        # 7 - salvar e recarregar
        await set_code(page, "print('arquivo salvo')")
        await page.fill('#name', 'teste1.py')
        await page.click('#save')
        await page.wait_for_timeout(400)
        await page.reload(wait_until='domcontentloaded')
        await page.wait_for_function("() => window.Sk && window.Sk.builtinFiles", timeout=20000)
        opts = await page.evaluate("() => [...document.querySelectorAll('#files option')].map(o => o.value)")
        print('7 arquivos apos recarregar:', opts)
        assert 'teste1.py' in opts, 'FALHOU: arquivo salvo nao apareceu apos recarregar'
        await page.select_option('#files', 'teste1.py')
        await page.wait_for_timeout(400)
        assert await page.input_value('#code') == "print('arquivo salvo')", 'FALHOU: conteudo do arquivo nao voltou'
        print('7 salvar + recarregar OK')

        # 8 - compartilhar por link
        await set_code(page, "print('codigo do link')")
        await page.click('#share')
        await page.wait_for_timeout(400)
        url = await page.evaluate("() => window.__lastShareUrl")
        print('8 link gerado:', (url or '')[:80], '...')
        assert url and '#c=' in url, 'FALHOU: link nao gerado'
        p2 = await b.new_page(viewport={'width': 390, 'height': 844})
        p2.on('pageerror', lambda e: errors.append('P2:' + str(e)))
        await p2.goto(url, wait_until='domcontentloaded')
        await p2.wait_for_function("() => window.Sk && window.Sk.builtinFiles", timeout=20000)
        await p2.wait_for_timeout(500)
        assert await p2.input_value('#code') == "print('codigo do link')", 'FALHOU: link nao carregou o codigo'
        print('8 compartilhar por link OK')

        # 9 - botao Parar interrompe loop infinito
        await set_code(page, "while True:\n    pass")
        await page.click('#run')
        await page.wait_for_timeout(1200)
        await page.click('#stop')
        await page.wait_for_function(
            "() => document.getElementById('st').textContent.includes('interrompida')",
            timeout=8000)
        print('9 Parar interrompeu o loop OK')

        # 10 - logo no cabecalho
        logo = await page.evaluate("""() => {
          const img = document.getElementById('logo');
          return {existe: !!img, carregou: img.complete && img.naturalWidth > 0, w: img.naturalWidth};
        }""")
        print('10 logo:', logo)
        assert logo['existe'] and logo['carregou'], 'FALHOU: logo nao apareceu'

        # 11 - app funciona com o Firebase bloqueado
        await page.route('**/gstatic.com/firebasejs/**', lambda r: r.abort())
        await page.reload(wait_until='domcontentloaded')
        await page.wait_for_function("() => window.Sk && window.Sk.builtinFiles", timeout=20000)
        pill = await page.text_content('#cloud')
        await set_code(page, "print('sem nuvem')")
        await page.fill('#name', 'offline.py')
        await page.click('#save')
        await page.wait_for_timeout(400)
        await run_and_wait(page, 'sem nuvem')
        print('11 Firebase bloqueado: pill =', pill, '| salvar+executar OK')
        assert 'off' in pill, 'FALHOU: indicador de nuvem deveria estar off'

        # 12 - animacao: quadrado andando se move + biblioteca animacao funciona
        grid_js = """() => {
          const cv = document.querySelector('#turtle-canvas canvas');
          if (!cv) return 'sem-canvas';
          const ctx = cv.getContext('2d');
          const d = ctx.getImageData(0, 0, cv.width, cv.height).data;
          const cols = 12, rows = 8, cw = Math.floor(cv.width / cols), ch = Math.floor(cv.height / rows);
          let s = '';
          for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
            let n = 0;
            for (let y = r * ch; y < (r + 1) * ch; y += 2) for (let x = c * cw; x < (c + 1) * cw; x += 2) {
              if (d[(y * cv.width + x) * 4 + 3] > 0) n++;
            }
            s += n > 0 ? '1' : '0';
          }
          return s;
        }"""
        await page.select_option('#ex', 'Quadrado andando')
        await page.wait_for_timeout(400)
        assert 'turtle' in await page.input_value('#code'), 'FALHOU: exemplo Quadrado andando nao carregou'
        await page.click('#run')
        await page.wait_for_timeout(500)
        grid1 = await page.evaluate(grid_js)
        await page.wait_for_timeout(800)
        grid2 = await page.evaluate(grid_js)
        print('12 grade do canvas durante a animacao:', grid1, '->', grid2)
        assert grid1 != grid2, 'FALHOU: o quadrado nao se moveu'
        await wait_for_output(page, 'chegou do outro lado', timeout=20000)
        print('12 quadrado andando OK')
        await page.select_option('#ex', 'Animação com biblioteca')
        await page.wait_for_timeout(400)
        assert 'animacao' in await page.input_value('#code'), 'FALHOU: exemplo Animacao com biblioteca nao carregou'
        await run_and_wait(page, 'Chegaram!', timeout=20000)
        print('12 import animacao OK')

        # 13 - ESP32 virtual: machine.Pin, LED GPIO 2, botoes 14/27
        await page.select_option('#ex', 'ESP32 — Pisca LED')
        await page.wait_for_timeout(400)
        assert 'machine' in await page.input_value('#code'), 'FALHOU: exemplo Pisca LED nao carregou'
        box_hidden = await page.evaluate("() => document.getElementById('esp32-box').hidden")
        assert not box_hidden, 'FALHOU: caixa ESP32 nao apareceu'
        await page.click('#run')
        viu_aceso = await page.evaluate("""async () => {
          for (let i = 0; i < 25; i++) { if (window.__esp32.led[2]) return true; await new Promise(r => setTimeout(r, 100)); }
          return false;
        }""")
        assert viu_aceso, 'FALHOU: LED nunca acendeu durante o pisca'
        await wait_for_output(page, 'Piscou 5 vezes!', timeout=20000)
        print('13 pisca LED OK')
        await page.select_option('#ex', 'ESP32 — Botão acende LED')
        await page.wait_for_timeout(400)
        await run_and_wait(page, 'Segure o botao', timeout=10000)
        await page.evaluate("() => window.__esp32.press(14, true)")
        await page.wait_for_timeout(400)
        assert await page.evaluate("() => !!window.__esp32.led[2]"), 'FALHOU: LED nao acendeu com o botao'
        await page.evaluate("() => window.__esp32.press(14, false)")
        await page.wait_for_timeout(400)
        assert not await page.evaluate("() => !!window.__esp32.led[2]"), 'FALHOU: LED nao apagou ao soltar'
        await wait_for_output(page, 'Fim do teste', timeout=20000)
        print('13 botao acende LED OK')
        await page.select_option('#ex', 'ESP32 — Contador de apertos')
        await page.wait_for_timeout(400)
        await run_and_wait(page, 'Aperte o botao', timeout=10000)
        for _ in range(2):
            await page.evaluate("() => window.__esp32.press(14, true)")
            await page.wait_for_timeout(400)
            await page.evaluate("() => window.__esp32.press(14, false)")
            await page.wait_for_timeout(400)
        await wait_for_output(page, 'Apertos: 2', timeout=20000)
        # o contador ainda roda ate o fim do loop; espera terminar antes do proximo exemplo
        await wait_for_output(page, 'Total de apertos:', timeout=20000)
        print('13 contador de apertos OK')
        await page.select_option('#ex', 'ESP32 — Buzzer do Game Show')
        await page.wait_for_timeout(400)
        await run_and_wait(page, 'Aperte J1 ou J2', timeout=10000)
        await page.evaluate("() => window.__esp32.press(14, true)")
        await page.wait_for_timeout(200)
        await page.evaluate("() => window.__esp32.press(14, false)")
        await page.wait_for_timeout(500)
        await page.evaluate("() => window.__esp32.press(27, true)")
        await page.wait_for_timeout(200)
        await page.evaluate("() => window.__esp32.press(27, false)")
        await wait_for_output(page, 'Jogador 2 apertou!', timeout=20000)
        # o buzzer ainda roda ate o fim do loop; espera terminar antes do proximo exemplo
        await wait_for_output(page, 'Fim do jogo', timeout=20000)
        print('13 buzzer do Game Show OK')

        # 14 - Jogo Cobrinha: setas do teclado, comer, fim de jogo, limite de 5 min
        await page.select_option('#ex', 'Jogo — Cobrinha')
        await page.wait_for_timeout(400)
        assert 'turtle' in await page.input_value('#code'), 'FALHOU: exemplo Cobrinha nao carregou'
        # 14a - sem tocar em nada: anda para a direita, come a comida e bate na parede
        await page.click('#run')
        await wait_for_output(page, 'Comeu! Pontos: 1', timeout=10000)
        await wait_for_output(page, 'FIM DE JOGO!', timeout=10000)
        print('14a cobrinha come e morre na parede OK')
        # 14b - seta para cima: clica na caixa da tartaruga (foco) e aperta ArrowUp
        await page.click('#run')
        await page.click('#turtle-canvas', timeout=5000)
        await page.keyboard.press('ArrowUp')
        await wait_for_output(page, 'Virou: cima', timeout=10000)
        await wait_for_output(page, 'FIM DE JOGO!', timeout=10000)
        print('14b seta para cima OK')
        # 14c - limite de execucao maior que 10s (jogo pode durar)
        await set_code(page, "import time\ntime.sleep(11)\nprint('sobreviveu')")
        await run_and_wait(page, 'sobreviveu', timeout=20000)
        print('14c limite 5 min OK')

        bad = [e for e in errors if 'ERR_TUNNEL' not in e and 'ERR_INTERNET_DISCONNECTED' not in e
               and 'fonts.g' not in e and 'gstatic' not in e and 'Failed to load resource' not in e]
        print('erros JS:', bad)
        assert not bad, f'FALHOU: erros JS: {bad}'
        print('ESTUDIO-TEST1 OK — 14 fases passaram')
        await b.close()

asyncio.run(main())
