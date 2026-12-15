import {
  HiCheckCircle,
  HiXCircle,
  HiOutlineArrowPath,
  HiOutlineDocumentPlus,
  HiOutlineBookOpen,
  HiOutlineTrophy,
} from 'react-icons/hi2';

const OPTION_KEYS = ['A', 'B', 'C', 'D'];

export default function ResultsPage({
  results,
  onRetakeQuiz,
  onUploadNew,
  isRetaking,
  retakeError,
}) {
  const passed = results.score_percentage >= 60;

  return (
    <div className="space-y-6">
      {/* Score Summary Card */}
      <section className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm">
        <div
          className={`px-6 py-7 text-white sm:px-8 ${
            passed
              ? 'bg-gradient-to-r from-violet-600 via-indigo-600 to-blue-600'
              : 'bg-gradient-to-r from-slate-800 via-indigo-900 to-violet-900'
          }`}
        >
          <div className="flex flex-col justify-between gap-6 md:flex-row md:items-center">
            <div>
              <div className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold backdrop-blur-sm">
                <HiOutlineTrophy className="h-4 w-4 text-amber-300" />
                <span>Quiz Evaluation Completed · {results.filename}</span>
              </div>
              <h2 className="mt-3 text-2xl font-extrabold sm:text-3xl">
                {results.score_percentage >= 80
                  ? 'Excellent Mastery!'
                  : results.score_percentage >= 60
                  ? 'Good Job!'
                  : 'Keep Reviewing the Document'}
              </h2>
              <p className="mt-1 text-sm text-indigo-100">
                Review each question below with the verified answer key, explanation, and source reference.
              </p>
            </div>

            <div className="flex items-center gap-5 rounded-2xl bg-white/15 px-6 py-4 backdrop-blur-sm">
              <div className="text-center">
                <p className="text-xs font-medium uppercase tracking-wider text-indigo-100">
                  Final Score
                </p>
                <p className="mt-0.5 text-3xl font-extrabold">{results.score_display}</p>
              </div>
              <div className="h-10 w-px bg-white/25" />
              <div className="text-center">
                <p className="text-xs font-medium uppercase tracking-wider text-indigo-100">
                  Percentage
                </p>
                <p className="mt-0.5 text-3xl font-extrabold">{results.score_percentage}%</p>
              </div>
            </div>
          </div>
        </div>

        {/* Metrics & Actions */}
        <div className="flex flex-col justify-between gap-4 p-6 sm:flex-row sm:items-center">
          <div className="grid grid-cols-3 gap-3 sm:gap-4">
            <div className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-center">
              <p className="text-xs font-medium text-slate-500">Total Questions</p>
              <p className="mt-0.5 text-lg font-bold text-slate-900">{results.total_questions}</p>
            </div>
            <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-center">
              <p className="text-xs font-medium text-emerald-700">Correct</p>
              <p className="mt-0.5 text-lg font-bold text-emerald-800">{results.correct_answers}</p>
            </div>
            <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-center">
              <p className="text-xs font-medium text-red-700">Incorrect</p>
              <p className="mt-0.5 text-lg font-bold text-red-800">{results.incorrect_answers}</p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={onRetakeQuiz}
              disabled={isRetaking}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition-all hover:from-violet-700 hover:to-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isRetaking ? (
                <>
                  <span className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
                  <span>Generating New Quiz...</span>
                </>
              ) : (
                <>
                  <HiOutlineArrowPath className="h-4 w-4" />
                  <span>Retake Quiz</span>
                </>
              )}
            </button>

            <button
              type="button"
              onClick={onUploadNew}
              disabled={isRetaking}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 transition-colors hover:bg-slate-50 disabled:opacity-60"
            >
              <HiOutlineDocumentPlus className="h-4 w-4" />
              <span>Upload New PDF</span>
            </button>
          </div>
        </div>

        {retakeError && (
          <div className="mx-6 mb-6 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {retakeError}
          </div>
        )}
      </section>

      {/* Question-by-Question Evaluation */}
      <div className="space-y-4">
        <h3 className="text-lg font-bold text-slate-900">
          Detailed Question-Wise Evaluation
        </h3>

        {results.evaluations.map((item) => {
          return (
            <article
              key={item.question_id}
              className={`rounded-2xl border bg-white p-6 shadow-sm ${
                item.is_correct ? 'border-emerald-200' : 'border-red-200'
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex items-start gap-3">
                  <span
                    className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-sm font-bold text-white ${
                      item.is_correct ? 'bg-emerald-600' : 'bg-red-600'
                    }`}
                  >
                    {item.question_number}
                  </span>
                  <h4 className="text-base font-semibold text-slate-900 sm:text-lg">
                    {item.question}
                  </h4>
                </div>

                <span
                  className={`inline-flex shrink-0 items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${
                    item.is_correct
                      ? 'bg-emerald-100 text-emerald-800'
                      : 'bg-red-100 text-red-800'
                  }`}
                >
                  {item.is_correct ? (
                    <>
                      <HiCheckCircle className="h-4 w-4 text-emerald-600" />
                      <span>Correct</span>
                    </>
                  ) : (
                    <>
                      <HiXCircle className="h-4 w-4 text-red-600" />
                      <span>Incorrect</span>
                    </>
                  )}
                </span>
              </div>

              <div className="mt-4 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                {OPTION_KEYS.map((optKey) => {
                  const isCorrectOption = item.correct_answer === optKey;
                  const isUserSelected = item.selected_answer === optKey;
                  const isWrongSelection = isUserSelected && !item.is_correct;

                  let cardStyle = 'border-slate-200 bg-slate-50/50 text-slate-700';
                  if (isCorrectOption) {
                    cardStyle = 'border-emerald-400 bg-emerald-50 text-emerald-950 ring-1 ring-emerald-400';
                  } else if (isWrongSelection) {
                    cardStyle = 'border-red-400 bg-red-50 text-red-950 ring-1 ring-red-400';
                  }

                  return (
                    <div
                      key={optKey}
                      className={`flex items-start justify-between gap-2 rounded-xl border p-3.5 text-sm ${cardStyle}`}
                    >
                      <div>
                        <span className="mr-1.5 font-bold">{optKey}.</span>
                        <span>{item.options[optKey]}</span>
                      </div>

                      {isCorrectOption && (
                        <span className="shrink-0 rounded-full bg-emerald-600 px-2 py-0.5 text-[10px] font-bold uppercase text-white">
                          Correct Answer
                        </span>
                      )}
                      {isWrongSelection && (
                        <span className="shrink-0 rounded-full bg-red-600 px-2 py-0.5 text-[10px] font-bold uppercase text-white">
                          Your Answer
                        </span>
                      )}
                    </div>
                  );
                })}
              </div>

              {/* Explanation & Source Reference */}
              <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50/80 p-4 text-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-semibold text-slate-800">Explanation</p>
                  {item.reference && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-medium text-blue-700">
                      <HiOutlineBookOpen className="h-3.5 w-3.5" />
                      <span>Source: {item.reference}</span>
                    </span>
                  )}
                </div>
                <p className="mt-1 leading-relaxed text-slate-700">{item.explanation}</p>
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}
