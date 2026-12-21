"""Filtra editais publicados no PNCP e exporta uma fotografia local da consulta."""

from argparse import ArgumentParser, ArgumentTypeError
import csv
from datetime import date, timedelta
import json
import re
import sys
import unicodedata
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = 'https://pncp.gov.br/api/consulta/v1/contratacoes/proposta'
UF = frozenset('AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'.split())
CONTROL_ID = re.compile(r'(\d{14})-\d-(\d+)/(\d{4})')
FIELDS = ('controle', 'modalidade', 'uf', 'municipio', 'orgao', 'objeto', 'prazo', 'fonte')


def normalize(value):
    decomposed = unicodedata.normalize('NFD', value.casefold())
    return ''.join(character for character in decomposed if not unicodedata.combining(character))


def contract_url(identity):
    match = CONTROL_ID.fullmatch(identity)
    if not match:
        return ''
    cnpj, sequence, year = match.groups()
    return f'https://pncp.gov.br/app/editais/{cnpj}/{year}/{int(sequence)}'


def read_page(state, mode, deadline, index):
    filters = urlencode({'dataFinal': deadline.strftime('%Y%m%d'), 'codigoModalidadeContratacao': mode,
                         'uf': state, 'pagina': index, 'tamanhoPagina': 50})
    request = Request(f'{API}?{filters}', headers={'User-Agent': 'PNCPLupa/1.0'})
    with urlopen(request, timeout=20) as response:
        if response.status == 204:
            return [], 0
        data = json.load(response)
    return data['data'], data['totalPaginas']


def select(state, modes, deadline, limit, terms):
    patterns = [re.compile(r'(?<!\w)' + re.escape(normalize(term)) + r'(?!\w)') for term in terms]
    found = {}
    sampled = 0
    partial = False
    for mode in modes:
        for index in range(1, limit + 1):
            records, last_page = read_page(state, mode, deadline, index)
            sampled += len(records)
            for item in records:
                control = item['numeroControlePNCP']
                subject = item.get('objetoCompra') or ''
                if not all(pattern.search(normalize(subject)) for pattern in patterns):
                    continue
                unit = item.get('unidadeOrgao') or {}
                org = item.get('orgaoEntidade') or {}
                found[control] = dict(controle=control, modalidade=item.get('modalidadeNome'),
                                      uf=unit.get('ufSigla') or state, municipio=unit.get('municipioNome'),
                                      orgao=org.get('razaoSocial'), objeto=subject,
                                      prazo=item.get('dataEncerramentoProposta'), fonte=contract_url(control))
            if index >= last_page:
                break
        partial = partial or last_page > limit
    return sorted(found.values(), key=lambda row: (row['prazo'] or '', row['controle'])), sampled, partial


def upper_uf(value):
    candidate = value.upper()
    if candidate not in UF:
        raise ArgumentTypeError('informe uma sigla de UF válida')
    return candidate


def page_count(value):
    number = int(value)
    if number not in range(1, 21):
        raise ArgumentTypeError('use de uma a vinte páginas por modalidade')
    return number


def safe_csv(value):
    if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
        return "'" + value
    return value


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--uf', required=True, type=upper_uf)
    parser.add_argument('--ate', type=date.fromisoformat,
                        default=date.today() + timedelta(days=14), metavar='AAAA-MM-DD')
    parser.add_argument('--paginas', type=page_count, default=3)
    parser.add_argument('--modalidade', type=int, choices=(6, 8), action='append',
                        help='6 para pregão eletrônico, 8 para dispensa de licitação')
    parser.add_argument('--termo', action='append', default=[],
                        help='pode repetir: o objeto deve conter todos os termos')
    parser.add_argument('--formato', choices=('csv', 'json'), default='csv')
    args = parser.parse_args()
    try:
        rows, sampled, partial = select(args.uf, args.modalidade or (6, 8), args.ate, args.paginas, args.termo)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f'PNCP indisponível ou resposta inválida ({type(error).__name__}). Nenhum relatório foi emitido.\n')
    print(f'{sampled} avisos consultados. {len(rows)} resultados.', file=sys.stderr)
    if partial:
        print('Consulta parcial por limite de páginas. Aumente --paginas se necessário.', file=sys.stderr)
    if args.formato == 'json':
        json.dump(rows, sys.stdout, ensure_ascii=False, indent=2)
        print()
    else:
        writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows({key: safe_csv(value) for key, value in row.items()} for row in rows)


if __name__ == '__main__':
    main()
