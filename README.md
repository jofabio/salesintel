# SalesIntel — inteligência comercial

Aplicação de análise comercial com Python, FastAPI, SQLite e interface web responsiva. O projeto utiliza uma empresa e uma base de vendas inteiramente fictícias, geradas de forma determinística, para demonstrar engenharia de dados, SQL, visualização e análise de desempenho.

## Demonstração online

**[Acessar SalesIntel](https://salesintel-vkr0.onrender.com/)** · [Documentação da API](https://salesintel-vkr0.onrender.com/docs)

A demonstração roda no plano gratuito do Render. O primeiro acesso após um período de inatividade pode demorar enquanto o serviço inicia. A base SQLite é sintética e é reconstruída automaticamente quando necessário.

## Funcionalidades

- Indicadores de receita líquida de descontos, lucro bruto, margem, vendas, unidades e ticket médio.
- Filtros combináveis por período, região, categoria e canal.
- Gráficos mensais, comparação de receita por região, categoria e canal e ranking de produtos.
- Projeção indicativa por média móvel de três meses completos.
- Exportação CSV de vendas filtradas, pronta para importação em ferramentas como Power BI.
- API REST documentada automaticamente em `/docs`, SQL analítico, testes e CI.

## Executar localmente

Requer Python 3.10 ou superior.

```bash
git clone https://github.com/jofabio/salesintel.git
cd salesintel
python -m venv .venv
```

Ative o ambiente: no Windows, `.venv\Scripts\activate`; no Linux/macOS, `source .venv/bin/activate`.

```bash
python -m pip install -r requirements.txt
python -m uvicorn salesintel.main:app --reload
```

Acesse **http://127.0.0.1:8000**. Na primeira execução, o banco é criado automaticamente com vendas sintéticas de 2024 e 2025. Não há necessidade de chaves, credenciais ou dados externos.

### Docker (opcional)

```bash
docker build -t salesintel .
docker run --rm -p 127.0.0.1:8000:8000 salesintel
```

## Arquitetura

```mermaid
flowchart LR
    A["Gerador sintético Python"] --> B[("SQLite")]
    B --> C["Consultas SQL parametrizadas"]
    C --> D["FastAPI"]
    D --> E["Dashboard HTML/CSS/JS"]
    D --> F["CSV / Power BI"]
```

```mermaid
erDiagram
    PRODUCTS ||--o{ SALES : referencia
    PRODUCTS {
      int id PK
      text name
      text category
      int price_cents
      int cost_cents
    }
    SALES {
      int id PK
      text sold_on
      int product_id FK
      text region
      text channel
      int quantity
      int gross_cents
      int discount_cents
      int cost_cents
    }
```

- `salesintel/db.py`: schema e geração determinística, com moeda em centavos inteiros.
- `salesintel/analytics.py`: agregações SQL, filtros, cálculo de indicadores e baseline de projeção.
- `salesintel/main.py`: API e exportação.
- `static/`: painel responsivo sem dependências externas.
- `sql/`: schema e consultas analíticas demonstrativas.
- `tests/`: testes de regras e consistência.

## Indicadores

| Indicador | Cálculo |
| --- | --- |
| Receita líquida de descontos | Valor bruto menos descontos |
| Lucro bruto | Receita líquida menos custo dos produtos |
| Margem bruta | Lucro bruto / receita líquida × 100 |
| Ticket médio | Receita líquida / número de vendas |
| Vendas | Contagem de registros (uma transação por registro) |
| Unidades | Soma da quantidade de itens |

O modelo não inclui impostos, frete, devoluções, despesas operacionais ou fluxo de caixa. Portanto lucro bruto não equivale a lucro líquido empresarial.

## SQL e Power BI

As consultas em [sql/analyses.sql](sql/analyses.sql) exemplificam JOIN, agregações, CTE e window function. Para explorar o banco, abra `data/sales_v2.db` com um cliente SQLite. O CSV exportado inclui data, produto, categoria, região, canal e medidas em BRL; no Power BI, importe o arquivo pela opção Texto/CSV. Não há arquivo PBIX incluído nesta versão.

## Projeção e limitações

A projeção usa a média da receita dos últimos três meses completos do recorte, repetindo o valor como baseline para os próximos três meses. Não utiliza modelo preditivo treinado nem intervalos de confiança. Períodos com menos de três meses completos não apresentam projeção. Como a série é sintética, não representa previsão de mercado.

## Testes

```bash
python -m unittest discover -s tests -v
```

A suíte verifica somas, filtros combinados, exportação, ticket, margem, projeção, tratamento de dados vazios e repetibilidade da geração. O workflow do GitHub Actions é configurado para Python 3.10 e 3.12.

## Próximas evoluções

- Comparação com períodos equivalentes e metas comerciais.
- Importação validada de arquivos de vendas e integração com PostgreSQL.
- Avaliação de modelos de previsão com dados cronológicos e métricas de erro.
- Autenticação e controles de acesso antes de utilização com dados empresariais reais.
