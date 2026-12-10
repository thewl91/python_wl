# Estúdio Python

Editor de Python que roda no navegador (celular ou computador), feito para estudar e treinar.

Abra em: https://thewl91.github.io/python_wl/

## Recursos

- **Editor com destaque de sintaxe**, números de linha e correção ao vivo (mostra o erro e a linha)
- **Executa Python de verdade no navegador** (Skulpt 1.2.0, com CDNs de reserva)
- **Sugestões enquanto digita** — Tab aceita a primeira; métodos aparecem depois do ponto
- **Biblioteca** — seletor com 26 módulos que o Skulpt realmente importa (math, random, turtle, json, re, etc.), com descrição de cada um; escolher insere o `import` no editor
- **Gráficos (turtle)** — a área de desenho aparece sozinha quando o código usa `turtle`; tem exemplos de quadrado e estrela
- **Exemplos prontos** — Olá mundo, Média de gols, Palíndromo, Maior da lista, Tabuada, Adivinhe o número, Tartaruga
- **Salvar arquivos** no aparelho e **na nuvem** (Firebase), baixar `.py`, excluir
- **Compartilhar por link** — o código vai no endereço da página; quem abrir vê o mesmo código
- **Parar** — interrompe um programa em execução (ex.: loop infinito)
- **input()** — abre uma janelinha para digitar o valor
- Tema claro/escuro automático, atalhos: `Ctrl+Enter` executa, `Ctrl+S` salva

## Nuvem (Firebase) — passo necessário

Os arquivos salvos sincronizam com o Firebase Realtime Database do projeto `golagolwl`, no caminho `/estudio/arquivos`.

**Sem este passo, o app funciona só com o salvamento no aparelho (a nuvem fica "off"):**

1. Abra o console do Firebase: https://console.firebase.google.com/project/golagolwl/database/golagolwl-default-rtdb/rules
2. Copie o conteúdo de `firebase-rules.json` deste repositório
3. Cole no editor de regras e clique em **Publicar**

O arquivo já inclui as regras de todos os outros jogos (Game Show, Gol a Gol, foto do Arthur, Qual é a Palavra?) — colar ele inteiro não apaga nada.

## Como funciona

Um único arquivo `index.html` (logo embutida em base64, sem dependência de servidor). O interpretador Python é o Skulpt, carregado de CDN com 4 endereços de reserva.
