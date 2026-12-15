import {
  HiCheckCircle,
  HiExclamationTriangle,
  HiOutlineClock,
  HiOutlineCpuChip,
} from 'react-icons/hi2';
import { formatBytes } from './PdfUploadCard';

const PIPELINE_STAGES = [
  'Uploading',
  'Extracting text',
  'Creating chunks',
  'Generating embeddings',
  'Storing in vector database',
  'Processing completed',
];

export default function ProcessingStatusCard({
  status,
  progress,
  documentInfo,
  errorMessage,
}) {
  const isError = status === 'Error';
  const isCompleted = status === 'Processing completed';
  const isWaiting = status === 'Waiting for upload';
  const currentStageIdx = PIPELINE_STAGES.indexOf(status);

  return (
    <section className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <span className="inline-flex items-center rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-semibold text-blue-700">
            Step 2 · RAG Indexing Pipeline
          </span>
          <h2 className="mt-2 text-xl font-bold text-slate-900">Document Processing Status</h2>
        </div>

        <span
          className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${
            isCompleted
              ? 'bg-emerald-100 text-emerald-800'
              : isError
              ? 'bg-red-100 text-red-800'
              : isWaiting
              ? 'bg-slate-100 text-slate-600'
              : 'bg-violet-100 text-violet-800'
          }`}
        >
          {isCompleted ? (
            <HiCheckCircle className="h-4 w-4 text-emerald-600" />
          ) : isError ? (
            <HiExclamationTriangle className="h-4 w-4 text-red-600" />
          ) : isWaiting ? (
            <HiOutlineClock className="h-4 w-4 text-slate-500" />
          ) : (
            <HiOutlineCpuChip className="h-4 w-4 animate-pulse text-violet-600" />
          )}
          <span>{status}</span>
        </span>
      </div>

      {/* Progress Bar */}
      <div className="mb-5">
        <div className="mb-1.5 flex items-center justify-between text-xs font-medium text-slate-600">
          <span>Pipeline Progress</span>
          <span>{isError ? 'Failed' : `${progress}%`}</span>
        </div>
        <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
          <div
            className={`h-full rounded-full transition-all duration-500 ${
              isError
                ? 'bg-red-500'
                : isCompleted
                ? 'bg-gradient-to-r from-emerald-500 to-teal-500'
                : 'bg-gradient-to-r from-violet-600 to-blue-600'
            }`}
            style={{ width: `${isError ? 100 : progress}%` }}
          />
        </div>
      </div>

      {/* Stage Checklist */}
      <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
        {PIPELINE_STAGES.map((stage, idx) => {
          const done = isCompleted || (currentStageIdx > idx && !isError);
          const active = status === stage && !isCompleted && !isError;
          return (
            <div
              key={stage}
              className={`rounded-xl border px-3 py-2.5 text-xs transition-all ${
                done
                  ? 'border-emerald-200 bg-emerald-50/70 text-emerald-800'
                  : active
                  ? 'border-violet-300 bg-violet-50 font-semibold text-violet-800 shadow-sm'
                  : 'border-slate-200 bg-slate-50/60 text-slate-500'
              }`}
            >
              <div className="flex items-center gap-1.5">
                <span
                  className={`inline-block h-2 w-2 shrink-0 rounded-full ${
                    done
                      ? 'bg-emerald-500'
                      : active
                      ? 'animate-ping bg-violet-600'
                      : 'bg-slate-300'
                  }`}
                />
                <span className="truncate">{stage}</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Document Info */}
      {documentInfo && (
        <div className="mt-5 grid grid-cols-2 gap-3 rounded-xl border border-slate-200 bg-slate-50/70 p-4 sm:grid-cols-4">
          <div>
            <p className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
              File Name
            </p>
            <p className="mt-0.5 truncate text-sm font-semibold text-slate-800" title={documentInfo.filename}>
              {documentInfo.filename}
            </p>
          </div>
          <div>
            <p className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
              File Size
            </p>
            <p className="mt-0.5 text-sm font-semibold text-slate-800">
              {formatBytes(documentInfo.file_size)}
            </p>
          </div>
          <div>
            <p className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
              Pages / Words
            </p>
            <p className="mt-0.5 text-sm font-semibold text-slate-800">
              {documentInfo.page_count ?? '—'} pages · {documentInfo.word_count ?? '—'} words
            </p>
          </div>
          <div>
            <p className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
              Vector Chunks
            </p>
            <p className="mt-0.5 text-sm font-semibold text-slate-800">
              {documentInfo.chunk_count ?? '—'} chunks
            </p>
          </div>
        </div>
      )}

      {/* Notifications */}
      {isCompleted && (
        <div className="mt-4 flex items-center gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          <HiCheckCircle className="h-5 w-5 shrink-0 text-emerald-600" />
          <span>
            Document processed and stored in ChromaDB! You can now generate your 5-question RAG quiz below.
          </span>
        </div>
      )}

      {isError && errorMessage && (
        <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          <HiExclamationTriangle className="mt-0.5 h-5 w-5 shrink-0 text-red-600" />
          <div>
            <p className="font-semibold">Document Processing Error</p>
            <p className="mt-0.5 text-red-700">{errorMessage}</p>
          </div>
        </div>
      )}
    </section>
  );
}
