import { http, qs } from "./client";
import type {
  Alternative,
  AlternativeCreate,
  AlternativeUpdate,
  Answer,
  AnswerCreate,
  CompleteWeekPayload,
  Content,
  ContentCreate,
  ContentSummary,
  ContentUpdate,
  Course,
  CourseCreate,
  CourseTrail,
  CourseUpdate,
  DueReview,
  Enrollment,
  EnrollmentCreate,
  EnrollmentStatus,
  EnrollmentUpdate,
  Progress,
  ProgressUpsert,
  Question,
  QuestionCreate,
  QuestionUpdate,
  QuizQuestion,
  ReviewCompletePayload,
  ReviewCompleteResponse,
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

export const usersApi = {
  list: (params?: { limit?: number; offset?: number }) =>
    http.get<User[]>(`/users${qs(params)}`),
  get: (id: UUID) => http.get<User>(`/users/${id}`),
  create: (payload: UserCreate) => http.post<User>("/users", payload),
  update: (id: UUID, payload: UserUpdate) =>
    http.patch<User>(`/users/${id}`, payload),
  remove: (id: UUID) => http.del(`/users/${id}`),
};

export const coursesApi = {
  list: (params?: { is_active?: boolean; limit?: number; offset?: number }) =>
    http.get<Course[]>(`/courses${qs(params)}`),
  get: (id: UUID) => http.get<Course>(`/courses/${id}`),
  getTrail: (courseId: UUID, userId: UUID) =>
    http.get<CourseTrail>(`/courses/${courseId}/trail${qs({ user_id: userId })}`),
  create: (payload: CourseCreate) => http.post<Course>("/courses", payload),
  update: (id: UUID, payload: CourseUpdate) =>
    http.patch<Course>(`/courses/${id}`, payload),
  remove: (id: UUID) => http.del(`/courses/${id}`),
};

export const enrollmentsApi = {
  list: (params?: {
    user_id?: UUID;
    course_id?: UUID;
    status?: EnrollmentStatus;
    limit?: number;
    offset?: number;
  }) => http.get<Enrollment[]>(`/enrollments${qs(params)}`),
  create: (payload: EnrollmentCreate) =>
    http.post<Enrollment>("/enrollments", payload),
  update: (id: UUID, payload: EnrollmentUpdate) =>
    http.patch<Enrollment>(`/enrollments/${id}`, payload),
  remove: (id: UUID) => http.del(`/enrollments/${id}`),
};

export const weeksApi = {
  list: (params?: { course_id?: UUID; limit?: number; offset?: number }) =>
    http.get<Week[]>(`/weeks${qs(params)}`),
  create: (payload: WeekCreate) => http.post<Week>("/weeks", payload),
  update: (id: UUID, payload: WeekUpdate) =>
    http.patch<Week>(`/weeks/${id}`, payload),
  remove: (id: UUID) => http.del(`/weeks/${id}`),
};

export const subjectsApi = {
  list: (params?: { week_id?: UUID; limit?: number; offset?: number }) =>
    http.get<Subject[]>(`/subjects${qs(params)}`),
  create: (payload: SubjectCreate) => http.post<Subject>("/subjects", payload),
  update: (id: UUID, payload: SubjectUpdate) =>
    http.patch<Subject>(`/subjects/${id}`, payload),
  remove: (id: UUID) => http.del(`/subjects/${id}`),
};

export const contentsApi = {
  list: (params?: {
    subject_id?: UUID;
    is_active?: boolean;
    limit?: number;
    offset?: number;
  }) => http.get<Content[]>(`/contents${qs(params)}`),
  getQuiz: (contentId: UUID) =>
    http.get<QuizQuestion[]>(`/contents/${contentId}/quiz`),
  getSummary: (contentId: UUID) =>
    http.get<ContentSummary>(`/contents/${contentId}/summary`),
  create: (payload: ContentCreate) => http.post<Content>("/contents", payload),
  update: (id: UUID, payload: ContentUpdate) =>
    http.patch<Content>(`/contents/${id}`, payload),
  remove: (id: UUID) => http.del(`/contents/${id}`),
};

export const questionsApi = {
  list: (params?: {
    content_id?: UUID;
    is_active?: boolean;
    limit?: number;
    offset?: number;
  }) => http.get<Question[]>(`/questions${qs(params)}`),
  create: (payload: QuestionCreate) => http.post<Question>("/questions", payload),
  update: (id: UUID, payload: QuestionUpdate) =>
    http.patch<Question>(`/questions/${id}`, payload),
  remove: (id: UUID) => http.del(`/questions/${id}`),
};

export const alternativesApi = {
  list: (params?: { question_id?: UUID; limit?: number; offset?: number }) =>
    http.get<Alternative[]>(`/alternatives${qs(params)}`),
  create: (payload: AlternativeCreate) =>
    http.post<Alternative>("/alternatives", payload),
  update: (id: UUID, payload: AlternativeUpdate) =>
    http.patch<Alternative>(`/alternatives/${id}`, payload),
  remove: (id: UUID) => http.del(`/alternatives/${id}`),
};

export const answersApi = {
  create: (payload: AnswerCreate) => http.post<Answer>("/answers", payload),
};

export const progressApi = {
  upsert: (payload: ProgressUpsert) => http.put<Progress>("/progress", payload),
  completeWeek: (payload: CompleteWeekPayload) =>
    http.post<Progress[]>("/progress/complete-week", payload),
};

export const reviewsApi = {
  listDue: (userId: UUID) =>
    http.get<DueReview[]>(`/reviews/due${qs({ user_id: userId })}`),
  complete: (payload: ReviewCompletePayload) =>
    http.post<ReviewCompleteResponse>("/reviews/complete", payload),
};
