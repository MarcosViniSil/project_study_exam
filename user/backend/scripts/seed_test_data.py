"""Idempotent seed script that populates a large multi-week course for UI testing.

Creates 8 weeks x 3 subjects x 4 lessons = 96 lessons, enrolls existing users,
and marks weeks 1-2 as completed, week 3 as in-progress (4/12 done), and weeks
4-8 as pending so sidebar scrolling and week dropdowns can be tested directly.

Usage:
    cd backend && .venv/bin/python scripts/seed_test_data.py
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import asyncpg

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings

COURSE_TITLE = "Intensivo Completo — Trilha Longa (Teste)"
COURSE_DESCRIPTION = (
    "Curso de teste com 8 semanas, 24 disciplinas e 96 aulas para validar "
    "rolagem independente da barra lateral e dropdowns por semana."
)

WEEKS_PLAN: list[tuple[str, list[tuple[str, list[tuple[str, str]]]]]] = [
    (
        "Fundamentos e Revisão Inicial",
        [
            (
                "Matemática Básica",
                [
                    ("Conjuntos Numéricos e Operações", "VIDEO"),
                    ("Frações, Decimais e Porcentagem", "VIDEO"),
                    ("Potenciação e Radiciação", "TEXT"),
                    ("Lista Guiada: Razão e Proporção", "PDF"),
                ],
            ),
            (
                "Língua Portuguesa",
                [
                    ("Interpretação de Texto: Ideia Central", "VIDEO"),
                    ("Classes Gramaticais Essenciais", "VIDEO"),
                    ("Acentuação Gráfica na Prática", "TEXT"),
                    ("Guia de Ortografia e Uso dos Porquês", "EXTERNAL_LINK"),
                ],
            ),
            (
                "Ciências da Natureza",
                [
                    ("Método Científico e Grandezas", "VIDEO"),
                    ("Estados Físicos e Mudanças de Fase", "VIDEO"),
                    ("Substâncias Puras e Misturas", "VIDEO"),
                    ("Resumo Visual: Separação de Misturas", "TEXT"),
                ],
            ),
        ],
    ),
    (
        "Álgebra, Sintaxe e Estrutura da Matéria",
        [
            (
                "Matemática — Álgebra",
                [
                    ("Equações do 1º Grau e Problemas", "VIDEO"),
                    ("Sistemas Lineares 2x2", "VIDEO"),
                    ("Produtos Notáveis e Fatoração", "VIDEO"),
                    ("Equações do 2º Grau e Bhaskara", "TEXT"),
                ],
            ),
            (
                "Português — Sintaxe",
                [
                    ("Sujeito e Predicado", "VIDEO"),
                    ("Transitividade Verbal e Complementos", "VIDEO"),
                    ("Concordância Verbal: Casos Clássicos", "VIDEO"),
                    ("Pontuação e Uso da Vírgula", "TEXT"),
                ],
            ),
            (
                "Química Geral",
                [
                    ("Modelos Atômicos: Dalton a Bohr", "VIDEO"),
                    ("Tabela Periódica e Propriedades", "VIDEO"),
                    ("Ligações Iônicas, Covalentes e Metálicas", "VIDEO"),
                    ("Polaridade e Forças Intermoleculares", "TEXT"),
                ],
            ),
        ],
    ),
    (
        "Funções, Cinemática e Biologia Celular",
        [
            (
                "Matemática — Funções",
                [
                    ("Conceito de Função, Domínio e Imagem", "VIDEO"),
                    ("Função Afim: Gráfico e Raiz", "VIDEO"),
                    ("Função Quadrática: Vértice e Máximos", "VIDEO"),
                    ("Inequações do 1º e 2º Grau", "TEXT"),
                ],
            ),
            (
                "Física — Cinemática",
                [
                    ("Velocidade Média e Referencial", "VIDEO"),
                    ("Movimento Uniforme (MU) e Gráficos", "VIDEO"),
                    ("Movimento Uniformemente Variado (MUV)", "VIDEO"),
                    ("Queda Livre e Lançamento Vertical", "VIDEO"),
                ],
            ),
            (
                "Biologia — Citologia",
                [
                    ("Membrana Plasmática e Transporte", "VIDEO"),
                    ("Organelas Citoplasmáticas", "VIDEO"),
                    ("Respiração Celular e Fotossíntese", "VIDEO"),
                    ("Divisão Celular: Mitose e Meiose", "TEXT"),
                ],
            ),
        ],
    ),
    (
        "Geometria Plana, Dinâmica e História Geral",
        [
            (
                "Matemática — Geometria Plana",
                [
                    ("Ângulos, Retas Paralelas e Triângulos", "VIDEO"),
                    ("Semelhança de Triângulos e Teorema de Tales", "VIDEO"),
                    ("Teorema de Pitágoras e Relações Métricas", "VIDEO"),
                    ("Áreas de Figuras Planas", "TEXT"),
                ],
            ),
            (
                "Física — Dinâmica",
                [
                    ("As Três Leis de Newton", "VIDEO"),
                    ("Força Peso, Normal, Tração e Atrito", "VIDEO"),
                    ("Plano Inclinado e Sistemas de Blocos", "VIDEO"),
                    ("Trabalho, Potência e Energia Mecânica", "VIDEO"),
                ],
            ),
            (
                "História — Antiguidade e Idade Média",
                [
                    ("Grécia Antiga: Democracia e Cultura", "VIDEO"),
                    ("Roma Antiga: República e Império", "VIDEO"),
                    ("Feudalismo e Sociedade Medieval", "TEXT"),
                    ("Crise do Século XIV e Renascimento", "VIDEO"),
                ],
            ),
        ],
    ),
    (
        "Trigonometria, Estequiometria e Geografia",
        [
            (
                "Matemática — Trigonometria",
                [
                    ("Razões Trigonométricas no Triângulo Retângulo", "VIDEO"),
                    ("Ângulos Notáveis e Aplicações", "VIDEO"),
                    ("Ciclo Trigonométrico", "VIDEO"),
                    ("Lei dos Senos e Lei dos Cossenos", "TEXT"),
                ],
            ),
            (
                "Química — Cálculos Químicos",
                [
                    ("Massa Atômica, Massa Molecular e Mol", "VIDEO"),
                    ("Balanceamento de Equações Químicas", "VIDEO"),
                    ("Estequiometria: Casos Gerais", "VIDEO"),
                    ("Pureza, Rendimento e Reagente Limitante", "VIDEO"),
                ],
            ),
            (
                "Geografia Física e Cartografia",
                [
                    ("Coordenadas, Escalas e Projeções", "VIDEO"),
                    ("Relevo, Tectônica e Solos", "VIDEO"),
                    ("Climas do Brasil e Fenômenos Atmosféricos", "VIDEO"),
                    ("Biomas Brasileiros e Hidrografia", "TEXT"),
                ],
            ),
        ],
    ),
    (
        "Estatística, Termologia e Redação",
        [
            (
                "Matemática — Estatística e Probabilidade",
                [
                    ("Média, Moda e Mediana", "VIDEO"),
                    ("Análise Combinatória: Princípio Fundamental", "VIDEO"),
                    ("Permutação, Arranjo e Combinação", "VIDEO"),
                    ("Probabilidade Simples e Condicional", "TEXT"),
                ],
            ),
            (
                "Física — Termologia",
                [
                    ("Escalas Termométricas e Dilatação", "VIDEO"),
                    ("Calor Sensível e Calor Latente", "VIDEO"),
                    ("Propagação de Calor", "VIDEO"),
                    ("Primeira e Segunda Lei da Termodinâmica", "VIDEO"),
                ],
            ),
            (
                "Redação Dissertativo-Argumentativa",
                [
                    ("Estrutura do Texto e Tese Clara", "VIDEO"),
                    ("Repertório Sociocultural Produtivo", "VIDEO"),
                    ("Coesão e Conectivos Argumentativos", "TEXT"),
                    ("Proposta de Intervenção Completa", "VIDEO"),
                ],
            ),
        ],
    ),
    (
        "Geometria Espacial, Eletricidade e Genética",
        [
            (
                "Matemática — Geometria Espacial",
                [
                    ("Prismas e Paralelepípedos", "VIDEO"),
                    ("Cilindros e Cones", "VIDEO"),
                    ("Pirâmides e Esferas", "VIDEO"),
                    ("Exercícios Integrados de Volumes", "TEXT"),
                ],
            ),
            (
                "Física — Eletricidade",
                [
                    ("Carga Elétrica e Lei de Coulomb", "VIDEO"),
                    ("Corrente Elétrica e Leis de Ohm", "VIDEO"),
                    ("Associação de Resistores em Série e Paralelo", "VIDEO"),
                    ("Potência Elétrica e Consumo Residencial", "VIDEO"),
                ],
            ),
            (
                "Biologia — Genética e Evolução",
                [
                    ("Primeira Lei de Mendel", "VIDEO"),
                    ("Segunda Lei de Mendel e Heredogramas", "VIDEO"),
                    ("Sistema ABO e Fator Rh", "VIDEO"),
                    ("Teorias Evolutivas: Lamarck, Darwin e Neodarwinismo", "TEXT"),
                ],
            ),
        ],
    ),
    (
        "Revisão Final e Simulados Integrados",
        [
            (
                "Revisão de Exatas",
                [
                    ("Revisão Relâmpago: Funções e Geometria", "VIDEO"),
                    ("Revisão Relâmpago: Mecânica e Eletricidade", "VIDEO"),
                    ("Revisão Relâmpago: Estequiometria e Soluções", "VIDEO"),
                    ("Checklist de Fórmulas Essenciais", "TEXT"),
                ],
            ),
            (
                "Revisão de Linguagens e Humanas",
                [
                    ("Interpretação de Charges e Textos Mistos", "VIDEO"),
                    ("Linha do Tempo: História do Brasil", "VIDEO"),
                    ("Geopolítica Atual e Urbanização", "VIDEO"),
                    ("Revisão de Gramática para Provas", "TEXT"),
                ],
            ),
            (
                "Simulado Geral",
                [
                    ("Orientações e Gestão de Tempo na Prova", "VIDEO"),
                    ("Simulado Bloco 1 — Linguagens e Humanas", "TEXT"),
                    ("Simulado Bloco 2 — Matemática e Natureza", "TEXT"),
                    ("Correção Comentada e Plano de Ajustes", "VIDEO"),
                ],
            ),
        ],
    ),
]


async def main() -> None:
    settings = get_settings()
    conn = await asyncpg.connect(settings.database_url)
    try:
        async with conn.transaction():
            # Ensure latest columns exist on local DB
            await conn.execute(
                "ALTER TABLE contents ADD COLUMN IF NOT EXISTS summary_path TEXT"
            )
            await conn.execute(
                """
                ALTER TABLE content_progress
                    ADD COLUMN IF NOT EXISTS review_stage SMALLINT NOT NULL DEFAULT 0,
                    ADD COLUMN IF NOT EXISTS next_review_at TIMESTAMPTZ,
                    ADD COLUMN IF NOT EXISTS last_reviewed_at TIMESTAMPTZ
                """
            )

            existing = await conn.fetchrow(
                "SELECT id FROM courses WHERE title = $1", COURSE_TITLE
            )
            if existing:
                print(
                    f"Curso de teste já existe (id={existing['id']}). "
                    "Nada foi duplicado."
                )
                return

            course_id = await conn.fetchval(
                """
                INSERT INTO courses (title, description, is_active)
                VALUES ($1, $2, TRUE)
                RETURNING id
                """,
                COURSE_TITLE,
                COURSE_DESCRIPTION,
            )

            completed_content_ids = []
            total_contents = 0

            for week_idx, (week_title, subjects) in enumerate(
                WEEKS_PLAN, start=1
            ):
                week_id = await conn.fetchval(
                    """
                    INSERT INTO weeks (course_id, title, description, week_number)
                    VALUES ($1, $2, $3, $4)
                    RETURNING id
                    """,
                    course_id,
                    week_title,
                    f"Conteúdos planejados para a Semana {week_idx}: {week_title}.",
                    week_idx,
                )

                week_lesson_counter = 0
                for subj_pos, (subj_title, lessons) in enumerate(subjects):
                    subject_id = await conn.fetchval(
                        """
                        INSERT INTO subjects (week_id, title, description, position)
                        VALUES ($1, $2, $3, $4)
                        RETURNING id
                        """,
                        week_id,
                        subj_title,
                        f"Módulo de {subj_title} (Semana {week_idx}).",
                        subj_pos,
                    )

                    for lesson_pos, (lesson_title, content_type) in enumerate(
                        lessons
                    ):
                        total_contents += 1
                        week_lesson_counter += 1
                        video_url = (
                            "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
                            if content_type in ("VIDEO", "EXTERNAL_LINK")
                            else (
                                "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf"
                                if content_type == "PDF"
                                else None
                            )
                        )
                        description = (
                            f"Material de estudo de {subj_title} — {lesson_title}. "
                            f"Parte da Semana {week_idx} ({week_title})."
                        )
                        summary_path = (
                            f"w{week_idx}s{subj_pos}l{lesson_pos}/summary/"
                            f"w{week_idx}s{subj_pos}l{lesson_pos}.md"
                            if content_type == "VIDEO"
                            else None
                        )
                        content_id = await conn.fetchval(
                            """
                            INSERT INTO contents (
                                subject_id,
                                title,
                                description,
                                content_type,
                                video_url,
                                summary_path,
                                position,
                                is_active
                            )
                            VALUES ($1, $2, $3, $4, $5, $6, $7, TRUE)
                            RETURNING id
                            """,
                            subject_id,
                            lesson_title,
                            description,
                            content_type,
                            video_url,
                            summary_path,
                            lesson_pos,
                        )

                        # Weeks 1 & 2 fully completed; Week 3 has first 4 lessons done
                        if week_idx in (1, 2) or (
                            week_idx == 3 and week_lesson_counter <= 4
                        ):
                            completed_content_ids.append(content_id)

            # Enroll all existing users and seed progress so they see completed,
            # active, and pending weeks right away.
            users = await conn.fetch("SELECT id, email FROM users")
            for user in users:
                await conn.execute(
                    """
                    INSERT INTO user_courses (user_id, course_id, status)
                    VALUES ($1, $2, 'ACTIVE')
                    ON CONFLICT (user_id, course_id) DO NOTHING
                    """,
                    user["id"],
                    course_id,
                )
                for cid in completed_content_ids:
                    await conn.execute(
                        """
                        INSERT INTO content_progress (
                            user_id,
                            content_id,
                            is_completed,
                            completed_at,
                            review_stage,
                            next_review_at
                        )
                        VALUES ($1, $2, TRUE, NOW(), 0, NOW() + INTERVAL '1 day')
                        ON CONFLICT (user_id, content_id) DO NOTHING
                        """,
                        user["id"],
                        cid,
                    )

            print(
                f"Seed concluído! Curso '{COURSE_TITLE}' (id={course_id}) "
                f"criado com {len(WEEKS_PLAN)} semanas e {total_contents} aulas. "
                f"{len(users)} usuário(s) matriculado(s) com "
                f"{len(completed_content_ids)} aulas concluídas "
                "(Semanas 1 e 2 concluídas, Semana 3 em andamento, Semanas 4–8 pendentes)."
            )
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
