export interface Profile {
  id: string;
  display_name: string | null;
  username: string | null;
  role: string;
  timezone: string;
  daily_goal_xp: number;
  always_show_iast: boolean;
  autoplay_audio: boolean;
  avatar_url: string | null;
}

export interface Me {
  profile: Profile;
  wallet: { gems: number; hearts: number; hearts_max: number; streak_freezes: number };
  streak: { current_count: number; longest_count: number; last_goal_date: string | null; today_complete: boolean; freezes: number };
  daily_xp: number;
  daily_goal_xp: number;
  always_show_iast: boolean;
  autoplay_audio: boolean;
  script_mastery: { mastered: number; learning: number; new: number };
  enrolled_course_slugs: string[];
  achievements: { slug: string; title: string; description: string; unlocked_at?: string }[];
}

export interface Guide {
  slug: string;
  glyph: string;
  iast: string;
  kind: string;
  audio_key?: string | null;
  audio_url?: string | null;
  approx_en?: string | null;
  articulation?: string | null;
  length_class?: string | null;
  aspiration?: string | null;
  voicing?: string | null;
  contrast_note?: string | null;
  is_mastered?: boolean;
  mastery_score?: number;
  seen_count?: number;
}

export interface Option {
  id: string;
  label: string;
  label_iast?: string;
}

export interface Stem {
  id: string;
  type: string;
  xp: number;
  tags: string[];
  audio_url?: string | null;
  guides?: Guide[];
  card_id?: string;
  payload: {
    prompt?: { en?: string; sa?: string | null };
    audio_key?: string;
    audio_url?: string | null;
    introduce?: boolean;
    glyph?: string;
    iast?: string;
    mode?: string;
    options?: Option[];
    tiles?: string[];
    left?: { id: string; text: string; iast?: string; audio_key?: string }[];
    right?: { id: string; text: string }[];
    blank_sentence_sa?: string | null;
    hints?: string[];
    input?: string;
    cells?: Record<string, { prompt?: string }>;
  };
}

export interface GradeResponse {
  correct: boolean;
  xp_awarded: number;
  hearts_remaining: number;
  hearts_infinite: boolean;
  correct_answer_presentation: string;
  explanation: string;
  session_status: string;
  retry: boolean;
  newly_mastered: Guide[];
}

export interface LessonNode {
  id: string;
  slug: string;
  title: string;
  heart_mode: string;
  status: string;
  lesson_kind: string;
}

export interface SkillNode {
  id: string;
  slug: string;
  title: string;
  color?: string | null;
  crown_level: number;
  unlocked: boolean;
  is_checkpoint: boolean;
  lessons: LessonNode[];
}

export interface UnitNode {
  id: string;
  slug: string;
  title: string;
  description?: string | null;
  coming_soon: boolean;
  skills: SkillNode[];
}

export interface CoursePath {
  course: { slug: string; title: string; description?: string | null };
  units: UnitNode[];
  review_due: number;
}
