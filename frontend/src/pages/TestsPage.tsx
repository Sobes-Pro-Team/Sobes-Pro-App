import { useEffect, useState } from "react";
import { getMyRating, type MyRating } from "../api/ratings";
import {
  answerTest,
  finishTest,
  getTestLanguages,
  startTest,
  type TestAnswer,
  type TestAttempt,
  type TestLanguage,
  type TestResult,
} from "../api/tests";
import { AnswerSheet } from "../features/tests/AnswerSheet";
import { LeagueBadge } from "../features/tests/LeagueBadge";
import { PointsPill } from "../features/tests/PointsPill";
import { RatingChips } from "../features/tests/RatingChips";
import { ResultPointsCard } from "../features/tests/ResultPointsCard";

type Screen = "start" | "quiz" | "result" | "review";

export function TestsPage() {
  const [languages, setLanguages] = useState<TestLanguage[]>([]);
  const [selectedLanguage, setSelectedLanguage] = useState<string>("python");
  const [rating, setRating] = useState<MyRating | null>(null);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [checking, setChecking] = useState(false);
  const [screen, setScreen] = useState<Screen>("start");
  const [error, setError] = useState("");

  const [attempt, setAttempt] = useState<TestAttempt | null>(null);
  const [attemptPoints, setAttemptPoints] = useState(0);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedOption, setSelectedOption] = useState<number | null>(null);
  const [answer, setAnswer] = useState<TestAnswer | null>(null);
  const [result, setResult] = useState<TestResult | null>(null);

  const currentQuestion = attempt?.questions[currentIndex];
  const isChecked = answer !== null;
  const isLastQuestion = attempt
    ? currentIndex + 1 === attempt.questions.length
    : false;
  const languageTitle =
    languages.find((language) => language.slug === selectedLanguage)?.title ??
    selectedLanguage;
  const wrongQuestions = result?.wrong_questions ?? [];
  const dailyGoal = rating?.daily_goal ?? 10;
  const testsToday = Math.min(rating?.tests_today ?? 0, dailyGoal);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const [languageData, ratingData] = await Promise.all([
          getTestLanguages(),
          getMyRating().catch(() => null),
        ]);
        if (cancelled) return;
        setLanguages(languageData);
        setRating(ratingData);
        if (languageData.length) {
          setSelectedLanguage(languageData[0].slug);
        }
      } catch (loadError) {
        if (cancelled) return;
        setError(
          loadError instanceof Error
            ? loadError.message
            : "Не удалось загрузить тесты",
        );
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  async function refreshSummary() {
    try {
      const [ratingData, languageData] = await Promise.all([
        getMyRating(),
        getTestLanguages(),
      ]);
      setRating(ratingData);
      setLanguages(languageData);
    } catch {
      // the result screen still works with the data it already has
    }
  }

  async function handleStart() {
    if (starting) return;
    setStarting(true);
    setError("");
    try {
      const nextAttempt = await startTest(selectedLanguage);
      setAttempt(nextAttempt);
      setAttemptPoints(0);
      setCurrentIndex(0);
      setSelectedOption(null);
      setAnswer(null);
      setResult(null);
      setScreen("quiz");
    } catch (startError) {
      setError(
        startError instanceof Error ? startError.message : "Не удалось начать тест",
      );
    } finally {
      setStarting(false);
    }
  }

  async function handleCheck() {
    if (selectedOption === null || !attempt || !currentQuestion || checking) {
      return;
    }
    setChecking(true);
    setError("");
    try {
      const nextAnswer = await answerTest(
        attempt.attempt_id,
        currentQuestion.id,
        selectedOption,
      );
      setAnswer(nextAnswer);
      setAttemptPoints(nextAnswer.attempt_points);
    } catch (checkError) {
      setError(
        checkError instanceof Error
          ? checkError.message
          : "Не удалось проверить ответ",
      );
    } finally {
      setChecking(false);
    }
  }

  async function handleNext() {
    if (!attempt || checking) return;

    if (isLastQuestion) {
      setChecking(true);
      setError("");
      try {
        const nextResult = await finishTest(attempt.attempt_id);
        setResult(nextResult);
        setScreen("result");
        void refreshSummary();
      } catch (finishError) {
        setError(
          finishError instanceof Error
            ? finishError.message
            : "Не удалось завершить тест",
        );
      } finally {
        setChecking(false);
      }
      return;
    }

    setCurrentIndex((prev) => prev + 1);
    setSelectedOption(null);
    setAnswer(null);
  }

  return (
    <div className="min-h-full bg-white">
      <div className="mx-auto grid w-full max-w-xl gap-4 px-4 pt-3 pb-4">
        {error ? <p className="m-0 text-sm text-danger">{error}</p> : null}

      {screen === "start" && (
        <div className="grid gap-4">
          <RatingChips rating={rating} />

          <div className="grid min-h-[520px] content-between gap-6 rounded-3xl bg-[#70BFA1] p-5 text-white shadow-lg sm:min-h-[560px] sm:p-6">
            <div className="grid gap-4">
              <div className="grid gap-1">
                <span className="text-xs font-medium tracking-wide opacity-80">
                  Development · Junior
                </span>
                <h2 className="m-0 text-3xl font-extrabold tracking-tight">
                  Тест дня
                </h2>
                <p className="m-0 text-sm opacity-90">
                  10 вопросов · около 3 минут · до +30 баллов
                </p>
              </div>

              <div className="grid gap-1.5">
                <div className="flex justify-between text-xs font-medium opacity-90">
                  <span>Цель на день</span>
                  <span>
                    {testsToday} / {dailyGoal}
                  </span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-white/40">
                  <div
                    className="h-full rounded-full bg-white transition-all duration-500 ease-out"
                    style={{
                      width: `${Math.min((testsToday / dailyGoal) * 100, 100)}%`,
                    }}
                  />
                </div>
              </div>

              <section className="grid gap-3 pt-1">
                <span className="text-sm font-semibold opacity-90">
                  Выбери язык
                </span>
                <div className="grid max-h-[clamp(160px,28dvh,300px)] gap-2.5 overflow-y-auto overscroll-contain pr-1">
                  {languages.map((lang) => {
                    const active = selectedLanguage === lang.slug;
                    const subtitle = lang.attempts_count
                      ? `Лучший: ${lang.best_correct}/${lang.best_total}`
                      : "Новый";
                    return (
                      <button
                        key={lang.slug}
                        type="button"
                        className={`flex w-full cursor-pointer items-center justify-between rounded-2xl border-0 p-4 text-left shadow-sm transition-all ${
                          active
                            ? "bg-white font-semibold text-ink"
                            : "bg-[#86C8AF] text-white hover:bg-[#7CC0A6]"
                        }`}
                        onClick={() => setSelectedLanguage(lang.slug)}>
                        <div className="flex items-center gap-3">
                          <span className="text-xl">{lang.icon}</span>
                          <div>
                            <div className="text-base font-bold">{lang.title}</div>
                            <div
                              className={`text-xs ${
                                active ? "text-muted" : "text-white/75"
                              }`}>
                              {subtitle}
                            </div>
                          </div>
                        </div>
                        <span
                          className={`flex h-5 w-5 items-center justify-center rounded-full border-2 ${
                            active ? "border-ink bg-ink" : "border-white/70"
                          }`}>
                          {active ? (
                            <span className="h-2 w-2 rounded-full bg-white" />
                          ) : null}
                        </span>
                      </button>
                    );
                  })}
                  {!languages.length && !loading ? (
                    <p className="m-0 text-sm opacity-90">
                      Тесты пока не загружены.
                    </p>
                  ) : null}
                </div>
              </section>
            </div>

            <button
              type="button"
              className="w-full cursor-pointer rounded-full border-0 bg-white py-4 text-base font-bold text-ink shadow-md transition-all hover:bg-[#F4FBF8] disabled:cursor-not-allowed disabled:opacity-50"
              onClick={() => void handleStart()}
              disabled={loading || starting || !languages.length}>
              {starting ? "Загружаю тест…" : `Начать тест · ${languageTitle}`}
            </button>
          </div>
        </div>
      )}

      {screen === "quiz" && currentQuestion && attempt && (
        <div className="relative flex min-h-[560px] flex-col rounded-3xl bg-white p-6 text-ink shadow-md">
          <div>
            <div className="mb-5 flex items-center gap-3">
              <button
                type="button"
                aria-label="Закрыть тест"
                className="cursor-pointer border-0 bg-transparent p-0 text-xl font-bold text-ink/60 transition-colors hover:text-ink"
                onClick={() => setScreen("start")}>
                ✕
              </button>

              <div className="h-2 flex-1 overflow-hidden rounded-full bg-[#EDE9E2]">
                <div
                  className="h-full rounded-full bg-[#70BFA1] transition-all duration-300"
                  style={{
                    width: `${((currentIndex + 1) / attempt.questions.length) * 100}%`,
                  }}
                />
              </div>

              <PointsPill points={attemptPoints} />
            </div>

            <div className="mb-1 text-xs font-medium text-muted">
              Вопрос {currentIndex + 1} из {attempt.questions.length} ·{" "}
              {languageTitle}
            </div>

            <h3 className="m-0 mb-6 text-xl font-bold text-ink">
              {currentQuestion.question}
            </h3>

            <div className="grid gap-3">
              {currentQuestion.options.map((option, index) => {
                const isSelected = selectedOption === index;
                const isCorrectOption =
                  isChecked && answer?.correct_index === index;
                const isWrongSelection =
                  isChecked && isSelected && !answer?.is_correct;

                let itemStyle =
                  "border-[#E3DFD6] bg-white text-ink";
                if (!isChecked && isSelected) {
                  itemStyle =
                    "border-[#1B7F61] bg-[#F7FCFA] font-semibold text-ink";
                } else if (isCorrectOption) {
                  itemStyle =
                    "border-[#1B7F61] bg-[#EAF6F1] font-semibold text-[#145C46]";
                } else if (isWrongSelection) {
                  itemStyle =
                    "border-[#E8A07A] bg-[#FFF0E6] font-semibold text-[#8A4B2A]";
                } else if (isChecked) {
                  itemStyle = "border-[#E3DFD6] bg-white text-muted";
                }

                return (
                  <button
                    key={index}
                    type="button"
                    disabled={isChecked}
                    onClick={() => setSelectedOption(index)}
                    className={`flex w-full cursor-pointer items-center gap-2 rounded-2xl border-2 px-4 py-4 text-left text-base transition-all disabled:cursor-default ${itemStyle}`}>
                    {isCorrectOption ? (
                      <span aria-hidden className="text-[#1B7F61]">
                        ✓
                      </span>
                    ) : null}
                    {isWrongSelection ? (
                      <span aria-hidden className="text-[#C2410C]">
                        ✕
                      </span>
                    ) : null}
                    <span>{option}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="mt-6">
            {!isChecked ? (
              <button
                type="button"
                className="w-full cursor-pointer rounded-2xl border-0 bg-[#1B7F61] py-4 font-bold text-white shadow-md transition-colors hover:bg-[#166A51] disabled:cursor-not-allowed disabled:opacity-50"
                disabled={selectedOption === null || checking}
                onClick={() => void handleCheck()}>
                {checking ? "Проверяю…" : "Проверить"}
              </button>
            ) : (
              <AnswerSheet
                isCorrect={answer?.is_correct ?? false}
                points={answer?.points ?? 0}
                correctStreak={answer?.correct_streak ?? 0}
                correctOption={answer?.correct_option ?? ""}
                isLastQuestion={isLastQuestion}
                busy={checking}
                onNext={() => void handleNext()}
              />
            )}
          </div>
        </div>
      )}

      {screen === "result" && result && (
        <div className="flex min-h-[560px] flex-col justify-between rounded-3xl bg-white p-6 text-center text-ink shadow-md">
          <div className="grid gap-3 pt-2">
            <span className="text-xs font-medium tracking-wide text-muted">
              {result.language_title} · Junior
            </span>

            <div className="text-6xl font-extrabold tracking-tight text-[#1B7F61]">
              {result.correct_count}
              <span>/{result.total}</span>
            </div>

            <h3 className="m-0 mb-1 text-xl font-bold text-ink">
              {result.correct_count / result.total >= 0.7
                ? "Отлично! Так держать 💪"
                : result.correct_count / result.total >= 0.5
                  ? "Хороший старт, есть что подтянуть"
                  : "Нужно ещё немного практики"}
            </h3>

            <ResultPointsCard
              pointsEarned={result.points_earned}
              breakdown={result.points_breakdown}
            />

            <LeagueBadge
              league={result.league}
              rank={result.league_rank}
              delta={result.rank_delta}
            />
          </div>

          <div className="grid gap-3 pb-2">
            {wrongQuestions.length > 0 ? (
              <button
                type="button"
                className="w-full cursor-pointer rounded-2xl border-0 bg-[#1B7F61] py-4 font-bold text-white shadow-md transition-colors hover:bg-[#166A51]"
                onClick={() => setScreen("review")}>
                Разобрать ошибки ({wrongQuestions.length})
              </button>
            ) : null}

            <button
              type="button"
              className="w-full cursor-pointer rounded-2xl border-2 border-ink bg-transparent py-4 font-bold text-ink transition-colors hover:bg-black/5"
              onClick={() => void handleStart()}>
              Пройти ещё раз
            </button>

            <button
              type="button"
              className="cursor-pointer border-0 bg-transparent pt-1 text-sm font-semibold text-[#1B7F61] transition-colors hover:text-[#145C46]"
              onClick={() => setScreen("start")}>
              На главную
            </button>

            <p className="m-0 text-xs text-muted">
              ⭐ Разбор ошибок с AI — в{" "}
              <strong className="text-[#1B7F61]">Pro</strong>. Сейчас бесплатно
            </p>
          </div>
        </div>
      )}

      {screen === "review" && result && (
        <div className="relative flex min-h-[560px] flex-col justify-between rounded-3xl bg-white p-6 text-ink shadow-md">
          <div className="grid gap-4">
            <div>
              <button
                type="button"
                className="mb-2 cursor-pointer border-0 bg-transparent p-0 text-sm font-medium text-muted transition-colors hover:text-ink"
                onClick={() => setScreen("result")}>
                ← К результату
              </button>
              <h2 className="m-0 text-xl font-bold text-ink">Разбор ошибок</h2>
              <p className="m-0 mt-1 text-sm text-muted">
                Анализ допущенных неточностей для закрепления материала.
              </p>
            </div>

            <div className="grid gap-4 pt-2">
              {wrongQuestions.map((question, index) => (
                <div
                  key={`${question.question}-${index}`}
                  className="grid gap-2 rounded-2xl border border-[#E5E2DC] bg-white p-4 shadow-sm">
                  <div className="mb-1 text-base font-bold text-ink">
                    {question.question}
                  </div>
                  <div className="flex items-center gap-2 rounded-xl bg-[#FFF0E6] px-3.5 py-2.5 text-sm font-medium text-[#8A4B2A]">
                    <span aria-hidden>✕</span> Твой ответ:{" "}
                    {question.options[question.selected_index]}
                  </div>
                  <div className="flex items-center gap-2 rounded-xl bg-[#D5EEE3] px-3.5 py-2.5 text-sm font-medium text-[#145C46]">
                    <span aria-hidden>✓</span> Верно:{" "}
                    {question.correct_option}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="pt-6">
            <button
              type="button"
              className="w-full cursor-pointer rounded-2xl border-2 border-ink bg-transparent py-4 font-bold text-ink transition-colors hover:bg-black/5"
              onClick={() => void handleStart()}>
              Пройти ещё раз
            </button>
          </div>
        </div>
      )}
      </div>
    </div>
  );
}
