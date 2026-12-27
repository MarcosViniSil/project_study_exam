/** Domain types mirroring the backend module schemas. */

export type UUID = string;
export type ISODate = string;

export interface User {
  id: UUID;
  name: string;
  email: string;
  created_at: ISODate;
  updated_at: ISODate;
}

export interface Course {
  id: UUID;
  title: string;
  description: string | null;
  thumbnail_url: string | null;
  is_active: boolean;
  created_at: ISODate;
  updated_at: ISODate;
}

export type EnrollmentStatus = "ACTIVE" | "COMPLETED" | "CANCELLED";

export interface Enrollment {
  id: UUID;
  user_id: UUID;
  course_id: UUID;
  enrolled_at: ISODate;
  status: EnrollmentStatus;
}

export interface Week {
  id: UUID;
  course_id: UUID;
  title: string;
  description: string | null;
  week_number: number;
  created_at: ISODate;
}

export interface Subject {
  id: UUID;
  week_id: UUID;
  title: string;
  description: string | null;
  position: number;
  created_at: ISODate;
}

export type ContentType = "VIDEO" | "TEXT" | "PDF" | "EXTERNAL_LINK";

export interface Content {
  id: UUID;
  subject_id: UUID;
  title: string;
  description: string | null;
  content_type: ContentType;
  video_url: string | null;
  summary_path: string | null;
  position: number;
  is_active: boolean;
  created_at: ISODate;
  updated_at: ISODate;
}

export interface ContentSummary {
  content_id: UUID;
  content_title: string;
  content_type: ContentType;
  subject_id: UUID;
  subject_title: string;
  week_id: UUID;
  week_number: number;
  week_title: string;
  course_id: UUID;
  course_title: string;
  summary_path: string;
  summary_url: string;
  markdown: string;
}

export interface Question {
  id: UUID;
  content_id: UUID;
  statement: string;
  explanation: string | null;
  is_active: boolean;
  created_at: ISODate;
  updated_at: ISODate;
}

export interface Alternative {
  id: UUID;
  question_id: UUID;
  description: string;
  is_correct: boolean;
  created_at: ISODate;
}

export interface Answer {
  id: UUID;
  user_id: UUID;
  question_id: UUID;
  alternative_id: UUID;
  is_correct: boolean;
  answered_at: ISODate;
}

export interface Progress {
  id: UUID;
  user_id: UUID;
  content_id: UUID;
  is_completed: boolean;
  completed_at: ISODate | null;
  review_stage?: number;
  next_review_at?: ISODate | null;
  last_reviewed_at?: ISODate | null;
  updated_at: ISODate;
}

export interface DueReview {
  progress_id: UUID;
  user_id: UUID;
  course_id: UUID;
  course_title: string;
  week_id: UUID;
  week_number: number;
  week_title: string;
  subject_id: UUID;
  subject_title: string;
  content_id: UUID;
  content_title: string;
  content_type: ContentType;
  completed_at: ISODate;
  review_stage: number;
  review_step: number;
  total_steps: number;
  interval_label: string;
  next_review_at: ISODate;
}

export interface ReviewCompletePayload {
  user_id: UUID;
  content_id: UUID;
}

export interface ReviewCompleteResponse {
  progress_id: UUID;
  content_id: UUID;
  review_stage: number;
  next_review_at: ISODate | null;
  last_reviewed_at: ISODate;
  next_interval_label: string | null;
}

/* ---------- Aggregated responses ---------- */

export interface TrailLesson {
  content: Content;
  week: Week;
  subject: Subject;
}

export interface CourseTrail {
  course: Course;
  enrollment: Enrollment | null;
  items: TrailLesson[];
  completed_content_ids: UUID[];
}

export interface QuizQuestion {
  question: Question;
  alternatives: Alternative[];
}

/* ---------- Input payloads ---------- */

export interface UserCreate {
  name: string;
  email: string;
  password: string;
}

export interface UserUpdate {
  name?: string;
  email?: string;
  password?: string;
}

export interface CourseCreate {
  title: string;
  description?: string | null;
  thumbnail_url?: string | null;
  is_active?: boolean;
}

export type CourseUpdate = Partial<CourseCreate>;

export interface EnrollmentCreate {
  user_id: UUID;
  course_id: UUID;
  status?: EnrollmentStatus;
}

export interface EnrollmentUpdate {
  status: EnrollmentStatus;
}

export interface WeekCreate {
  course_id: UUID;
  title: string;
  description?: string | null;
  week_number: number;
}

export type WeekUpdate = Partial<Omit<WeekCreate, "course_id">>;

export interface SubjectCreate {
  week_id: UUID;
  title: string;
  description?: string | null;
  position?: number;
}

export type SubjectUpdate = Partial<Omit<SubjectCreate, "week_id">>;

export interface ContentCreate {
  subject_id: UUID;
  title: string;
  description?: string | null;
  content_type?: ContentType;
  video_url?: string | null;
  summary_path?: string | null;
  position?: number;
  is_active?: boolean;
}

export type ContentUpdate = Partial<Omit<ContentCreate, "subject_id">>;

export interface QuestionCreate {
  content_id: UUID;
  statement: string;
  explanation?: string | null;
  is_active?: boolean;
}

export type QuestionUpdate = Partial<Omit<QuestionCreate, "content_id">>;

export interface AlternativeCreate {
  question_id: UUID;
  description: string;
  is_correct?: boolean;
}

export type AlternativeUpdate = Partial<Omit<AlternativeCreate, "question_id">>;

export interface AnswerCreate {
  user_id: UUID;
  question_id: UUID;
  alternative_id: UUID;
}

export interface ProgressUpsert {
  user_id: UUID;
  content_id: UUID;
  is_completed: boolean;
}

export interface CompleteWeekPayload {
  user_id: UUID;
  week_id: UUID;
}
