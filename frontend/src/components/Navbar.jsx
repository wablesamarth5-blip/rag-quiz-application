import { HiOutlineSparkles, HiCheckCircle, HiExclamationCircle } from 'react-icons/hi2';

const STEPS = [
  { key: 'upload', label: '1. Upload PDF' },
  { key: 'process', label: '2. Vectorize' },
  { key: 'quiz', label: '3. Attempt Quiz' },
  { key: 'results', label: '4. Results' },
];

export default function Navbar({ activeStep, health, onReset }) {
  const isHealthy = health?.status === 'healthy';

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
        <button
          type="button"
          onClick={onReset}
          className="flex items-center gap-3 text-left transition-opacity hover:opacity-90"
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-violet-600 to-blue-600 text-white shadow-md shadow-violet-200">
            <HiOutlineSparkles className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-slate-900">
              RAG Quiz Generator
            </h1>
            <p className="text-xs text-slate-500">
              PDF-Grounded AI Assessment Studio
            </p>
          </div>
        </button>

        <nav className="hidden items-center gap-1.5 rounded-full bg-slate-100 p-1 md:flex">
          {STEPS.map((step) => {
            const isActive = activeStep === step.key;
            return (
              <span
                key={step.key}
                className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition-all ${
                  isActive
                    ? 'bg-white text-violet-700 shadow-sm'
                    : 'text-slate-500'
                }`}
              >
                {step.label}
              </span>
            );
          })}
        </nav>

        <div className="flex items-center gap-2">
          <div
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium ${
              isHealthy
                ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                : 'border-amber-200 bg-amber-50 text-amber-700'
            }`}
            title={
              health
                ? `ChromaDB: ${health.vector_db_status} | Gemini configured: ${
                    health.gemini_configured ? 'Yes' : 'No'
                  }`
                : 'Checking backend health...'
            }
          >
            {isHealthy ? (
              <HiCheckCircle className="h-3.5 w-3.5 text-emerald-600" />
            ) : (
              <HiExclamationCircle className="h-3.5 w-3.5 text-amber-600" />
            )}
            <span>
              {health
                ? isHealthy
                  ? health.gemini_configured
                    ? 'AI & Vector DB Ready'
                    : 'Vector DB Ready (Set Gemini Key)'
                  : 'Backend Degraded'
                : 'Connecting...'}
            </span>
          </div>
        </div>
      </div>
    </header>
  );
}
