import { HiOutlineSparkles, HiOutlineBolt } from 'react-icons/hi2';

export default function QuizGenerationCard({
  canGenerate,
  isGenerating,
  generationError,
  onGenerate,
}) {
  return (
    <section className="rounded-2xl border border-slate-200/80 bg-gradient-to-br from-white via-white to-violet-50/50 p-6 shadow-sm">
      <div className="flex flex-col justify-between gap-5 md:flex-row md:items-center">
        <div className="max-w-2xl">
          <span className="inline-flex items-center rounded-full bg-violet-100 px-2.5 py-0.5 text-xs font-semibold text-violet-700">
            Step 3 · Gemini RAG Quiz Generation
          </span>
          <h2 className="mt-2 text-xl font-bold text-slate-900">
            Generate 5 Grounded Multiple-Choice Questions
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Our RAG pipeline generates semantic queries, retrieves the most relevant chunks from ChromaDB, and asks Google Gemini to craft 5 verified MCQs strictly from your PDF.
          </p>
        </div>

        <button
          type="button"
          onClick={onGenerate}
          disabled={!canGenerate || isGenerating}
          className="inline-flex shrink-0 items-center justify-center gap-2.5 rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 px-6 py-3.5 text-sm font-semibold text-white shadow-md shadow-violet-200 transition-all hover:from-violet-700 hover:to-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300 disabled:from-slate-300 disabled:to-slate-300 disabled:shadow-none"
        >
          {isGenerating ? (
            <>
              <span className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
              <span>Generating Quiz...</span>
            </>
          ) : (
            <>
              <HiOutlineSparkles className="h-5 w-5" />
              <span>Generate Quiz</span>
            </>
          )}
        </button>
      </div>

      {!canGenerate && !isGenerating && (
        <p className="mt-4 text-xs font-medium text-slate-500">
          Upload and complete PDF processing above to unlock quiz generation.
        </p>
      )}

      {isGenerating && (
        <div className="mt-5 flex items-center gap-3 rounded-xl border border-violet-200 bg-violet-50/80 px-4 py-3 text-sm text-violet-900">
          <HiOutlineBolt className="h-5 w-5 shrink-0 animate-pulse text-violet-600" />
          <div>
            <p className="font-semibold">AI Generation in Progress</p>
            <p className="text-xs text-violet-700">
              Planning retrieval queries → Searching ChromaDB vector embeddings → Generating & validating 5 MCQs with Gemini...
            </p>
          </div>
        </div>
      )}

      {generationError && (
        <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {generationError}
        </div>
      )}
    </section>
  );
}
