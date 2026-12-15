import PdfUploadCard from '../components/PdfUploadCard';
import ProcessingStatusCard from '../components/ProcessingStatusCard';
import QuizGenerationCard from '../components/QuizGenerationCard';
import { HiOutlineDocumentMagnifyingGlass, HiOutlineCpuChip, HiOutlineCheckBadge } from 'react-icons/hi2';

export default function HomePage({
  selectedFile,
  onSelectFile,
  onUpload,
  isUploading,
  isProcessing,
  validationError,
  setValidationError,
  processingStatus,
  processingProgress,
  documentInfo,
  processingError,
  canGenerateQuiz,
  isGeneratingQuiz,
  generationError,
  onGenerateQuiz,
}) {
  return (
    <div className="space-y-6">
      {/* Hero Banner */}
      <section className="rounded-2xl border border-violet-100 bg-gradient-to-r from-violet-600 via-indigo-600 to-blue-600 p-6 text-white shadow-md sm:p-8">
        <div className="max-w-3xl">
          <span className="inline-flex items-center rounded-full bg-white/15 px-3 py-1 text-xs font-semibold tracking-wide text-violet-50 backdrop-blur-sm">
            Retrieval-Augmented Generation · ChromaDB + Gemini
          </span>
          <h2 className="mt-3 text-2xl font-extrabold tracking-tight sm:text-3xl">
            Turn Any PDF Into a Grounded 5-Question Quiz
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-violet-100 sm:text-base">
            Upload a PDF document to extract text, index semantic vector embeddings locally in ChromaDB, and generate 5 accurate multiple-choice questions strictly grounded in your document.
          </p>
        </div>

        <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-3">
          <div className="flex items-center gap-3 rounded-xl bg-white/10 px-4 py-3 backdrop-blur-sm">
            <HiOutlineDocumentMagnifyingGlass className="h-5 w-5 shrink-0 text-violet-200" />
            <div className="text-xs">
              <p className="font-semibold text-white">Local Vector Store</p>
              <p className="text-violet-100">Sentence Transformers + ChromaDB</p>
            </div>
          </div>
          <div className="flex items-center gap-3 rounded-xl bg-white/10 px-4 py-3 backdrop-blur-sm">
            <HiOutlineCpuChip className="h-5 w-5 shrink-0 text-blue-200" />
            <div className="text-xs">
              <p className="font-semibold text-white">Strict RAG Grounding</p>
              <p className="text-violet-100">Questions derived only from PDF</p>
            </div>
          </div>
          <div className="flex items-center gap-3 rounded-xl bg-white/10 px-4 py-3 backdrop-blur-sm">
            <HiOutlineCheckBadge className="h-5 w-5 shrink-0 text-emerald-200" />
            <div className="text-xs">
              <p className="font-semibold text-white">Secure Evaluation</p>
              <p className="text-violet-100">Server-side answer keys & explanations</p>
            </div>
          </div>
        </div>
      </section>

      <PdfUploadCard
        selectedFile={selectedFile}
        onSelectFile={onSelectFile}
        onUpload={onUpload}
        isUploading={isUploading}
        isProcessing={isProcessing}
        validationError={validationError}
        setValidationError={setValidationError}
      />

      <ProcessingStatusCard
        status={processingStatus}
        progress={processingProgress}
        documentInfo={documentInfo}
        errorMessage={processingError}
      />

      <QuizGenerationCard
        canGenerate={canGenerateQuiz}
        isGenerating={isGeneratingQuiz}
        generationError={generationError}
        onGenerate={onGenerateQuiz}
      />
    </div>
  );
}
