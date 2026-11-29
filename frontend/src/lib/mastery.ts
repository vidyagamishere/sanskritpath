/** Mirror of the server score, used by the client tests and the letters grid. */

export interface MasteryRow {
  mastery_score: number;
  first_try_correct_count: number;
  distinct_types: string[];
  distinct_session_days: number;
  distinct_session_count: number;
  is_mastered: boolean;
}

function quantize(value: number) {
  return Math.min(1, Math.max(0, Math.round(value * 1000) / 1000));
}

export function applyScore(row: MasteryRow, correct: boolean, firstTry: boolean, fullCredit: boolean): MasteryRow {
  let score = row.mastery_score;
  const next = { ...row, distinct_types: [...row.distinct_types] };
  if (correct && fullCredit && firstTry) {
    next.first_try_correct_count += 1;
    score += 0.15;
  } else if (correct && fullCredit) score += 0.05;
  else if (correct) score += 0.03;
  else score -= 0.12;
  next.mastery_score = quantize(score);
  const was = row.is_mastered;
  if (was && next.mastery_score < 0.5) next.is_mastered = false;
  else if (was) next.is_mastered = true;
  else {
    next.is_mastered =
      next.first_try_correct_count >= 5 &&
      next.distinct_types.length >= 2 &&
      next.distinct_session_days >= 2 &&
      next.distinct_session_count >= 2 &&
      next.mastery_score >= 0.8;
  }
  return next;
}

export function queueAfterAnswer(queue: string[], index: number, correct: boolean) {
  if (correct) return { queue, index: index + 1 };
  const id = queue[index];
  return { queue: [...queue.slice(0, index), ...queue.slice(index + 1), id], index };
}
