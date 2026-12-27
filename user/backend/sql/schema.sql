CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TYPE enrollment_status AS ENUM (
    'ACTIVE',
    'COMPLETED',
    'CANCELLED'
);

CREATE TYPE content_type AS ENUM (
    'VIDEO',
    'TEXT',
    'PDF',
    'EXTERNAL_LINK'
);

CREATE TYPE question_difficulty AS ENUM (
    'EASY',
    'MEDIUM',
    'HARD'
);

-- ------------------------------------------------------------
-- Usuários
-- ------------------------------------------------------------

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------
-- Cursos
-- ------------------------------------------------------------

CREATE TABLE courses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(150) NOT NULL,
    description TEXT,
    thumbnail_url TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


CREATE TABLE user_courses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    course_id UUID NOT NULL,
    enrolled_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status enrollment_status NOT NULL DEFAULT 'ACTIVE',

    CONSTRAINT fk_user_courses_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_user_courses_course
        FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
    CONSTRAINT uq_user_courses_user_course
        UNIQUE (user_id, course_id)
);

CREATE INDEX idx_user_courses_course_id ON user_courses(course_id);

-- ------------------------------------------------------------
-- Semanas de um curso
-- ------------------------------------------------------------

CREATE TABLE weeks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    course_id UUID NOT NULL,
    title VARCHAR(150) NOT NULL,
    description TEXT,
    week_number INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_weeks_course
        FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
    CONSTRAINT chk_weeks_week_number
        CHECK (week_number > 0),
    CONSTRAINT uq_weeks_course_week_number
        UNIQUE (course_id, week_number)
);

CREATE INDEX idx_weeks_course_id ON weeks(course_id);

-- ------------------------------------------------------------
-- Disciplinas de uma semana
-- ------------------------------------------------------------

CREATE TABLE subjects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    week_id UUID NOT NULL,
    title VARCHAR(150) NOT NULL,
    description TEXT,
    position INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_subjects_week
        FOREIGN KEY (week_id) REFERENCES weeks(id) ON DELETE CASCADE,
    CONSTRAINT chk_subjects_position
        CHECK (position >= 0),
    CONSTRAINT uq_subjects_week_position
        UNIQUE (week_id, position)
);

CREATE INDEX idx_subjects_week_id ON subjects(week_id);

-- ------------------------------------------------------------
-- Conteúdos de uma disciplina
-- ------------------------------------------------------------

CREATE TABLE contents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    subject_id UUID NOT NULL,
    title VARCHAR(150) NOT NULL,
    description TEXT,
    content_type content_type NOT NULL DEFAULT 'VIDEO',
    video_url TEXT,
    summary_path TEXT,
    position INTEGER NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_contents_subject
        FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE,
    CONSTRAINT chk_contents_position
        CHECK (position >= 0),
    CONSTRAINT uq_contents_subject_position
        UNIQUE (subject_id, position)
);

CREATE INDEX idx_contents_subject_id ON contents(subject_id);

-- ------------------------------------------------------------
-- Questões de um conteúdo
-- ------------------------------------------------------------

CREATE TABLE questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    content_id UUID NOT NULL,
    statement TEXT NOT NULL,
    explanation TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_questions_content
        FOREIGN KEY (content_id) REFERENCES contents(id) ON DELETE CASCADE
);

CREATE INDEX idx_questions_content_id ON questions(content_id);

-- ------------------------------------------------------------
-- Alternativas de uma questão
-- ------------------------------------------------------------

CREATE TABLE alternatives (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    question_id UUID NOT NULL,
    description TEXT NOT NULL,
    is_correct BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_alternatives_question
        FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE,
    CONSTRAINT uq_alternatives_id_question
        UNIQUE (id, question_id)
);

CREATE INDEX idx_alternatives_question_id ON alternatives(question_id);

-- ------------------------------------------------------------
-- Respostas dos usuários
-- Cada linha representa uma tentativa/resposta.
-- ------------------------------------------------------------

CREATE TABLE user_answers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    question_id UUID NOT NULL,
    alternative_id UUID NOT NULL,
    is_correct BOOLEAN NOT NULL,
    answered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_user_answers_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_user_answers_question
        FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE,
    CONSTRAINT fk_user_answers_alternative_question
        FOREIGN KEY (alternative_id, question_id)
        REFERENCES alternatives(id, question_id) ON DELETE CASCADE
);

CREATE INDEX idx_user_answers_user_id ON user_answers(user_id);
CREATE INDEX idx_user_answers_question_id ON user_answers(question_id);
CREATE INDEX idx_user_answers_user_question
    ON user_answers(user_id, question_id, answered_at DESC);

-- ------------------------------------------------------------
-- Progresso dos usuários nos conteúdos
-- ------------------------------------------------------------

CREATE TABLE content_progress (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    content_id UUID NOT NULL,
    is_completed BOOLEAN NOT NULL DEFAULT FALSE,
    completed_at TIMESTAMPTZ,
    review_stage SMALLINT NOT NULL DEFAULT 0,
    next_review_at TIMESTAMPTZ,
    last_reviewed_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_content_progress_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_content_progress_content
        FOREIGN KEY (content_id) REFERENCES contents(id) ON DELETE CASCADE,
    CONSTRAINT uq_content_progress_user_content
        UNIQUE (user_id, content_id),
    CONSTRAINT chk_content_progress_completed_at
        CHECK (
            (is_completed = FALSE AND completed_at IS NULL)
            OR
            (is_completed = TRUE AND completed_at IS NOT NULL)
        ),
    CONSTRAINT chk_content_progress_review_stage
        CHECK (review_stage BETWEEN 0 AND 3)
);

CREATE INDEX idx_content_progress_user_id ON content_progress(user_id);
CREATE INDEX idx_content_progress_content_id ON content_progress(content_id);
CREATE INDEX idx_content_progress_due_reviews
    ON content_progress(user_id, next_review_at)
    WHERE is_completed = TRUE AND review_stage < 3 AND next_review_at IS NOT NULL;

