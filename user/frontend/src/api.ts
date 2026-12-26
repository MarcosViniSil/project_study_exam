/** Thin typed client for the Study Sister API.
 *
 * In development requests go to "/api", which Vite proxies to the FastAPI
 * server (see vite.config.ts). In production set VITE_API_URL to the API
 * origin (without a trailing slash).
 */
import type {
  Alternative,
  AlternativeCreate,
  AlternativeUpdate,
  Answer,
  AnswerCreate,
  Content,
  ContentCreate,
  ContentType,
  ContentUpdate,
  Course,
  CourseCreate,
  CourseUpdate,
  Enrollment,
  EnrollmentCreate,
  EnrollmentStatus,
  EnrollmentUpdate,
  Progress,
  ProgressUpsert,
  Question,
  QuestionCreate,
  QuestionUpdate,
  Subject,
  SubjectCreate,
  SubjectUpdate,
  User,
  UserCreate,
  UserUpdate,
  UUID,
  Week,
  WeekCreate,
  WeekUpdate,
} from "./types";

const RAW_BASE = import.meta.env.VITE_API_URL ?? "/api";
export const API_BASE = RAW_BASE.replace(/\/+$/, "");

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

type QueryValue = string | number | boolean | null | undefined;

function qs(params?: Record<string, QueryValue>): string {
  if (!params) return "";
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === null || value === undefined || value === "") continue;
    search.set(key, String(value));
  }
  const out = search.toString();
  return out ? `?${out}` : "";
}

async function request<T>(
  method: string,
  path: string,
  body?: unknown,
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers: body === undefined ? {} : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (error) {
    throw new ApiError(
      0,
      "network_error",
      "Não foi possível falar com o servidor. Verifique se a API está no ar.",
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }

  if (!response.ok) {
    const payload = data as { error?: string; message?: string; detail?: unknown };
    const message =
      payload?.message ??
      (typeof payload?.detail === "string" ? payload.detail : null) ??
      `Erro ${response.status}`;
    throw new ApiError(
      response.status,
      payload?.error ?? "http_error",
      message,
    );
  }

  return data as T;
}

const get = <T>(path: string) => request<T>("GET", path);
const post = <T>(path: string, body: unknown) => request<T>("POST", path, body);
const patch = <T>(path: string, body: unknown) =>
  request<T>("PATCH", path, body);
const put = <T>(path: string, body: unknown) => request<T>("PUT", path, body);
const del = (path: string) => request<void>("DELETE", path);

/* ------------------------------- Users ------------------------------- */

export const usersApi = {
  list: (params?: { limit?: number; offset?: number }) =>
    get<User[]>(`/users${qs(params)}`),
  get: (id: UUID) => get<User>(`/users/${id}`),
  create: (payload: UserCreate) => post<User>("/users", payload),
  update: (id: UUID, payload: UserUpdate) =>
    patch<User>(`/users/${id}`, payload),
  remove: (id: UUID) => del(`/users/${id}`),
};

/* ------------------------------ Courses ------------------------------ */

export const coursesApi = {
  list: (params?: { is_active?: boolean; limit?: number; offset?: number }) =>
    get<Course[]>(`/courses${qs(params)}`),
  get: (id: UUID) => get<Course>(`/courses/${id}`),
  create: (payload: CourseCreate) => post<Course>("/courses", payload),
  update: (id: UUID, payload: CourseUpdate) =>
    patch<Course>(`/courses/${id}`, payload),
  remove: (id: UUID) => del(`/courses/${id}`),
};

/* ---------------------------- Enrollments ---------------------------- */

export const enrollmentsApi = {
  list: (params?: {
    user_id?: UUID;
    course_id?: UUID;
    status?: EnrollmentStatus;
    limit?: number;
    offset?: number;
  }) => get<Enrollment[]>(`/enrollments${qs(params)}`),
  get: (id: UUID) => get<Enrollment>(`/enrollments/${id}`),
  create: (payload: EnrollmentCreate) =>
    post<Enrollment>("/enrollments", payload),
  update: (id: UUID, payload: EnrollmentUpdate) =>
    patch<Enrollment>(`/enrollments/${id}`, payload),
  remove: (id: UUID) => del(`/enrollments/${id}`),
};

/* ------------------------------- Weeks ------------------------------- */

export const weeksApi = {
  list: (params?: { course_id?: UUID; limit?: number; offset?: number }) =>
    get<Week[]>(`/weeks${qs(params)}`),
  create: (payload: WeekCreate) => post<Week>("/weeks", payload),
  update: (id: UUID, payload: WeekUpdate) =>
    patch<Week>(`/weeks/${id}`, payload),
  remove: (id: UUID) => del(`/weeks/${id}`),
};

/* ------------------------------ Subjects ----------------------------- */

export const subjectsApi = {
  list: (params?: { week_id?: UUID; limit?: number; offset?: number }) =>
    get<Subject[]>(`/subjects${qs(params)}`),
  create: (payload: SubjectCreate) => post<Subject>("/subjects", payload),
  update: (id: UUID, payload: SubjectUpdate) =>
    patch<Subject>(`/subjects/${id}`, payload),
  remove: (id: UUID) => del(`/subjects/${id}`),
};

/* ------------------------------ Contents ----------------------------- */

export const contentsApi = {
  list: (params?: {
    subject_id?: UUID;
    is_active?: boolean;
    limit?: number;
    offset?: number;
  }) => get<Content[]>(`/contents${qs(params)}`),
  create: (payload: ContentCreate) => post<Content>("/contents", payload),
  update: (id: UUID, payload: ContentUpdate) =>
    patch<Content>(`/contents/${id}`, payload),
  remove: (id: UUID) => del(`/contents/${id}`),
};

/* ----------------------------- Questions ----------------------------- */

export const questionsApi = {
  list: (params?: {
    content_id?: UUID;
    is_active?: boolean;
    limit?: number;
    offset?: number;
  }) => get<Question[]>(`/questions${qs(params)}`),
  create: (payload: QuestionCreate) => post<Question>("/questions", payload),
  update: (id: UUID, payload: QuestionUpdate) =>
    patch<Question>(`/questions/${id}`, payload),
  remove: (id: UUID) => del(`/questions/${id}`),
};

/* ---------------------------- Alternatives --------------------------- */

export const alternativesApi = {
  list: (params?: { question_id?: UUID; limit?: number; offset?: number }) =>
    get<Alternative[]>(`/alternatives${qs(params)}`),
  create: (payload: AlternativeCreate) =>
    post<Alternative>("/alternatives", payload),
  update: (id: UUID, payload: AlternativeUpdate) =>
    patch<Alternative>(`/alternatives/${id}`, payload),
  remove: (id: UUID) => del(`/alternatives/${id}`),
};

/* ------------------------------- Answers ----------------------------- */

export const answersApi = {
  list: (params?: {
    user_id?: UUID;
    question_id?: UUID;
    limit?: number;
    offset?: number;
  }) => get<Answer[]>(`/answers${qs(params)}`),
  create: (payload: AnswerCreate) => post<Answer>("/answers", payload),
  remove: (id: UUID) => del(`/answers/${id}`),
};

/* ------------------------------ Progress ----------------------------- */

export const progressApi = {
  list: (params?: {
    user_id?: UUID;
    content_id?: UUID;
    limit?: number;
    offset?: number;
  }) => get<Progress[]>(`/progress${qs(params)}`),
  upsert: (payload: ProgressUpsert) => put<Progress>("/progress", payload),
  remove: (id: UUID) => del(`/progress/${id}`),
};

export const CONTENT_TYPE_LABEL: Record<ContentType, string> = {
  VIDEO: "Vídeo",
  TEXT: "Leitura",
  PDF: "PDF",
  EXTERNAL_LINK: "Link externo",
};
