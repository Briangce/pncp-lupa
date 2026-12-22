# PNCP Lupa

Ferramenta em Python para pesquisar editais com recebimento de propostas
aberto e exportar CSV ou JSON para uma triagem local. Usa a API pública do PNCP,
sem cadastro, chave de acesso ou dependências externas.

```sh
python3 lupa.py --uf SP --termo manutenção --termo escola > editais.csv
python3 lupa.py --uf PE --modalidade 8 --paginas 4 --formato json > dispensas.json
```

A pesquisa é por objeto da contratação e ignora acentos. Por padrão, tem três
páginas por modalidade e cobre os próximos 14 dias, com pregões eletrônicos
e dispensas. A ferramenta informa quando o limite de páginas foi atingido.
Cada linha aponta para o edital no PNCP. Consulte ali o prazo, os anexos e
as condições oficiais antes de agir.

[Abrir a documentação da API](https://pncp.gov.br/api/consulta/swagger-ui/index.html)

## Boletim semanal

[Veja uma amostra do boletim do PNCP](boletins/README.md) para quem prefere receber uma triagem pronta por setor e estado.

## Patrocine a manutenção

O código está disponível sob licença MIT. Empresas e equipes que queiram
patrocinar sua manutenção podem [solicitar contato](https://github.com/Briangce/pncp-lupa/issues/new?template=patrocinio.yml).
A proposta inicial é R$ 600 por um mês de manutenção pública e publicação das
correções. O uso do programa é livre. Combine as condições de patrocínio por
canal privado antes de qualquer pagamento.
