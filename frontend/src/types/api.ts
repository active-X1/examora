export type Block =
  | { type: 'paragraph'; text: string }
  | { type: 'math'; text: string }
  | { type: 'table'; rows: string[][] }
  | { type: 'image'; asset: string; alt: string }

export interface User { id: string; email: string; display_name: string; is_staff: boolean }
export interface Subject { code: string; name: string; examination: string }
export interface PublicOption { id: string; key: string; content: Block[] }
export interface PublicQuestion {
  id: string; subject: string; topic: string | null; year: number; difficulty: string
  stem: Block[]; options: PublicOption[]
}
export interface Feedback {
  question_id: string; selected_option_id: string; is_correct: boolean
  correct_option_id: string; correct_option_key: string
  explanation: Block[]; option_explanations: Record<string, Block[]>
}
export interface SessionItem { position: number; question: PublicQuestion; feedback: Feedback | null }
export interface PracticeSession {
  id: string; status: 'in_progress' | 'completed'; subject: string; started_at: string; items: SessionItem[]
}

export interface ExamItem { position: number; question: PublicQuestion; selected_option_id: string | null; seq: number; flagged: boolean }
export interface ExamSession {
  id: string; status: 'in_progress' | 'submitted'; subject: string; duration_seconds: number
  expires_at: string; server_now: string; seconds_remaining: number; items: ExamItem[]
}
export interface ExamResult { id: string; score: number; total: number; percentage: string; auto_submitted: boolean }
export interface ReviewItem {
  position: number; question_id: string; status: 'correct' | 'wrong' | 'unanswered'; flagged: boolean
  selected_option_id: string | null; correct_option_id: string; correct_option_key: string
  explanation: Block[]; option_explanations: Record<string, Block[]>
}

export interface History {
  exams: { id: string; subject: string; score: number; total: number; percentage: string; submitted_at: string }[]
  practice: { id: string; subject: string; status: string; total: number; answered: number; correct: number; started_at: string }[]
}
