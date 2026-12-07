"""Catálogo de órgãos e grupos de assunto.

ATENÇÃO (para o grupo revisar): as descrições de competência e as palavras-chave abaixo
foram escritas por nós a partir de conhecimento geral sobre cada órgão. Revisem e ajustem.
"""
from __future__ import annotations

import re
import unicodedata

GRUPOS = [
    "Transparência e acesso à informação",
    "Economia, finanças e compras públicas",
    "Pessoal, concursos e trabalho",
    "Educação",
    "Saúde",
    "Processos, cadastros e documentos",
    "Regulação, fiscalização e energia",
    "Relações internacionais e defesa",
    "Gestão pública, TI e estudos",
    "Programas e benefícios sociais",
    "Outros",
]

# AssuntoPedido (base da CGU) -> grupo usado como gabarito de classificação
MAPA_ASSUNTO_GRUPO = {
    "Transparência e acesso à informação": GRUPOS[0],
    "Controle Social": GRUPOS[0],
    "Economia e Finanças": GRUPOS[1],
    "Compras públicas": GRUPOS[1],
    "Patrimônio Público": GRUPOS[1],
    "Concursos e processos seletivos": GRUPOS[2],
    "Gestão de Pessoas": GRUPOS[2],
    "Proteção e Benefícios ao Trabalhador": GRUPOS[2],
    "Educação Superior": GRUPOS[3],
    "Educação Básica": GRUPOS[3],
    "Ações Afirmativas": GRUPOS[3],
    "Medicamentos, aparelhos e produtos em saúde": GRUPOS[4],
    "Vigilância em Saúde": GRUPOS[4],
    "Assistência Hospitalar e Ambulatorial": GRUPOS[4],
    "Defesa e vigilância sanitária": GRUPOS[4],
    "Informações processuais": GRUPOS[5],
    "Cadastros e Documentação": GRUPOS[5],
    "Certidões e Declarações": GRUPOS[5],
    "Atendimento ao público": GRUPOS[5],
    "Serviços para Estrangeiros": GRUPOS[5],
    "Autorização, Regulação e Fiscalização": GRUPOS[6],
    "Normas e Fiscalização": GRUPOS[6],
    "Fiscalização do Estado": GRUPOS[6],
    "Energia": GRUPOS[6],
    "Relações internacionais": GRUPOS[7],
    "Defesa Nacional": GRUPOS[7],
    "Gestão Pública": GRUPOS[8],
    "Tecnologia da Informação e Sistemas": GRUPOS[8],
    "Estudos e Pesquisas": GRUPOS[8],
    "Programas e Benefícios Sociais": GRUPOS[9],
}


def grupo_do_assunto(assunto: str | None) -> str:
    return MAPA_ASSUNTO_GRUPO.get((assunto or "").strip(), GRUPOS[-1])


ORGAOS = {
    "MS": {
        "nome": "Ministério da Saúde",
        "competencias": "Políticas de saúde, SUS, vacinação, atenção primária, saúde indígena, hospitais federais, programas de saúde, medicamentos no SUS, transplantes, epidemias.",
        "palavras": ["sus", "saude", "vacina", "vacinacao", "dengue", "hospital", "medicamento do sus", "atencao basica", "transplante", "epidemia", "mais medicos", "farmacia popular", "saude indigena", "sesai", "covid"],
    },
    "PETROBRAS": {
        "nome": "Petróleo Brasileiro S.A.",
        "competencias": "Exploração e produção de petróleo e gás, refino, combustíveis, contratos da estatal, refinarias, plataformas, distribuição de derivados.",
        "palavras": ["petrobras", "petroleo", "refinaria", "plataforma", "combustivel", "gasolina", "diesel", "pre-sal", "repar", "replan", "gas natural", "contrato da petrobras", "campo de producao", "oleo"],
    },
    "ANVISA": {
        "nome": "Agência Nacional de Vigilância Sanitária",
        "competencias": "Vigilância sanitária: registro de medicamentos, alimentos, cosméticos, saneantes, dispositivos médicos, agrotóxicos (aspecto sanitário), portos, aeroportos e fronteiras, inspeção sanitária.",
        "palavras": ["anvisa", "vigilancia sanitaria", "registro de medicamento", "registro sanitario", "cosmetico", "saneante", "dispositivo medico", "agrotoxico", "rotulagem", "bula", "farmacovigilancia", "boas praticas de fabricacao", "cannabis medicinal", "suplemento"],
    },
    "MF": {
        "nome": "Ministério da Fazenda",
        "competencias": "Política econômica e tributária, Receita Federal, Tesouro Nacional, PGFN, orçamento, dívida pública, imposto de renda, aduana, CARF, tributos federais.",
        "palavras": ["receita federal", "imposto de renda", "irpf", "tributo", "tesouro", "pgfn", "divida ativa", "orcamento", "aduana", "importacao", "carf", "cnpj", "restituicao", "malha fina", "contribuicao", "fazenda", "iof"],
    },
    "BACEN": {
        "nome": "Banco Central do Brasil",
        "competencias": "Política monetária, Selic, sistema financeiro, supervisão de bancos, Pix, câmbio, moeda e cédulas, Registrato, valores a receber, reservas internacionais.",
        "palavras": ["banco central", "bacen", "selic", "pix", "cambio", "registrato", "valores a receber", "instituicao financeira", "cedula", "drex", "reservas internacionais", "scr", "juros", "inflacao"],
    },
    "EBSERH": {
        "nome": "Empresa Brasileira de Serviços Hospitalares",
        "competencias": "Gestão dos hospitais universitários federais, atendimento hospitalar nos HUs, residência em saúde, concursos e contratos da rede EBSERH.",
        "palavras": ["ebserh", "hospital universitario", "hu-", "huol", "hospital das clinicas", "residencia multiprofissional", "residencia medica", "maternidade escola", "rede ebserh", "hospital de ensino"],
    },
    "DNIT": {
        "nome": "Departamento Nacional de Infraestrutura de Transportes",
        "competencias": "Rodovias federais (BRs), obras, pavimentação, pontes, hidrovias, ferrovias sob sua gestão, contratos de obras de infraestrutura, pedágio e passivos de obras.",
        "palavras": ["dnit", "rodovia", "br-", "br ", "pavimentacao", "ponte", "duplicacao", "obra rodoviaria", "radar", "faixa de dominio", "acostamento", "licitacao de obra", "trecho", "hidrovia", "ferrovia"],
    },
    "MEC": {
        "nome": "Ministério da Educação",
        "competencias": "Política nacional de educação, universidades e institutos federais, Sisu, Prouni, Fies, Capes, educação básica, ensino superior, programas educacionais.",
        "palavras": ["mec", "universidade federal", "instituto federal", "sisu", "prouni", "fies", "capes", "ensino superior", "educacao basica", "bolsa de estudos", "bolsa de iniciacao cientifica", "diploma", "reconhecimento de curso", "e-mec", "campus", "curso tecnico", "pnld"],
    },
    "MGI": {
        "nome": "Ministério da Gestão e da Inovação em Serviços Públicos",
        "competencias": "Gestão de pessoas do Executivo federal (Siape), Concurso Nacional Unificado, compras governamentais, patrimônio da União (SPU), transformação digital, gov.br, carreiras.",
        "palavras": ["mgi", "siape", "servidor publico federal", "concurso nacional unificado", "cnu", "spu", "patrimonio da uniao", "terreno da uniao", "gov.br", "compras governamentais", "comprasnet", "carreira", "aposentadoria de servidor", "enap", "teletrabalho", "pgd"],
    },
    "PF": {
        "nome": "Polícia Federal",
        "competencias": "Polícia judiciária da União, inquéritos, passaporte, controle de armas (Sinarm), imigração e fronteiras, crimes federais, antecedentes criminais, segurança de dignitários.",
        "palavras": ["policia federal", "passaporte", "inquerito", "sinarm", "arma de fogo", "porte de arma", "crime federal", "antecedentes criminais", "delegacia", "fronteira", "operacao policial", "estrangeiro", "emissao de passaporte", "imigracao", "investigacao"],
    },
    "ANEEL": {
        "nome": "Agência Nacional de Energia Elétrica",
        "competencias": "Regulação e fiscalização de energia elétrica: tarifas, distribuidoras, geração, transmissão, concessões, qualidade do serviço, geração distribuída, apagões.",
        "palavras": ["aneel", "energia eletrica", "tarifa", "distribuidora", "conta de luz", "apagao", "geracao distribuida", "energia solar", "transmissao", "concessao de energia", "bandeira tarifaria", "usina", "subestacao"],
    },
    "CEX": {
        "nome": "Comando do Exército",
        "competencias": "Força terrestre: militares do Exército, concursos e escolas militares, serviço militar obrigatório, fiscalização de produtos controlados (armas, CAC, colecionadores, atiradores, caçadores), patrimônio militar.",
        "palavras": ["exercito", "militar", "servico militar", "alistamento", "cac", "colecionador", "atirador", "cacador", "produtos controlados", "sfpc", "quartel", "batalhao", "escola militar", "eb ", "oficial do exercito", "sargento", "concurso do exercito"],
    },
    "MTE": {
        "nome": "Ministério do Trabalho e Emprego",
        "competencias": "Fiscalização do trabalho, seguro-desemprego, carteira de trabalho, normas regulamentadoras, trabalho escravo, sindicatos, RAIS/CAGED, emprego e renda, aprendizagem.",
        "palavras": ["mte", "ministerio do trabalho", "seguro-desemprego", "seguro desemprego", "carteira de trabalho", "ctps", "fiscalizacao do trabalho", "auditor fiscal do trabalho", "sindicato", "norma regulamentadora", "rais", "caged", "trabalho escravo", "jovem aprendiz", "registro sindical", "salario minimo"],
    },
    "MRE": {
        "nome": "Ministério das Relações Exteriores",
        "competencias": "Diplomacia, embaixadas e consulados, vistos, tratados e acordos internacionais, cooperação internacional, assistência a brasileiros no exterior, política externa.",
        "palavras": ["itamaraty", "mre", "embaixada", "consulado", "visto", "tratado", "diplomata", "politica externa", "brasileiros no exterior", "cooperacao internacional", "onu", "mercosul", "cancilleria", "apostila", "legalizacao de documento"],
    },
    "INSS": {
        "nome": "Instituto Nacional do Seguro Social",
        "competencias": "Previdência social: aposentadorias, pensões, auxílios, BPC/Loas, perícia médica previdenciária, tempo de contribuição, Meu INSS, revisão de benefícios.",
        "palavras": ["inss", "aposentadoria", "pensao por morte", "auxilio-doenca", "auxilio doenca", "bpc", "loas", "pericia medica", "tempo de contribuicao", "meu inss", "beneficio previdenciario", "previdencia", "revisao de beneficio", "salario-maternidade", "auxilio-acidente", "cnis"],
    },
}


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return texto.lower()


def pontuar_orgaos(texto: str) -> list[dict]:
    """Recuperação lexical simples: pontua cada órgão pelas palavras-chave que aparecem no texto."""
    t = " " + normalizar(texto) + " "
    resultado = []
    for sigla, info in ORGAOS.items():
        score = 0.0
        for palavra in info["palavras"]:
            p = normalizar(palavra)
            n = len(re.findall(r"(?<![a-z0-9])" + re.escape(p) + r"(?![a-z0-9])", t)) if p.strip() else 0
            if p.endswith("-") or p.endswith(" "):
                n = t.count(p)
            score += min(n, 3)
        if re.search(r"(?<![a-z0-9])" + re.escape(sigla.lower()) + r"(?![a-z0-9])", t):
            score += 5
        if score > 0:
            resultado.append({"sigla": sigla, "nome": info["nome"], "competencias": info["competencias"], "score": round(score, 1)})
    resultado.sort(key=lambda x: -x["score"])
    return resultado
