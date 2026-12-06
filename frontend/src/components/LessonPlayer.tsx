import { useEffect, useRef, useState } from "react";
import { AudioControls } from "@/components/AudioControls";
import { DevanagariText } from "@/components/DevanagariText";
import { AksharaKeyboard, ChoiceGrid, MatchBoard, TraceOrReveal, WordBank, answerFrom, hasAnswer } from "@/components/Exercises";
import { PronunciationGuide } from "@/components/PronunciationGuide";
import { playSpeech, stopSpeech } from "@/lib/audio";
import { speechFor } from "@/lib/speech";
import { queueAfterAnswer } from "@/lib/mastery";
import type { GradeResponse, Stem } from "@/lib/types";

export function LessonPlayer({
  exercises,
  heartMode,
  mastered,
  alwaysShow,
  autoplay,
  onGrade,
  onFinish,
  onQuit,
}: {
  exercises: Stem[];
  heartMode: string;
  mastered: Set<string>;
  alwaysShow: boolean;
  autoplay: boolean;
  onGrade: (exercise: Stem, submitted: Record<string, unknown>) => Promise<GradeResponse>;
  onFinish: () => void;
  onQuit: () => void;
}) {
  const [order, setOrder] = useState(exercises.map((item) => item.id));
  const [index, setIndex] = useState(0);
  const [optionId, setOptionId] = useState("");
  const [text, setText] = useState("");
  const [sequence, setSequence] = useState<string[]>([]);
  const [matches, setMatches] = useState<{ left_id: string; right_id: string }[]>([]);
  const [latin, setLatin] = useState(false);
  const [grade, setGrade] = useState<GradeResponse | null>(null);
  // Bumped after every answer so a retry of the same question starts with a clean widget.
  const [round, setRound] = useState(0);
  const [confirmQuit, setConfirmQuit] = useState(false);
  const [hearts, setHearts] = useState<number | null>(null);
  const retried = useRef(new Set<string>());
  const lastAutoplayKey = useRef<string | null>(null);
  const exercise = exercises.find((item) => item.id === order[index]);
  const isRetry = Boolean(exercise && retried.current.has(exercise.id));
  const isReview = Boolean(exercise && (exercise.tags || []).includes("review"));
  const showGuide = Boolean(exercise?.payload.introduce && exercise.guides?.[0]);

  useEffect(() => {
    if (!exercise || !autoplay) return;
    const listen = exercise.type.startsWith("listen");
    const introduce = Boolean(exercise.payload.introduce);
    if (!listen && !introduce) return;
    const speech = speechFor(exercise);
    const key = speech.audioKey || speech.url || speech.text || "";
    // Don't auto-play the same clip twice in a row (introduce, then listen).
    if (listen && key && lastAutoplayKey.current === key) return;
    let cancelled = false;
    void playSpeech(speech).then(() => {
      if (!cancelled && key) lastAutoplayKey.current = key;
    });
    return () => {
      cancelled = true;
      stopSpeech();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- replay only when the exercise id changes
  }, [exercise?.id, autoplay]);

  if (!exercise) {
    return (
      <div className="grid min-h-screen place-items-center bg-cream p-6">
        <button type="button" className="rounded-full bg-saffron px-6 text-cream" onClick={onFinish}>See your result</button>
      </div>
    );
  }

  const state = { optionId, text, sequence, matches };
  const ready = hasAnswer(exercise, state);
  const spoken = exercise.payload.prompt?.sa || exercise.payload.glyph || "";
  const listening = exercise.type.startsWith("listen");
  const speech = speechFor(exercise);

  function reset() {
    setOptionId("");
    setText("");
    setSequence([]);
    setMatches([]);
    setGrade(null);
    setRound((value) => value + 1);
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-xl flex-col bg-cream p-4">
      <header className="mb-4 flex items-center gap-3">
        <button type="button" aria-label="Close lesson" onClick={() => setConfirmQuit(true)}>✕</button>
        <div className="h-3 flex-1 overflow-hidden rounded-full bg-white" aria-label="Lesson progress">
          <div className="h-full bg-leaf" style={{ width: `${Math.min(100, (index / exercises.length) * 100)}%` }} />
        </div>
        <span>{heartMode === "infinite" ? "Unlimited hearts" : `Hearts ${hearts ?? ""}`}</span>
      </header>
      {(isRetry || isReview) && (
        <p className="mb-2 text-sm font-semibold text-pine" role="status">
          {isRetry ? "Let's try this one again" : "Review"}
        </p>
      )}
      <p lang="en" className="text-lg">{exercise.payload.prompt?.en}</p>
      {listening && (speech.audioKey || speech.url || speech.text) && (
        <div className="my-3 flex justify-center">
          <AudioControls text={speech.text} url={speech.url} audioKey={speech.audioKey} label="the Sanskrit audio" />
        </div>
      )}
      {spoken && !listening && !showGuide && exercise.type !== "script_trace" && (
        <div className="my-3">
          <DevanagariText text={spoken} mastered={mastered} alwaysShow={alwaysShow} />
        </div>
      )}
      {spoken && !listening && !showGuide && exercise.type === "script_trace" && (
        <div className="my-3 flex justify-center">
          <AudioControls text={spoken} url={speech.url} audioKey={speech.audioKey} />
        </div>
      )}
      {showGuide && <PronunciationGuide guide={exercise.guides![0]} />}
      <div className="my-4 flex-1">
        {exercise.payload.glyph && exercise.type === "script_trace" && <TraceOrReveal glyph={exercise.payload.glyph} iast={exercise.payload.iast} />}
        {exercise.payload.options && <ChoiceGrid options={exercise.payload.options} value={optionId} onChange={setOptionId} />}
        {exercise.payload.tiles && <WordBank tiles={exercise.payload.tiles} value={sequence} onChange={setSequence} />}
        {exercise.payload.left && exercise.payload.right && (
          <MatchBoard
            // A fresh board for every question, including a retry of the same one.
            key={`${exercise.id}:${round}`}
            left={exercise.payload.left}
            right={exercise.payload.right}
            onChange={setMatches}
            locked={Boolean(grade)}
          />
        )}
        {exercise.payload.blank_sentence_sa && <p lang="sa" className="deva text-3xl">{exercise.payload.blank_sentence_sa}</p>}
        {(exercise.type === "listen_type" || exercise.type === "translate_en_sa" || exercise.type === "translate_sa_en" || exercise.type === "fill_blank" || exercise.type === "table_drill") && exercise.payload.input !== "bank" && (
          <div>
            <label className="mb-2 block" htmlFor="answer">Your answer</label>
            <input id="answer" className="w-full rounded-xl border border-pine/30 p-3" value={text} onChange={(event) => setText(event.target.value)} />
            {exercise.type !== "translate_sa_en" && (
              <>
                <button type="button" className="mt-2 text-sm underline" onClick={() => setLatin((value) => !value)}>{latin ? "Devanagari keys" : "Type in IAST / Latin"}</button>
                {!latin && <div className="mt-3"><AksharaKeyboard onInsert={(value) => setText((current) => value === "\b" ? current.slice(0, -1) : current + value)} /></div>}
              </>
            )}
          </div>
        )}
      </div>
      {grade && (
        <div role="status" aria-live="polite" tabIndex={-1} className={`mb-3 rounded-2xl p-4 ${grade.correct ? "bg-leaf text-cream" : "bg-rose text-cream"}`}>
          <p>{grade.correct ? "Correct." : "Not yet."}</p>
          {!grade.correct && <p>Answer: {grade.correct_answer_presentation}</p>}
          {grade.explanation && <p>{grade.explanation}</p>}
          {grade.newly_mastered?.map((letter) => <p key={letter.slug}>You can read {letter.glyph} without help.</p>)}
        </div>
      )}
      {!grade ? (
        <button type="button" disabled={!ready} className="rounded-full bg-saffron px-6 text-cream disabled:opacity-40" onClick={async () => {
          const result = await onGrade(exercise, answerFrom(exercise, state));
          setGrade(result);
          setHearts(result.hearts_remaining);
        }}>Check</button>
      ) : (
        <button type="button" className="rounded-full bg-pine px-6 text-cream" onClick={() => {
          if (grade.session_status === "out_of_hearts") {
            onFinish();
            return;
          }
          if (!grade.correct) retried.current.add(exercise.id);
          const next = queueAfterAnswer(order, index, grade.correct);
          setOrder(next.queue);
          setIndex(next.index);
          reset();
        }}>Continue</button>
      )}
      {confirmQuit && (
        <div className="fixed inset-0 grid place-items-center bg-ink/40 p-4">
          <div className="rounded-2xl bg-cream p-6">
            <p>Leave this lesson?</p>
            <button type="button" onClick={onQuit}>Leave</button>
            <button type="button" onClick={() => setConfirmQuit(false)}>Stay</button>
          </div>
        </div>
      )}
    </div>
  );
}
