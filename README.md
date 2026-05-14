# Review Based Creatives

Agente para transformar reviews de uma pagina de produto de ecommerce em 3 criativos para ads.

O fluxo atual faz quatro papeis:

- `ProductPageScout`: acessa a pagina, extrai nome, imagem, logo, cores e reviews.
- `ReviewStrategist`: ranqueia reviews por impacto comercial e escolhe 3 angulos.
- `BrandDesigner`: monta uma identidade visual simples a partir da pagina.
- `CreativeProducer`: gera criativos HTML usando a foto do produto e a review selecionada.

## Como usar

```powershell
uv run python main.py "https://loja.com/produto" --out output
```

Sem `uv`, tambem funciona com Python direto:

```powershell
python main.py "https://loja.com/produto" --out output
```

Saida esperada:

- `output/campaign.json`: dados estruturados do produto, reviews selecionadas e criativos.
- `output/creative-1.html`
- `output/creative-2.html`
- `output/creative-3.html`

## Com OpenAI

Por padrao, o projeto roda offline com heuristicas locais. Para usar LLM simples na analise das reviews:

```powershell
$env:OPENAI_API_KEY="sua-chave"
uv run python main.py "https://loja.com/produto" --out output --llm-analysis
```

Para gerar tambem os PNGs finais com modelo de imagem avancado:

```powershell
$env:OPENAI_API_KEY="sua-chave"
uv run python main.py "https://loja.com/produto" --out output --llm-analysis --generate-images
```

Se for a primeira vez usando Playwright neste ambiente:

```powershell
uv run playwright install chromium
```

Modelos configuraveis por variavel de ambiente:

- `REVIEW_ANALYSIS_MODEL`: padrao `gpt-5.4-mini`
- `CREATIVE_IMAGE_MODEL`: padrao `gpt-image-1.5`
- `CREATIVE_IMAGE_QUALITY`: padrao `high`
- `CREATIVE_IMAGE_SIZE`: padrao `1024x1024`

## Observacoes

- Se `playwright` estiver instalado, o agente usa navegador real para paginas com JavaScript.
- Se `playwright` nao estiver instalado, ele usa `urllib` e extracao estatica.
- A geracao atual produz criativos HTML responsivos em formato quadrado, com imagem do produto, copy da review e identidade visual inferida da marca.
