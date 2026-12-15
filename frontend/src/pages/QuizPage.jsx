import { HiOutlineCheckCircle, HiOutlineDocumentText, HiOutlinePaperAirplane } from 'react-icons/hi2';

const OPTION_KEYS = ['A', 'B', 'C', 'D'];

export default function QuizPage({
  quiz,
  answers,
  onSelectAnswer,
  onSubmitQuiz,
  isSubmitting,
  submitError,
}) {
  const totalQuestions = quiz.questions.length;
  const answeredCount = quiz.questions.filter((q) => Boolean(answers[q.question_id])).length;
  const progressPercent = Math.round((answeredCount / totalQuestions) * 100);
  const allAnswered = answeredCount === totalQuestions;

  return (
    <div className="space-y-6">
      {/* Quiz Header & Progress Card */}
      <section className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-1.5 rounded-full bg-violet-50 px-3 py-1 text-xs font-semibold text-violet-700">
              <HiOutlineDocumentText className="h-3.5 w-3.5" />
              <span>{quiz.filename}</span>
            </div>
            <h2 className="mt-2 text-2xl font-bold text-slate-900">
              Knowledge Assessment Quiz
            </h2>
            <p className="mt-1 text-sm text-slate-600">
              Select one option for each of the {totalQuestions} questions below. You can review or change your answers before submitting.
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-right">
            <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Answered
            </p>
            <p className="mt-0.5 text-2xl font-extrabold text-violet-700">
              {answeredCount} <span className="text-base font-semibold text-slate-400">/ {totalQuestions}</span>
            </p>
          </div>
        </div>

        <div className="mt-5">
          <div className="mb-1.5 flex items-center justify-between text-xs font-medium text-slate-600">
            <span>Quiz Progress</span>
            <span>{progressPercent}% completed</span>
          </div>
          <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
            <div
              className="h-full rounded-full bg-gradient-to-r from-violet-600 to-blue-600 transition-all duration-300"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        </div>
      </section>

      {/* Questions List */}
      <div className="space-y-5">
        {quiz.questions.map((question) => {
          const selected = answers[question.question_id];

          return (
            <article
              key={question.question_id}
              className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm transition-shadow hover:shadow-md"
            >
              <div className="mb-4 flex items-start justify-between gap-3">
                <div className="flex items-start gap-3">
                  <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-violet-600 to-blue-600 text-sm font-bold text-white">
                    {question.question_number}
                  </span>
                  <div>
                    <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Question {question.question_number} of {totalQuestions}
                    </span>
                    <h3 className="mt-1 text-base font-semibold leading-snug text-slate-900 sm:text-lg">
                      {question.question}
                    </h3>
                  </div>
                </div>

                {selected && (
                  <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700">
                    <HiOutlineCheckCircle className="h-3.5 w-3.5" />
                    <span>Option {selected}</span>
                  </span>
                )}
              </div>

              <div className="mt-4 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                {OPTION_KEYS.map((optKey) => {
                  const isSelected = selected === optKey;
                  const inputId = `${question.question_id}_${optKey}`;
                  return (
                    <label
                      key={optKey}
                      htmlFor={inputId}
                      className={`flex cursor-pointer items-start gap-3 rounded-xl border p-3.5 transition-all ${
                        isSubmitting ? 'cursor-not-allowed opacity-75' : ''
                      } ${
                        isSelected
                          ? 'border-violet-500 bg-violet-50/70 ring-1 ring-violet-500'
                          : 'border-slate-200 bg-slate-50/40 hover:border-violet-300 hover:bg-slate-50'
                      }`}
                    >
                      <input
                        id={inputId}
                        type="radio"
                        name={question.question_id}
                        value={optKey}
                        checked={isSelected}
                        disabled={isSubmitting}
                        onChange={() => onSelectAnswer(question.question_id, optKey)}
                        className="mt-1 h-4 w-4 shrink-0 border-slate-300 text-violet-600 focus:ring-violet-500"
                      />
                      <span className="flex-1 text-sm text-slate-800">
                        <span className="mr-1.5 font-bold text-violet-700">{optKey}.</span>
                        {question.options[optKey]}
                      </span>
                    </label>
                  );
                })}
              </div>
            </article>
          );
        })}
      </div>

      {/* Submit Bar */}
      <section className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm">
        {submitError && (
          <div className="mb-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {submitError}
          </div>
        )}

        <div className="flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <p className="text-sm font-semibold text-slate-900">
              {allAnswered
                ? 'All 5 questions answered. Ready to submit!'
                : `Please answer all ${totalQuestions} questions (${totalQuestions - answeredCount} remaining).`}
            </p>
            <p className="text-xs text-slate-500">
              Your answers are evaluated securely on the backend against the stored answer key.
            </p>
          </div>

          <button
            type="button"
            onClick={onSubmitQuiz}
            disabled={!allAnswered || isSubmitting}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 px-6 py-3 text-sm font-semibold text-white shadow-md shadow-violet-200 transition-all hover:from-violet-700 hover:to-blue-700 disabled:cursor-not-allowed disabled:from-slate-300 disabled:to-slate-300 disabled:shadow-none sm:w-auto"
          >
            {isSubmitting ? (
              <>
                <span className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
                <span>Evaluating Answers...</span>
              </>
            ) : (
              <>
                <HiOutlinePaperAirplane className="h-4 w-4" />
                <span>Submit Quiz</span>
              </>
            )}
          </button>
        </div>
      </section>
    </div>
  );
}
