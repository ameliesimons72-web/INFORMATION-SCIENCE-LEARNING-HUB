import { useCallback, useEffect, useMemo, useState } from "react";
import { API_BASE_URL } from "./apiConfig";

async function apiRequest(path, token, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      ...(options.headers || {}),
      ...(token ? { Authorization: `Token ${token}` } : {}),
      ...(options.body && !(options.body instanceof FormData)
        ? { "Content-Type": "application/json" }
        : {}),
    },
  });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const validationMessages = Object.values(data)
      .flat()
      .filter((value) => typeof value === "string")
      .join(" ");
    throw new Error(
      data.detail || validationMessages || "Something went wrong. Please try again."
    );
  }
  return data;
}

function PageHeading({ eyebrow, title, description }) {
  return (
    <div className="workspace-heading">
      <p className="eyebrow">{eyebrow}</p>
      <h1>{title}</h1>
      <p>{description}</p>
    </div>
  );
}

function ProgressChart({ days }) {
  const [selectedDay, setSelectedDay] = useState("all");
  const visibleDays = days.filter(
    (day) =>
      selectedDay === "all" ||
      new Date(`${day.date}T12:00:00`).toLocaleDateString("en", {
        weekday: "short",
      }) === selectedDay
  );

  const chartWidth = 900;
  const chartHeight = 250;
  const left = 46;
  const right = 18;
  const top = 18;
  const bottom = 38;
  const plotWidth = chartWidth - left - right;
  const plotHeight = chartHeight - top - bottom;
  const xFor = (index) =>
    visibleDays.length <= 1
      ? left + plotWidth / 2
      : left + (index * plotWidth) / (visibleDays.length - 1);
  const series = [
    {
      key: "study_hours",
      label: "Study time",
      unit: "hours",
      className: "progress-series-study",
    },
    {
      key: "flashcards_reviewed",
      label: "Flashcards reviewed",
      unit: "cards",
      className: "progress-series-flashcards",
    },
    {
      key: "quiz_score",
      label: "Quiz score",
      unit: "%",
      className: "progress-series-quiz",
    },
  ];

  const makePoints = (key) => {
    const values = visibleDays.map((day) => day[key]);
    const max = Math.max(1, ...values.filter((value) => value !== null));
    return visibleDays
      .map((day, index) => {
        const value = day[key];
        if (value === null) return null;
        const y = top + plotHeight - (value / max) * plotHeight;
        return { x: xFor(index), y, day, value };
      })
      .filter(Boolean);
  };

  return (
    <div className="progress-chart-wrap">
      <div className="progress-chart-toolbar">
        <div className="progress-legend" aria-label="Chart series">
          {series.map((item) => (
            <span className="legend-item" key={item.key}>
              <i className={item.className} />
              {item.label} <small>({item.unit})</small>
            </span>
          ))}
        </div>
        <label className="day-filter">
          <span>Day</span>
          <select
            aria-label="Filter chart by day of week"
            value={selectedDay}
            onChange={(event) => setSelectedDay(event.target.value)}
          >
            <option value="all">All days</option>
            {["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((day) => (
              <option key={day} value={day}>{day}</option>
            ))}
          </select>
        </label>
      </div>
      <svg
        className="progress-line-chart"
        viewBox={`0 0 ${chartWidth} ${chartHeight}`}
        role="img"
        aria-label="Study time, flashcards reviewed, and quiz scores by day"
      >
        {[0, 0.5, 1].map((fraction) => {
          const y = top + plotHeight * fraction;
          return (
            <line
              key={fraction}
              x1={left}
              x2={chartWidth - right}
              y1={y}
              y2={y}
              className="progress-grid-line"
            />
          );
        })}
        {series.map((item) => {
          const points = makePoints(item.key);
          return (
            <g key={item.key}>
              {points.length > 1 && (
                <polyline
                  points={points.map((point) => `${point.x},${point.y}`).join(" ")}
                  className={`progress-chart-line ${item.className}`}
                />
              )}
              {points.map((point) => (
                <circle
                  key={`${item.key}-${point.day.date}`}
                  cx={point.x}
                  cy={point.y}
                  r="4"
                  className={`progress-chart-point ${item.className}`}
                >
                  <title>
                    {`${item.label}: ${point.value}${item.unit === "%" ? "%" : ` ${item.unit}`} on ${point.day.date}`}
                  </title>
                </circle>
              ))}
            </g>
          );
        })}
        {visibleDays.map((day, index) => (
          days.length > 7 && index % 5 !== 0 && index !== visibleDays.length - 1
            ? null
            : (
          <text
            key={day.date}
            x={xFor(index)}
            y={chartHeight - 10}
            textAnchor="middle"
            className="progress-chart-label"
          >
            {days.length > 7 ? day.date.slice(5) : day.label}
          </text>
            )
        ))}
      </svg>
      {!visibleDays.some(
        (day) =>
          day.study_minutes > 0 ||
          day.flashcards_reviewed > 0 ||
          day.quiz_score !== null
      ) && <p className="chart-empty">Log study time, review cards, or enter a quiz score to see your progress.</p>}
      <p className="chart-scale-note">
        Each line is scaled to its own unit; hover over a point for the recorded value.
      </p>
    </div>
  );
}

function FocusSession({ token, userId, onSaved }) {
  const storageKey = `learning-hub-study-start-${userId}`;
  const [startedAt, setStartedAt] = useState(() => {
    const stored = localStorage.getItem(storageKey);
    return stored ? Number(stored) : null;
  });
  const [now, setNow] = useState(0);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!startedAt) return undefined;
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, [startedAt]);

  const elapsedSeconds = startedAt ? Math.max(0, Math.floor((now - startedAt) / 1000)) : 0;
  const elapsedMinutes = Math.floor(elapsedSeconds / 60);
  const timeLabel = `${String(Math.floor(elapsedSeconds / 60)).padStart(2, "0")}:${String(
    elapsedSeconds % 60
  ).padStart(2, "0")}`;

  const start = () => {
    const timestamp = Date.now();
    localStorage.setItem(storageKey, String(timestamp));
    setStartedAt(timestamp);
    setNow(timestamp);
    setError("");
  };

  const finish = async () => {
    if (!startedAt || elapsedMinutes < 1) return;
    setSaving(true);
    setError("");
    try {
      await apiRequest("/api/activity/", token, {
        method: "POST",
        body: JSON.stringify({
          activity_type: "study_session",
          duration_minutes: elapsedMinutes,
        }),
      });
      localStorage.removeItem(storageKey);
      setStartedAt(null);
      setNow(Date.now());
      await onSaved();
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="focus-session">
      {startedAt ? (
        <>
          <span className="focus-timer" aria-live="polite">{timeLabel}</span>
          <button
            className="secondary-button"
            disabled={saving || elapsedMinutes < 1}
            onClick={finish}
          >
            {saving ? "Saving..." : "Finish session"}
          </button>
        </>
      ) : (
        <button className="primary-button" onClick={start}>Start study session</button>
      )}
      {error && <span className="inline-error" role="alert">{error}</span>}
    </div>
  );
}

export function UnitQuiz({ token, unitId, unitName, onQuizCompleted }) {
  const [quizzes, setQuizzes] = useState([]);
  const [attempts, setAttempts] = useState([]);
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [selectedQuiz, setSelectedQuiz] = useState(null);
  const [result, setResult] = useState(null);
  const [reviewAttempt, setReviewAttempt] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!unitId) return undefined;

    const controller = new AbortController();
    Promise.all([
      apiRequest(`/api/quizzes/?unit_id=${encodeURIComponent(unitId)}`, token, {
        signal: controller.signal,
      }),
      apiRequest("/api/quizzes/attempts/", token, {
        signal: controller.signal,
      }),
    ])
      .then(([availableQuizzes, studentAttempts]) => {
        setQuizzes(availableQuizzes);
        setAttempts(studentAttempts);
      })
      .catch((loadError) => {
        if (loadError.name !== "AbortError") setError(loadError.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [token, unitId]);

  const completedQuizIds = new Set(attempts.map((attempt) => attempt.quiz));
  const availableQuizzes = quizzes.filter(
    (quiz) => !completedQuizIds.has(quiz.id)
  );
  const completedQuizzes = quizzes.filter((quiz) =>
    completedQuizIds.has(quiz.id)
  );
  const startQuiz = async (quiz) => {
    setLoading(true);
    setError("");
    setResult(null);
    setReviewAttempt(null);
    setAnswers({});
    try {
      const quizQuestions = await apiRequest(
        `/api/quizzes/${quiz.id}/questions/`,
        token
      );
      setQuestions(quizQuestions);
      setSelectedQuiz(quiz);
      if (!quizQuestions.length) {
        setError("This quiz has no questions yet. Please check back later.");
      }
    } catch (loadError) {
      setError(loadError.message);
    } finally {
      setLoading(false);
    }
  };

  const reviewSavedAttempt = async (attemptId) => {
    setError("");
    setReviewAttempt(null);
    setResult(null);
    try {
      setReviewAttempt(
        await apiRequest(`/api/quizzes/attempts/${attemptId}/`, token)
      );
    } catch (loadError) {
      setError(loadError.message);
    }
  };

  const returnToQuizList = () => {
    setSelectedQuiz(null);
    setQuestions([]);
    setAnswers({});
    setResult(null);
    setReviewAttempt(null);
    setError("");
  };

  const submit = async (event) => {
    event.preventDefault();
    if (Object.keys(answers).length !== questions.length) {
      setError("Please answer every question before submitting.");
      return;
    }
    setSubmitting(true);
    setError("");
    try {
      const submittedResult = await apiRequest("/api/quizzes/submit/", token, {
        method: "POST",
        body: JSON.stringify({
          quiz_id: selectedQuiz.id,
          answers: questions.map((question) => ({
            question_id: question.id,
            selected_option: answers[question.id],
          })),
        }),
      });
      setResult(submittedResult);
      setAttempts((current) => [
        {
          id: submittedResult.attempt_id,
          quiz: selectedQuiz.id,
          quiz_title: selectedQuiz.title,
          unit_name: unitName,
          unit_code: selectedQuiz.unit_code,
          attempt_number: submittedResult.attempt_number,
          correct_count: submittedResult.correct,
          total_questions: submittedResult.total,
          score: submittedResult.score,
          completed_at: submittedResult.completed_at,
        },
        ...current,
      ]);
      try {
        await onQuizCompleted();
      } catch (refreshError) {
        setError(`Quiz graded, but progress could not refresh: ${refreshError.message}`);
      }
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setSubmitting(false);
    }
  };

  if (!unitId) {
    return (
      <section className="unit-quiz-player">
        <p className="form-error" role="alert">
          This course unit is not linked to any available quizzes.
        </p>
      </section>
    );
  }

  return (
    <div className="unit-quiz-player">
      {error && <p className="form-error" role="alert">{error}</p>}

      {!selectedQuiz && !reviewAttempt && (
        <>
          <section className="panel quiz-setup-panel">
            <p className="eyebrow">UNIT ASSESSMENT</p>
            <h2>{unitName}</h2>
            <p className="muted">
              Choose a published quiz. Your attempts and results are visible only to you.
            </p>
          </section>

          {loading ? (
            <p className="quiz-status" role="status">Loading quizzes...</p>
          ) : quizzes.length === 0 ? (
            <p className="quiz-status">
              No published quizzes are available for this unit yet.
            </p>
          ) : (
            <>
              <section className="quiz-list-section">
                <h2>Available Quizzes</h2>
                {availableQuizzes.length ? (
                  <div className="quiz-list">
                    {availableQuizzes.map((quiz) => (
                      <article className="quiz-list-card" key={quiz.id}>
                        <div>
                          <span className="quiz-list-status">Available</span>
                          <h3>{quiz.title}</h3>
                          <p>{quiz.unit_code} · {quiz.question_count} questions</p>
                        </div>
                        <button
                          className="primary-button"
                          type="button"
                          onClick={() => startQuiz(quiz)}
                        >
                          Start quiz
                        </button>
                      </article>
                    ))}
                  </div>
                ) : (
                  <p className="quiz-status">You have completed all available quizzes.</p>
                )}
              </section>

              <section className="quiz-list-section">
                <h2>Completed Quizzes</h2>
                {completedQuizzes.length ? (
                  <div className="quiz-list">
                    {completedQuizzes.map((quiz) => {
                      const quizAttempts = attempts.filter(
                        (attempt) => attempt.quiz === quiz.id
                      );
                      return (
                        <article className="quiz-list-card quiz-list-card-completed" key={quiz.id}>
                          <div>
                            <span className="quiz-list-status">Completed</span>
                            <h3>{quiz.title}</h3>
                            <p>
                              {quiz.unit_code} · {quiz.question_count} questions · Latest score {quiz.latest_score ?? quizAttempts[0]?.score}%
                            </p>
                          </div>
                          <div className="quiz-list-actions">
                            {quiz.allow_retakes && (
                              <button
                                className="secondary-button"
                                type="button"
                                onClick={() => startQuiz(quiz)}
                              >
                                Retake
                              </button>
                            )}
                          </div>
                          <div className="quiz-attempt-list">
                            <h4>Your attempts</h4>
                            {quizAttempts.map((attempt) => (
                              <div className="quiz-attempt-row" key={attempt.id}>
                                <span>
                                  Attempt {attempt.attempt_number} · {new Date(attempt.completed_at).toLocaleString()}
                                </span>
                                <strong>{attempt.score}%</strong>
                                <button
                                  className="text-button"
                                  type="button"
                                  onClick={() => reviewSavedAttempt(attempt.id)}
                                >
                                  Review answers
                                </button>
                              </div>
                            ))}
                          </div>
                        </article>
                      );
                    })}
                  </div>
                ) : (
                  <p className="quiz-status">Completed quizzes will appear here.</p>
                )}
              </section>
            </>
          )}
        </>
      )}

      {selectedQuiz && (
        <>
          <div className="quiz-active-heading">
            <div>
              <p className="eyebrow">{selectedQuiz.unit_code}</p>
              <h2>{selectedQuiz.title}</h2>
              <p>{questions.length} questions</p>
            </div>
            <button className="secondary-button" type="button" onClick={returnToQuizList}>
              Back to quizzes
            </button>
          </div>

          {loading ? (
            <p className="quiz-status" role="status">Loading questions...</p>
          ) : (
            <form className="quiz-form" onSubmit={submit}>
              <div className="quiz-progress-row">
                <strong>{Object.keys(answers).length} of {questions.length} answered</strong>
                <span>Choose one answer for every question</span>
              </div>
              {questions.map((question) => {
                const questionResult = result?.review.find(
                  (item) => item.question_id === question.id
                );
                return (
                  <fieldset
                    className={`quiz-question-card${questionResult ? (questionResult.is_correct ? " quiz-question-card--correct" : " quiz-question-card--incorrect") : ""}`}
                    key={question.id}
                    disabled={Boolean(result) || submitting}
                  >
                    <legend>
                      <span className="quiz-question-number">{question.order}</span>
                      <span>{question.prompt}</span>
                    </legend>
                    <div className="quiz-options" role="group" aria-label={`Question ${question.order} answers`}>
                      {Object.entries(question.options).map(([letter, text]) => {
                        const isCorrectOption = questionResult?.correct_option === letter;
                        const isSelectedWrong =
                          questionResult?.selected_option === letter && !questionResult.is_correct;
                        const optionClass = [
                          "quiz-option",
                          isCorrectOption ? "quiz-option--correct" : "",
                          isSelectedWrong ? "quiz-option--incorrect" : "",
                          answers[question.id] === letter && !questionResult
                            ? "quiz-option--selected"
                            : "",
                        ].filter(Boolean).join(" ");
                        return (
                          <button
                            className={optionClass}
                            type="button"
                            aria-pressed={answers[question.id] === letter}
                            disabled={Boolean(result) || submitting}
                            key={letter}
                            onClick={() => setAnswers((current) => ({ ...current, [question.id]: letter }))}
                          >
                            <span className="quiz-option-letter">{letter}</span>
                            <span className="quiz-option-text">{text}</span>
                          </button>
                        );
                      })}
                    </div>
                    {questionResult && (
                      <p className="quiz-explanation">
                        <strong>
                          Correct answer: {questionResult.correct_option}
                        </strong>
                        {" — "}{questionResult.explanation}
                      </p>
                    )}
                  </fieldset>
                );
              })}

              {result ? (
                <section className="quiz-score-card" aria-live="polite">
                  <div className="quiz-score-value">{result.score}%</div>
                  <div>
                    <p className="eyebrow">QUIZ SUBMITTED</p>
                    <h2>{result.correct} correct out of {result.total}</h2>
                    <p>Attempt {result.attempt_number} saved to your completed quizzes.</p>
                  </div>
                  <button className="secondary-button" type="button" onClick={returnToQuizList}>
                    View completed quizzes
                  </button>
                </section>
              ) : (
                <button
                  className="primary-button quiz-submit-button"
                  disabled={submitting || Object.keys(answers).length !== questions.length}
                >
                  {submitting ? "Marking quiz..." : "Submit quiz"}
                </button>
              )}
            </form>
          )}
        </>
      )}

      {reviewAttempt && (
        <section className="quiz-saved-review">
          <div className="quiz-active-heading">
            <div>
              <p className="eyebrow">
                ATTEMPT {reviewAttempt.attempt_number} · {reviewAttempt.unit_code}
              </p>
              <h2>{reviewAttempt.quiz_title}</h2>
              <p>
                {reviewAttempt.correct_count} of {reviewAttempt.total_questions} correct · {reviewAttempt.score}% ·{" "}
                {new Date(reviewAttempt.completed_at).toLocaleString()}
              </p>
            </div>
            <button className="secondary-button" type="button" onClick={returnToQuizList}>
              Back to quizzes
            </button>
          </div>
          {reviewAttempt.review.map((question) => (
            <article className="quiz-question-card" key={question.question_id}>
              <h3>{question.order}. {question.prompt}</h3>
              <p>
                Your answer: {question.selected_option} — {question.options[question.selected_option]}
              </p>
              <p>
                Correct answer: {question.correct_option} — {question.options[question.correct_option]}
              </p>
              <p className="quiz-explanation">{question.explanation}</p>
            </article>
          ))}
        </section>
      )}

      {!loading && !selectedQuiz && !reviewAttempt && !quizzes.length && error && (
        <button
          className="secondary-button"
          type="button"
          onClick={() => window.location.reload()}
        >
          Reload quizzes
        </button>
      )}
    </div>
  );
}

function ProgressPage({ token, userId }) {
  const [period, setPeriod] = useState("week");
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [refreshVersion, setRefreshVersion] = useState(0);

  const loadSummary = useCallback(() => {
    setLoading(true);
    setRefreshVersion((version) => version + 1);
  }, []);

  useEffect(() => {
    let active = true;
    apiRequest(`/api/progress/summary/?period=${period}`, token)
      .then((data) => {
        if (active) {
          setSummary(data);
          setError("");
        }
      })
      .catch((loadError) => {
        if (active) {
          setSummary(null);
          setError(loadError.message);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [period, refreshVersion, token]);

  const quizAverage = summary?.quiz_average;
  const mastery = summary?.flashcards_total
    ? Math.round((summary.flashcards_mastered / summary.flashcards_total) * 100)
    : 0;
  const studyHours = summary ? Math.floor(summary.study_minutes / 60) : 0;
  const studyRemainder = summary ? summary.study_minutes % 60 : 0;

  return (
    <div className="student-workspace">
      <PageHeading
        eyebrow="YOUR LEARNING ACTIVITY"
        title="Study progress"
        description="A clear picture of the time you study, cards you review, and quiz results you record."
      />
      {error && <p className="form-error" role="alert">{error}</p>}
      <section className="progress-dashboard panel">
        <div className="progress-dashboard-header">
          <div>
            <p className="eyebrow">ACTIVITY OVERVIEW</p>
            <h2>Track your growth</h2>
          </div>
          <div className="progress-controls">
            <div className="period-toggle" role="group" aria-label="Progress time period">
              {["week", "month"].map((item) => (
                <button
                  type="button"
                  key={item}
                  className={period === item ? "selected" : ""}
                  aria-pressed={period === item}
                  onClick={() => setPeriod(item)}
                >
                  {item === "week" ? "Weekly" : "Monthly"}
                </button>
              ))}
            </div>
            <FocusSession token={token} userId={userId} onSaved={loadSummary} />
          </div>
        </div>
        <div className="progress-metric-grid">
          <article className="progress-metric-card">
            <span className="metric-icon metric-purple">◷</span>
            <div><small>Study time</small><strong>{studyHours}h {studyRemainder}m</strong></div>
            <p>This {period}</p>
          </article>
          <article className="progress-metric-card">
            <span className="metric-icon metric-blue">▤</span>
            <div><small>Notes</small><strong>{summary?.notes_total ?? "—"}</strong></div>
            <p>{summary?.notes_new ?? 0} added this {period}</p>
          </article>
          <article className="progress-metric-card">
            <span className="metric-icon metric-teal">▣</span>
            <div><small>Flashcards</small><strong>{summary?.flashcards_total ?? "—"}</strong></div>
            <p>{mastery}% mastered · {summary?.flashcards_reviewed ?? 0} reviewed</p>
          </article>
          <article className="progress-metric-card">
            <span className="metric-icon metric-gold">✦</span>
            <div><small>Quizzes</small><strong>{summary?.quizzes_completed ?? "—"}</strong></div>
            <p>{quizAverage === null || quizAverage === undefined ? "No scores yet" : `${Math.round(quizAverage)}% average`}</p>
          </article>
        </div>
        {loading && !summary ? (
          <p className="muted">Loading your progress...</p>
        ) : summary ? (
          <ProgressChart key={period} days={summary.chart} />
        ) : null}
      </section>
    </div>
  );
}

function FlashcardsPage({ token, units }) {
  const [cards, setCards] = useState([]);
  const [form, setForm] = useState({ front: "", back: "", unit: "" });
  const [activeCardId, setActiveCardId] = useState(null);
  const [revealed, setRevealed] = useState(false);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const loadCards = useCallback(async () => {
    try {
      setCards(await apiRequest("/api/flashcards/", token));
      setError("");
    } catch (loadError) {
      setError(loadError.message);
    }
  }, [token]);

  useEffect(() => {
    let active = true;
    apiRequest("/api/flashcards/", token)
      .then((data) => {
        if (active) {
          setCards(data);
          setError("");
        }
      })
      .catch((loadError) => {
        if (active) setError(loadError.message);
      });
    return () => { active = false; };
  }, [token]);

  const submit = async (event) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    try {
      await apiRequest("/api/flashcards/", token, {
        method: "POST",
        body: JSON.stringify({
          front: form.front.trim(),
          back: form.back.trim(),
          ...(form.unit ? { unit: Number(form.unit) } : {}),
        }),
      });
      setForm({ front: "", back: "", unit: "" });
      await loadCards();
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setSaving(false);
    }
  };

  const review = async (card, mastered) => {
    setError("");
    try {
      await apiRequest(`/api/flashcards/${card.id}/review/`, token, {
        method: "POST",
        body: JSON.stringify({ mastered }),
      });
      setActiveCardId(null);
      setRevealed(false);
      await loadCards();
    } catch (reviewError) {
      setError(reviewError.message);
    }
  };

  const deleteCard = async (card) => {
    if (!window.confirm("Delete this flashcard?")) return;
    try {
      await apiRequest(`/api/flashcards/${card.id}/`, token, { method: "DELETE" });
      await loadCards();
    } catch (deleteError) {
      setError(deleteError.message);
    }
  };

  const activeCard = cards.find((card) => card.id === activeCardId);
  const unmasteredCount = cards.filter((card) => !card.is_mastered).length;

  return (
    <div className="student-workspace">
      <PageHeading
        eyebrow="ACTIVE RECALL"
        title="Flashcards"
        description={`${cards.length} cards in your collection · ${unmasteredCount} ready to practise.`}
      />
      {error && <p className="form-error" role="alert">{error}</p>}
      <div className="tools-two-column">
        <section className="panel">
          <h2>Create a flashcard</h2>
          <form className="tool-form" onSubmit={submit}>
            <label>Question or prompt<input maxLength="500" required value={form.front} onChange={(event) => setForm({ ...form, front: event.target.value })} /></label>
            <label>Answer<textarea required rows="4" value={form.back} onChange={(event) => setForm({ ...form, back: event.target.value })} /></label>
            <label>Course unit <span>(optional)</span>
              <select value={form.unit} onChange={(event) => setForm({ ...form, unit: event.target.value })}>
                <option value="">General study</option>
                {units.map((unit) => <option key={unit.id} value={unit.id}>{unit.name}</option>)}
              </select>
            </label>
            <button className="primary-button" disabled={saving}>{saving ? "Adding..." : "Add flashcard"}</button>
          </form>
        </section>
        <section className="panel flashcard-study-panel">
          <div className="panel-title-row"><h2>Study a card</h2><span>{cards.length} total</span></div>
          {activeCard ? (
            <article className="study-flashcard">
              <small>{activeCard.is_mastered ? "MASTERED" : "IN REVIEW"}</small>
              <h3>{revealed ? "Answer" : "Question"}</h3>
              <p>{revealed ? activeCard.back : activeCard.front}</p>
              {!revealed ? (
                <button className="primary-button" onClick={() => setRevealed(true)}>Reveal answer</button>
              ) : (
                <div className="review-actions">
                  <button className="secondary-button" onClick={() => review(activeCard, false)}>Study again</button>
                  <button className="primary-button" onClick={() => review(activeCard, true)}>I knew it</button>
                </div>
              )}
              <button className="text-button" onClick={() => { setActiveCardId(null); setRevealed(false); }}>Close study card</button>
            </article>
          ) : cards.length ? (
            <div className="empty-tool-state">
              <p>Use spaced practice to strengthen what you remember.</p>
              <button className="primary-button" onClick={() => { setActiveCardId(cards[0].id); setRevealed(false); }}>Start reviewing</button>
            </div>
          ) : <p className="muted">Add your first question and answer to start reviewing.</p>}
        </section>
      </div>
      <section className="panel tool-list-panel">
        <h2>Your flashcards</h2>
        {cards.length ? cards.map((card) => (
          <article className="tool-list-row" key={card.id}>
            <div><strong>{card.front}</strong><p>{card.unit ? units.find((unit) => unit.id === card.unit)?.name || "Course unit" : "General study"} · {card.review_count} reviews</p></div>
            <span className={card.is_mastered ? "status-pill mastered" : "status-pill"}>{card.is_mastered ? "Mastered" : "Learning"}</span>
            <button className="text-button danger-text" onClick={() => deleteCard(card)}>Delete</button>
          </article>
        )) : <p className="muted">No flashcards yet.</p>}
      </section>
    </div>
  );
}

function PlannerPage({ token }) {
  const [tasks, setTasks] = useState([]);
  const [form, setForm] = useState({ title: "", description: "", due_date: "" });
  const [displayMonth, setDisplayMonth] = useState(() => new Date());
  const [selectedDate, setSelectedDate] = useState(() => {
    const now = new Date();
    return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(
      now.getDate()
    ).padStart(2, "0")}`;
  });
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const loadTasks = useCallback(async () => {
    try {
      setTasks(await apiRequest("/api/planner/tasks/", token));
      setError("");
    } catch (loadError) {
      setError(loadError.message);
    }
  }, [token]);

  useEffect(() => {
    let active = true;
    apiRequest("/api/planner/tasks/", token)
      .then((data) => {
        if (active) {
          setTasks(data);
          setError("");
        }
      })
      .catch((loadError) => {
        if (active) setError(loadError.message);
      });
    return () => { active = false; };
  }, [token]);

  const submit = async (event) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    try {
      await apiRequest("/api/planner/tasks/", token, {
        method: "POST",
        body: JSON.stringify({
          ...form,
          due_date: form.due_date || selectedDate,
        }),
      });
      setForm({ title: "", description: "", due_date: selectedDate });
      await loadTasks();
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setSaving(false);
    }
  };

  const updateTask = async (task, changes) => {
    try {
      await apiRequest(`/api/planner/tasks/${task.id}/`, token, {
        method: "PATCH",
        body: JSON.stringify(changes),
      });
      await loadTasks();
    } catch (updateError) {
      setError(updateError.message);
    }
  };

  const deleteTask = async (task) => {
    try {
      await apiRequest(`/api/planner/tasks/${task.id}/`, token, { method: "DELETE" });
      await loadTasks();
    } catch (deleteError) {
      setError(deleteError.message);
    }
  };

  const dateKey = (date) =>
    `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(
      date.getDate()
    ).padStart(2, "0")}`;
  const firstOfMonth = new Date(displayMonth.getFullYear(), displayMonth.getMonth(), 1);
  const calendarStart = new Date(
    firstOfMonth.getFullYear(),
    firstOfMonth.getMonth(),
    1 - ((firstOfMonth.getDay() + 6) % 7)
  );
  const calendarDays = Array.from({ length: 42 }, (_, index) => {
    const date = new Date(
      calendarStart.getFullYear(),
      calendarStart.getMonth(),
      calendarStart.getDate() + index
    );
    return {
      date,
      key: dateKey(date),
      inMonth: date.getMonth() === displayMonth.getMonth(),
      isToday: dateKey(date) === dateKey(new Date()),
    };
  });
  const selectedTasks = tasks.filter((task) => task.due_date === selectedDate);
  const monthTasks = tasks.filter((task) => {
    if (!task.due_date) return false;
    const due = new Date(`${task.due_date}T12:00:00`);
    return due.getFullYear() === displayMonth.getFullYear() &&
      due.getMonth() === displayMonth.getMonth();
  });
  const monthRemaining = monthTasks.filter((task) => !task.completed).length;
  const overdueTasks = tasks.filter(
    (task) => !task.completed && task.due_date && task.due_date < dateKey(new Date())
  );
  const unscheduledTasks = tasks.filter((task) => !task.due_date && !task.completed);
  const selectedDateLabel = new Date(`${selectedDate}T12:00:00`).toLocaleDateString(
    undefined,
    { weekday: "long", month: "long", day: "numeric", year: "numeric" }
  );

  const changeMonth = (amount) => {
    const nextMonth = new Date(
      displayMonth.getFullYear(),
      displayMonth.getMonth() + amount,
      1
    );
    const nextDate = dateKey(nextMonth);
    setDisplayMonth(nextMonth);
    setSelectedDate(nextDate);
    setForm((current) => ({ ...current, due_date: nextDate }));
  };

  const selectDate = (key) => {
    setSelectedDate(key);
    const date = new Date(`${key}T12:00:00`);
    if (
      date.getMonth() !== displayMonth.getMonth() ||
      date.getFullYear() !== displayMonth.getFullYear()
    ) {
      setDisplayMonth(date);
    }
    setForm((current) => ({ ...current, due_date: key }));
  };

  const goToToday = () => {
    const today = new Date();
    setDisplayMonth(today);
    selectDate(dateKey(today));
  };

  return (
    <div className="student-workspace">
      <PageHeading
        eyebrow="PLAN YOUR NEXT STEPS"
        title="Study planner"
        description="Plan your study month, keep deadlines visible, and track each task through to completion."
      />
      {error && <p className="form-error" role="alert">{error}</p>}
      <div className="planner-overview">
        <article className="planner-overview-card">
          <span className="planner-overview-icon">▣</span>
          <div><small>Tasks this month</small><strong>{monthTasks.length}</strong></div>
          <p>{monthRemaining} still to do</p>
        </article>
        <article className="planner-overview-card">
          <span className="planner-overview-icon planner-overdue-icon">!</span>
          <div><small>Overdue</small><strong>{overdueTasks.length}</strong></div>
          <p>Need your attention</p>
        </article>
        <article className="planner-overview-card">
          <span className="planner-overview-icon planner-unscheduled-icon">＋</span>
          <div><small>Unscheduled</small><strong>{unscheduledTasks.length}</strong></div>
          <p>Tasks without a due date</p>
        </article>
      </div>

      <section className="panel planner-calendar-panel">
        <div className="planner-calendar-heading">
          <div>
            <p className="eyebrow">YOUR STUDY SCHEDULE</p>
            <h2>{displayMonth.toLocaleDateString(undefined, { month: "long", year: "numeric" })}</h2>
          </div>
          <div className="planner-calendar-controls">
            <button className="calendar-today-button" onClick={goToToday}>Today</button>
            <button aria-label="Previous month" onClick={() => changeMonth(-1)}>‹</button>
            <button aria-label="Next month" onClick={() => changeMonth(1)}>›</button>
          </div>
        </div>
        <div className="planner-calendar-grid" role="grid" aria-label="Study planner calendar">
          {["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((day) => (
            <div className="planner-weekday" role="columnheader" key={day}>{day}</div>
          ))}
          {calendarDays.map(({ date, key, inMonth, isToday }) => {
            const dayTasks = tasks.filter((task) => task.due_date === key);
            const openCount = dayTasks.filter((task) => !task.completed).length;
            const selected = key === selectedDate;
            return (
              <button
                type="button"
                role="gridcell"
                aria-selected={selected}
                aria-label={`${date.toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" })}${dayTasks.length ? `, ${dayTasks.length} ${dayTasks.length === 1 ? "task" : "tasks"}` : ", no tasks"}${isToday ? ", today" : ""}`}
                className={[
                  "planner-calendar-day",
                  inMonth ? "" : "outside-month",
                  isToday ? "today" : "",
                  selected ? "selected" : "",
                  openCount ? "has-open-tasks" : "",
                  dayTasks.length && !openCount ? "all-tasks-done" : "",
                ].filter(Boolean).join(" ")}
                key={key}
                onClick={() => selectDate(key)}
              >
                <span className="calendar-day-number">{date.getDate()}</span>
                {dayTasks.length > 0 && (
                  <span className="calendar-day-tasks">
                    <i aria-hidden="true" />
                    {dayTasks.length} {dayTasks.length === 1 ? "task" : "tasks"}
                  </span>
                )}
              </button>
            );
          })}
        </div>
        <div className="planner-calendar-legend">
          <span><i className="legend-open" /> Tasks due</span>
          <span><i className="legend-done" /> All complete</span>
          <span><i className="legend-today" /> Today</span>
        </div>
      </section>

      <div className="planner-workspace-grid">
        <section className="panel planner-create-panel">
          <p className="eyebrow">MAKE A PLAN</p>
          <h2>Add a study task</h2>
          <p className="settings-description">Selected date: <strong>{selectedDateLabel}</strong></p>
          <form className="tool-form" onSubmit={submit}>
            <label>Task title<input required maxLength="200" value={form.title} onChange={(event) => setForm({ ...form, title: event.target.value })} placeholder="Revise information retrieval" /></label>
            <label>Notes <span>(optional)</span><textarea rows="3" value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} placeholder="Add a few details to help you get started" /></label>
            <label>Due date<input type="date" value={form.due_date || selectedDate} onChange={(event) => selectDate(event.target.value)} /></label>
            <button className="primary-button" disabled={saving}>{saving ? "Adding..." : "Add to planner"}</button>
          </form>
        </section>

        <section className="panel planner-day-panel">
          <div className="panel-title-row">
            <div><p className="eyebrow">SELECTED DAY</p><h2>{selectedDateLabel}</h2></div>
            <span>{selectedTasks.filter((task) => !task.completed).length} remaining</span>
          </div>
          {selectedTasks.length ? selectedTasks.map((task) => (
            <article className={task.completed ? "planner-task completed" : "planner-task"} key={task.id}>
              <input type="checkbox" checked={task.completed} onChange={(event) => updateTask(task, { completed: event.target.checked })} aria-label={`Mark ${task.title} ${task.completed ? "incomplete" : "complete"}`} />
              <div><strong>{task.title}</strong>{task.description && <p>{task.description}</p>}<small>Scheduled for this day</small></div>
              <button className="text-button danger-text" onClick={() => deleteTask(task)}>Delete</button>
            </article>
          )) : (
            <div className="planner-day-empty">
              <span aria-hidden="true">✦</span>
              <strong>Nothing scheduled yet</strong>
              <p>Add a task for this date or choose another day on the calendar.</p>
            </div>
          )}
          {unscheduledTasks.length > 0 && (
            <div className="unscheduled-task-list">
              <h3>Unscheduled tasks</h3>
              {unscheduledTasks.map((task) => (
                <article className="planner-task" key={task.id}>
                  <input type="checkbox" checked={task.completed} onChange={(event) => updateTask(task, { completed: event.target.checked })} aria-label={`Mark ${task.title} complete`} />
                  <div><strong>{task.title}</strong>{task.description && <p>{task.description}</p>}<small>No due date</small></div>
                  <button className="text-button danger-text" onClick={() => deleteTask(task)}>Delete</button>
                </article>
              ))}
            </div>
          )}
        </section>
      </div>

      <details className="panel planner-all-tasks">
        <summary>All planned tasks <span>{tasks.length}</span></summary>
        {tasks.length ? tasks.map((task) => (
          <article className={task.completed ? "planner-task completed" : "planner-task"} key={task.id}>
            <input type="checkbox" checked={task.completed} onChange={(event) => updateTask(task, { completed: event.target.checked })} aria-label={`Mark ${task.title} ${task.completed ? "incomplete" : "complete"}`} />
            <div><strong>{task.title}</strong>{task.description && <p>{task.description}</p>}<small>{task.due_date ? `Due ${new Date(`${task.due_date}T12:00:00`).toLocaleDateString()}` : "No due date"}</small></div>
            <button className="text-button danger-text" onClick={() => deleteTask(task)}>Delete</button>
          </article>
        )) : <p className="muted">No study tasks yet. Add one above to get started.</p>}
      </details>
    </div>
  );
}

function BookmarksPage({ token }) {
  const [resources, setResources] = useState([]);
  const [bookmarks, setBookmarks] = useState([]);
  const [resourceId, setResourceId] = useState("");
  const [error, setError] = useState("");
  const load = useCallback(async () => {
    try {
      const [resourceData, bookmarkData] = await Promise.all([
        apiRequest("/api/learning-resources/"),
        apiRequest("/api/bookmarks/", token),
      ]);
      setResources(resourceData);
      setBookmarks(bookmarkData);
      setError("");
    } catch (loadError) {
      setError(loadError.message);
    }
  }, [token]);

  useEffect(() => {
    let active = true;
    Promise.all([
      apiRequest("/api/learning-resources/"),
      apiRequest("/api/bookmarks/", token),
    ])
      .then(([resourceData, bookmarkData]) => {
        if (active) {
          setResources(resourceData);
          setBookmarks(bookmarkData);
          setError("");
        }
      })
      .catch((loadError) => {
        if (active) setError(loadError.message);
      });
    return () => { active = false; };
  }, [token]);

  const addBookmark = async (event) => {
    event.preventDefault();
    setError("");
    try {
      await apiRequest("/api/bookmarks/", token, {
        method: "POST",
        body: JSON.stringify({ resource: Number(resourceId) }),
      });
      setResourceId("");
      await load();
    } catch (saveError) {
      setError(saveError.message);
    }
  };

  const removeBookmark = async (bookmark) => {
    try {
      await apiRequest(`/api/bookmarks/${bookmark.id}/`, token, { method: "DELETE" });
      await load();
    } catch (deleteError) {
      setError(deleteError.message);
    }
  };

  const savedResourceIds = useMemo(
    () => new Set(bookmarks.map((bookmark) => bookmark.resource)),
    [bookmarks]
  );
  const availableResources = resources.filter((resource) => !savedResourceIds.has(resource.id));

  return (
    <div className="student-workspace">
      <PageHeading
        eyebrow="YOUR SAVED MATERIALS"
        title="Bookmarks"
        description="Keep useful course resources close so you can return to them quickly."
      />
      {error && <p className="form-error" role="alert">{error}</p>}
      <section className="panel bookmark-add-panel">
        <h2>Save a learning resource</h2>
        <form className="bookmark-add-form" onSubmit={addBookmark}>
          <label htmlFor="bookmark-resource">Available resources</label>
          <select id="bookmark-resource" required value={resourceId} onChange={(event) => setResourceId(event.target.value)}>
            <option value="">Choose a resource</option>
            {availableResources.map((resource) => (
              <option key={resource.id} value={resource.id}>{resource.title} · {resource.unit_name || resource.unit}</option>
            ))}
          </select>
          <button className="primary-button" disabled={!availableResources.length}>Save bookmark</button>
        </form>
        {!availableResources.length && <p className="muted">All available resources are saved, or no resources have been added yet.</p>}
      </section>
      <section className="panel tool-list-panel">
        <div className="panel-title-row"><h2>Saved resources</h2><span>{bookmarks.length} saved</span></div>
        {bookmarks.length ? bookmarks.map((bookmark) => {
          const resource = bookmark.resource_detail;
          return (
            <article className="tool-list-row" key={bookmark.id}>
              <div><strong>{resource.title}</strong><p>{resource.unit_name || "Course material"} · {resource.resource_type.replaceAll("_", " ")}</p></div>
              {resource.file && <a className="secondary-button link-button" href={resource.file.startsWith("http") ? resource.file : `${API_BASE_URL}${resource.file}`} target="_blank" rel="noreferrer">Open</a>}
              <button className="text-button danger-text" onClick={() => removeBookmark(bookmark)}>Remove</button>
            </article>
          );
        }) : <p className="muted">You have not saved any resources yet.</p>}
      </section>
    </div>
  );
}

function ResourcesPage() {
  const [resources, setResources] = useState([]);
  const [error, setError] = useState("");
  useEffect(() => {
    apiRequest("/api/learning-resources/", "")
      .then(setResources)
      .catch((loadError) => setError(loadError.message));
  }, []);

  return (
    <div className="student-workspace">
      <PageHeading eyebrow="COURSE MATERIALS" title="Resources" description="Browse notes, slides, practice papers, and other materials shared by your instructors." />
      {error && <p className="form-error" role="alert">{error}</p>}
      <section className="panel tool-list-panel">
        {resources.length ? resources.map((resource) => (
          <article className="tool-list-row" key={resource.id}>
            <div><strong>{resource.title}</strong><p>{resource.unit_name || `Unit ${resource.unit}`} · {resource.resource_type.replaceAll("_", " ")}</p>{resource.description && <p>{resource.description}</p>}</div>
            {resource.file && <a className="secondary-button link-button" href={resource.file.startsWith("http") ? resource.file : `${API_BASE_URL}${resource.file}`} target="_blank" rel="noreferrer">Open resource</a>}
          </article>
        )) : <p className="muted">No resources are available yet.</p>}
      </section>
    </div>
  );
}

function AboutPage() {
  return (
    <div className="student-workspace">
      <PageHeading eyebrow="ABOUT THIS PROJECT" title="Information Science Learning Hub" description="A focused study space for organising course materials, practising recall, and tracking learning activity." />
      <section className="panel about-panel">
        <h2>Learn, revise, excel</h2>
        <p>The Learning Hub brings your Information Science course structure and personal study tools together in one place. Use your planner to organise upcoming work, save useful resources with bookmarks, and create flashcards for active recall.</p>
        <div className="about-feature-grid">
          <article><span>📚</span><strong>Course resources</strong><p>Keep learning materials organised by unit.</p></article>
          <article><span>🧠</span><strong>Active revision</strong><p>Practise key concepts with your own flashcards.</p></article>
          <article><span>📈</span><strong>Personal progress</strong><p>Review your real study sessions and results over time.</p></article>
        </div>
      </section>
    </div>
  );
}

function ContactPage({ token }) {
  const [form, setForm] = useState({ subject: "", message: "" });
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [saving, setSaving] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    setSuccess("");
    try {
      await apiRequest("/api/contact/messages/", token, {
        method: "POST",
        body: JSON.stringify(form),
      });
      setForm({ subject: "", message: "" });
      setSuccess("Your message was sent to the learning hub administrators.");
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="student-workspace">
      <PageHeading eyebrow="WE'RE HERE TO HELP" title="Contact the team" description="Send a question or report an issue. Your message will be saved for the learning hub administrators to review." />
      <section className="panel contact-panel">
        <h2>Send us a message</h2>
        <form className="tool-form" onSubmit={submit}>
          <label>Subject<input required maxLength="150" value={form.subject} onChange={(event) => setForm({ ...form, subject: event.target.value })} placeholder="How can we help?" /></label>
          <label>Message<textarea required minLength="10" maxLength="4000" rows="7" value={form.message} onChange={(event) => setForm({ ...form, message: event.target.value })} placeholder="Tell us a little more..." /></label>
          {error && <p className="form-error" role="alert">{error}</p>}
          {success && <p className="form-success" role="status">{success}</p>}
          <button className="primary-button" disabled={saving}>{saving ? "Sending..." : "Send message"}</button>
        </form>
      </section>
    </div>
  );
}

function PasswordChangeForm({ token }) {
  const [form, setForm] = useState({
    current_password: "",
    new_password: "",
    confirm_password: "",
  });
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [saving, setSaving] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    setSuccess("");
    try {
      await apiRequest("/api/auth/password/", token, {
        method: "POST",
        body: JSON.stringify(form),
      });
      setForm({ current_password: "", new_password: "", confirm_password: "" });
      setSuccess("Your password has been updated.");
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <section className="panel security-panel">
      <h2>Password management</h2>
      <p className="settings-description">Use your current password to confirm this change.</p>
      <form className="tool-form password-form" onSubmit={submit}>
        <label>Current password<input type="password" autoComplete="current-password" required value={form.current_password} onChange={(event) => setForm({ ...form, current_password: event.target.value })} /></label>
        <label>New password<input type="password" autoComplete="new-password" minLength="8" required value={form.new_password} onChange={(event) => setForm({ ...form, new_password: event.target.value })} /></label>
        <label>Confirm new password<input type="password" autoComplete="new-password" minLength="8" required value={form.confirm_password} onChange={(event) => setForm({ ...form, confirm_password: event.target.value })} /></label>
        {error && <p className="form-error" role="alert">{error}</p>}
        {success && <p className="form-success" role="status">{success}</p>}
        <button className="primary-button" disabled={saving}>{saving ? "Updating..." : "Change password"}</button>
      </form>
    </section>
  );
}

function SessionSecurityPanel({ token, onSignOut }) {
  const [sessions, setSessions] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    apiRequest("/api/auth/sessions/", token)
      .then((data) => {
        if (active) setSessions(data.sessions || []);
      })
      .catch((loadError) => {
        if (active) setError(loadError.message);
      });
    return () => { active = false; };
  }, [token]);

  return (
    <section className="panel security-panel">
      <div className="panel-title-row">
        <div><h2>Active sessions</h2><p className="settings-description">Review the browser currently signed in to your account.</p></div>
        <span>{sessions.length} active</span>
      </div>
      {error && <p className="form-error" role="alert">{error}</p>}
      {sessions.map((session) => (
        <article className="session-row" key={session.id}>
          <span className="session-status-dot" />
          <div>
            <strong>{session.is_current ? "This device · Current session" : session.device}</strong>
            <p>{session.device}</p>
            <small>Active {new Date(session.last_active).toLocaleString()}</small>
          </div>
          <span className="status-pill mastered">Active</span>
        </article>
      ))}
      <p className="session-policy">
        This account currently uses one active sign-in token. Signing out revokes it.
      </p>
      <button className="secondary-button" onClick={onSignOut}>Sign out of this account</button>
    </section>
  );
}

function MyProfilePage({ token, user, onSignOut, onProfileChange }) {
  const [profile, setProfile] = useState(null);
  const [form, setForm] = useState({
    name: user?.name || "",
    email: user?.email || "",
    university: "",
    programme: "",
    academic_year: "Year 1",
  });
  const [picture, setPicture] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    let active = true;
    apiRequest("/api/profile/", token)
      .then((data) => {
        if (active) {
          setProfile(data);
          setForm({
            name: data.name || "",
            email: data.email || "",
            university: data.university || "",
            programme: data.programme || "",
            academic_year: data.academic_year || "Year 1",
          });
          onProfileChange(data);
        }
      })
      .catch((loadError) => {
        if (active) setError(loadError.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [token, onProfileChange]);

  const submit = async (event) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    setSuccess("");
    const body = new FormData();
    Object.entries(form).forEach(([key, value]) => body.append(key, value));
    if (picture) body.append("profile_picture", picture);
    try {
      const updatedProfile = await apiRequest("/api/profile/", token, {
        method: "PATCH",
        body,
      });
      setProfile(updatedProfile);
      setPicture(null);
      setSuccess("Your profile has been updated.");
      onProfileChange(updatedProfile);
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="student-workspace">
      <PageHeading eyebrow="YOUR ACCOUNT" title="My profile" description="Manage your personal information, academic details, and account security." />
      {error && <p className="form-error" role="alert">{error}</p>}
      <section className="panel profile-editor-panel">
        <div className="profile-editor-heading">
          {profile?.profile_picture ? (
            <img className="profile-picture-preview" src={profile.profile_picture} alt="Your profile" />
          ) : (
            <div className="profile-picture-placeholder" aria-hidden="true">
              {(form.name || user?.name || "S").slice(0, 1).toUpperCase()}
            </div>
          )}
          <div><h2>Personal and academic details</h2><p className="settings-description">Your details are private to your student account.</p></div>
        </div>
        {loading ? <p className="muted">Loading your profile...</p> : (
          <form className="tool-form profile-form" onSubmit={submit}>
            <div className="profile-form-grid">
              <label>Full name<input required maxLength="150" value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} /></label>
              <label>Email address<input type="email" required value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} /></label>
              <label>University<input required maxLength="200" value={form.university} onChange={(event) => setForm({ ...form, university: event.target.value })} /></label>
              <label>Programme<input maxLength="200" value={form.programme} onChange={(event) => setForm({ ...form, programme: event.target.value })} placeholder="e.g. Information Science" /></label>
              <label>Academic year
                <select value={form.academic_year} onChange={(event) => setForm({ ...form, academic_year: event.target.value })}>
                  {["Year 1", "Year 2", "Year 3", "Year 4", "Other"].map((year) => <option key={year}>{year}</option>)}
                </select>
              </label>
              <label>Profile picture <span>(JPG, PNG, or WebP; up to 5 MB)</span>
                <input type="file" accept="image/jpeg,image/png,image/webp" onChange={(event) => setPicture(event.target.files?.[0] || null)} />
              </label>
            </div>
            {picture && <p className="selected-picture-name">Selected: {picture.name}</p>}
            {success && <p className="form-success" role="status">{success}</p>}
            <button className="primary-button" disabled={saving || loading}>{saving ? "Saving..." : "Save profile"}</button>
          </form>
        )}
      </section>
      <div className="tools-two-column account-security-grid">
        <PasswordChangeForm token={token} />
        <SessionSecurityPanel token={token} onSignOut={onSignOut} />
      </div>
      <section className="panel signout-panel">
        <div><h2>Sign out</h2><p className="settings-description">End your current session on this device.</p></div>
        <button className="secondary-button" onClick={onSignOut}>Sign out</button>
      </section>
    </div>
  );
}

const DEFAULT_PREFERENCES = {
  appearance: "light",
  theme: "purple",
  language: "en",
  high_contrast: false,
  font_size: "medium",
  reading_preference: "standard",
  study_reminders: true,
  quiz_reminders: true,
  announcements: true,
  study_goal_minutes: 60,
  preferred_study_time: "flexible",
  revision_reminders: true,
};

function SettingsPage({ token, onProfileChange, onSignOut }) {
  const [preferences, setPreferences] = useState(DEFAULT_PREFERENCES);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    let active = true;
    apiRequest("/api/profile/", token)
      .then((profile) => {
        if (active) {
          setPreferences(Object.fromEntries(
            Object.keys(DEFAULT_PREFERENCES).map((key) => [key, profile[key] ?? DEFAULT_PREFERENCES[key]])
          ));
          onProfileChange(profile);
        }
      })
      .catch((loadError) => {
        if (active) setError(loadError.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [token, onProfileChange]);

  const updatePreference = (key, value) => {
    setPreferences((current) => ({ ...current, [key]: value }));
    setSuccess("");
  };

  const save = async (event) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    setSuccess("");
    try {
      const updatedProfile = await apiRequest("/api/profile/", token, {
        method: "PATCH",
        body: JSON.stringify(preferences),
      });
      setPreferences(Object.fromEntries(
        Object.keys(DEFAULT_PREFERENCES).map((key) => [key, updatedProfile[key] ?? DEFAULT_PREFERENCES[key]])
      ));
      onProfileChange(updatedProfile);
      setSuccess("Your settings have been saved.");
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="student-workspace">
      <PageHeading eyebrow="MAKE IT YOURS" title="Settings" description="Personalise how your learning hub looks and how you organise your study." />
      {error && <p className="form-error" role="alert">{error}</p>}
      {loading ? <p className="muted">Loading your settings...</p> : (
        <>
          <form className="settings-form" onSubmit={save}>
            <section className="panel settings-section">
              <h2>Appearance</h2>
              <p className="settings-description">Choose a display mode and accent theme.</p>
              <div className="settings-control-grid">
                <label>Display mode
                  <select value={preferences.appearance} onChange={(event) => updatePreference("appearance", event.target.value)}>
                    <option value="light">Light mode</option><option value="dark">Dark mode</option>
                  </select>
                </label>
                <label>Accent theme
                  <select value={preferences.theme} onChange={(event) => updatePreference("theme", event.target.value)}>
                    <option value="purple">Purple</option><option value="ocean">Ocean blue</option><option value="forest">Forest green</option>
                  </select>
                </label>
              </div>
            </section>

            <section className="panel settings-section">
              <h2>Notifications</h2>
              <p className="settings-description">Choose which study updates you want enabled for your account.</p>
              <div className="settings-toggle-list">
                {[
                  ["study_reminders", "Study reminders", "Reminders to keep your study plan moving."],
                  ["quiz_reminders", "Quiz reminders", "Prompts for upcoming quiz practice."],
                  ["announcements", "Announcements", "Updates from the learning hub."],
                ].map(([key, label, description]) => (
                  <label className="settings-toggle-row" key={key}>
                    <span><strong>{label}</strong><small>{description}</small></span>
                    <input type="checkbox" checked={preferences[key]} onChange={(event) => updatePreference(key, event.target.checked)} />
                  </label>
                ))}
              </div>
            </section>

            <section className="panel settings-section">
              <h2>Language</h2>
              <p className="settings-description">Save your preferred language for your learning account.</p>
              <label className="single-setting-control">Preferred language
                <select value={preferences.language} onChange={(event) => updatePreference("language", event.target.value)}>
                  <option value="en">English</option><option value="sw">Kiswahili</option>
                </select>
              </label>
            </section>

            <section className="panel settings-section">
              <h2>Accessibility</h2>
              <p className="settings-description">Adjust text size, contrast, and reading comfort.</p>
              <div className="settings-control-grid">
                <label>Font size
                  <select value={preferences.font_size} onChange={(event) => updatePreference("font_size", event.target.value)}>
                    <option value="small">Small</option><option value="medium">Medium</option><option value="large">Large</option>
                  </select>
                </label>
                <label>Reading preference
                  <select value={preferences.reading_preference} onChange={(event) => updatePreference("reading_preference", event.target.value)}>
                    <option value="standard">Standard</option><option value="spacious">Comfortable spacing</option><option value="dyslexia_friendly">Dyslexia-friendly font</option>
                  </select>
                </label>
              </div>
              <label className="settings-toggle-row contrast-toggle">
                <span><strong>High contrast</strong><small>Increase text and border contrast across the dashboard.</small></span>
                <input type="checkbox" checked={preferences.high_contrast} onChange={(event) => updatePreference("high_contrast", event.target.checked)} />
              </label>
            </section>

            <section className="panel settings-section">
              <h2>Learning preferences</h2>
              <p className="settings-description">Set a personal goal and choose when you prefer to study.</p>
              <div className="settings-control-grid">
                <label>Daily study goal (minutes)
                  <input type="number" min="15" max="600" step="15" value={preferences.study_goal_minutes} onChange={(event) => updatePreference("study_goal_minutes", Number(event.target.value))} />
                </label>
                <label>Preferred study time
                  <select value={preferences.preferred_study_time} onChange={(event) => updatePreference("preferred_study_time", event.target.value)}>
                    <option value="morning">Morning</option><option value="afternoon">Afternoon</option><option value="evening">Evening</option><option value="flexible">Flexible</option>
                  </select>
                </label>
              </div>
              <label className="settings-toggle-row contrast-toggle">
                <span><strong>Revision reminders</strong><small>Keep revision prompts enabled for your learning plan.</small></span>
                <input type="checkbox" checked={preferences.revision_reminders} onChange={(event) => updatePreference("revision_reminders", event.target.checked)} />
              </label>
            </section>

            {success && <p className="form-success" role="status">{success}</p>}
            <button className="primary-button settings-save-button" disabled={saving}>{saving ? "Saving settings..." : "Save settings"}</button>
          </form>
          <section className="panel settings-section settings-security">
            <h2>Privacy and security</h2>
            <p className="settings-description">Manage your password and review the currently signed-in browser.</p>
            <div className="tools-two-column account-security-grid">
              <PasswordChangeForm token={token} />
              <SessionSecurityPanel token={token} onSignOut={onSignOut} />
            </div>
          </section>
        </>
      )}
    </div>
  );
}

export default function StudentTools({
  view,
  token,
  units,
  userId,
  user,
  onSignOut,
  onProfileChange,
}) {
  if (view === "Progress") {
    return <ProgressPage token={token} userId={userId} />;
  }
  if (view === "Flashcards") {
    return <FlashcardsPage token={token} units={units} />;
  }
  if (view === "Study Planner") {
    return <PlannerPage token={token} />;
  }
  if (view === "Bookmarks") {
    return <BookmarksPage token={token} />;
  }
  if (view === "About") {
    return <AboutPage />;
  }
  if (view === "Contact") {
    return <ContactPage token={token} />;
  }
  if (view === "Resources") {
    return <ResourcesPage />;
  }
  if (view === "My Profile") {
    return (
      <MyProfilePage
        token={token}
        user={user}
        onSignOut={onSignOut}
        onProfileChange={onProfileChange}
      />
    );
  }
  if (view === "Settings") {
    return (
      <SettingsPage
        token={token}
        onSignOut={onSignOut}
        onProfileChange={onProfileChange}
      />
    );
  }
  return null;
}
