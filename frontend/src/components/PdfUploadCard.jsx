import { useRef, useState } from 'react';
import {
  HiOutlineCloudArrowUp,
  HiOutlineDocumentText,
  HiOutlineXMark,
  HiOutlineArrowUpTray,
} from 'react-icons/hi2';

const MAX_FILE_SIZE_MB = 20;
const MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024;

export function formatBytes(bytes) {
  if (!bytes && bytes !== 0) return '—';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function PdfUploadCard({
  selectedFile,
  onSelectFile,
  onUpload,
  isUploading,
  isProcessing,
  validationError,
  setValidationError,
}) {
  const inputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);

  const handleCandidateFile = (file) => {
    if (!file) return;
    setValidationError('');

    const isPdfExtension = file.name.toLowerCase().endsWith('.pdf');
    const isPdfMime = !file.type || file.type === 'application/pdf';
    if (!isPdfExtension || !isPdfMime) {
      setValidationError('Unsupported file format. Please select a valid PDF (.pdf) file.');
      return;
    }

    if (file.size === 0) {
      setValidationError('The selected PDF file is empty (0 bytes).');
      return;
    }

    if (file.size > MAX_FILE_SIZE_BYTES) {
      setValidationError(`File size exceeds ${MAX_FILE_SIZE_MB} MB limit.`);
      return;
    }

    onSelectFile(file);
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setIsDragging(false);
    if (isUploading || isProcessing) return;
    const droppedFile = event.dataTransfer.files?.[0];
    handleCandidateFile(droppedFile);
  };

  const busy = isUploading || isProcessing;

  return (
    <section className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm">
      <div className="mb-4 flex items-start justify-between gap-4">
        <div>
          <span className="inline-flex items-center rounded-full bg-violet-50 px-2.5 py-0.5 text-xs font-semibold text-violet-700">
            Step 1 · Document Ingestion
          </span>
          <h2 className="mt-2 text-xl font-bold text-slate-900">Upload PDF Document</h2>
          <p className="mt-1 text-sm text-slate-600">
            Upload your study material, lecture notes, or research paper to index it into the local ChromaDB vector store.
          </p>
        </div>
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          if (!busy) setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        onClick={() => !busy && inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if ((e.key === 'Enter' || e.key === ' ') && !busy) {
            inputRef.current?.click();
          }
        }}
        className={`group relative flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition-all ${
          busy
            ? 'cursor-not-allowed border-slate-200 bg-slate-50 opacity-70'
            : isDragging
            ? 'border-violet-500 bg-violet-50/70'
            : 'border-slate-300 bg-slate-50/60 hover:border-violet-400 hover:bg-violet-50/30'
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,application/pdf"
          className="hidden"
          disabled={busy}
          onChange={(e) => {
            handleCandidateFile(e.target.files?.[0]);
            e.target.value = '';
          }}
        />

        <div className="mb-3 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-violet-100 to-blue-100 text-violet-600 transition-transform group-hover:scale-105">
          <HiOutlineCloudArrowUp className="h-7 w-7" />
        </div>

        <p className="text-sm font-semibold text-slate-800">
          Drag and drop your PDF here, or{' '}
          <span className="text-violet-600 underline decoration-violet-300 underline-offset-2">
            browse files
          </span>
        </p>
        <p className="mt-1.5 text-xs text-slate-500">
          Supported format: <span className="font-medium text-slate-700">PDF (.pdf)</span> · Max size:{' '}
          <span className="font-medium text-slate-700">{MAX_FILE_SIZE_MB} MB</span> · Text-based PDFs
        </p>
      </div>

      {validationError && (
        <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {validationError}
        </div>
      )}

      {selectedFile && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3">
          <div className="flex min-w-0 items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-blue-100 text-blue-600">
              <HiOutlineDocumentText className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-slate-900">
                {selectedFile.name}
              </p>
              <p className="text-xs text-slate-500">{formatBytes(selectedFile.size)}</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {!busy && (
              <button
                type="button"
                onClick={() => {
                  onSelectFile(null);
                  setValidationError('');
                }}
                className="rounded-lg p-2 text-slate-400 transition-colors hover:bg-slate-200/70 hover:text-slate-700"
                title="Remove selected file"
              >
                <HiOutlineXMark className="h-4 w-4" />
              </button>
            )}
            <button
              type="button"
              onClick={onUpload}
              disabled={busy}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition-all hover:from-violet-700 hover:to-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              <HiOutlineArrowUpTray className="h-4 w-4" />
              <span>{isUploading ? 'Uploading...' : isProcessing ? 'Processing...' : 'Upload & Process PDF'}</span>
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
