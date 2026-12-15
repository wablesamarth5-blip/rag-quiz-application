import { useEffect, useRef, useState } from 'react';
import Navbar from './components/Navbar';
import HomePage from './pages/HomePage';
import QuizPage from './pages/QuizPage';
import ResultsPage from './pages/ResultsPage';
import {
  extractErrorMessage,
  generateQuiz,
  getDocumentStatus,
  getHealth,
  submitQuiz,
  uploadPdf,
} from './services/api';

const TERMINAL_STATUSES = new Set(['Processing completed', 'Error']);

export default function App() {
  const [health, setHealth] = useState(null);
  const [view, setView] = useState('home'); // 'home' | 'quiz' | 'results'

  // Upload & processing state
  const [selectedFile, setSelectedFile] = useState(null);
  const [validationError, setValidationError] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const [documentId, setDocumentId] = useState(null);
  const [documentInfo, setDocumentInfo] = useState(null);
  const [processingStatus, setProcessingStatus] = useState('Waiting for upload');
  const [processingProgress, setProcessingProgress] = useState(0);
  const [processingError, setProcessingError] = useState('');

  // Quiz generation state
  const [isGeneratingQuiz, setIsGeneratingQuiz] = useState(false);
  const [generationError, setGenerationError] = useState('');

  // Active quiz & answers
  const [quiz, setQuiz] = useState(null);
  const [answers, setAnswers] = useState({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState('');

  // Results
  const [results, setResults] = useState(null);
  const [isRetaking, setIsRetaking] = useState(false);
  const [retakeError, setRetakeError] = useState('');

  const pollTimerRef = useRef(null);

  const stopPolling = () => {
    if (pollTimerRef.current) {
      clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }
  };

  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch(() => setHealth({ status: 'degraded', gemini_configured: false }));
    return () => stopPolling();
  }, []);

  const startPollingStatus = (docId) => {
    stopPolling();

    const poll = async () => {
      try {
        const statusData = await getDocumentStatus(docId);
        setDocumentInfo(statusData);
        setProcessingStatus(statusData.status);
        setProcessingProgress(statusData.progress);

        if (statusData.status === 'Error') {
          setProcessingError(statusData.error || 'Document processing failed.');
          stopPolling();
        } else if (TERMINAL_STATUSES.has(statusData.status)) {
          stopPolling();
        }
      } catch (err) {
        setProcessingStatus('Error');
        setProcessingError(extractErrorMessage(err, 'Failed to fetch processing status.'));
        stopPolling();
      }
    };

    poll();
    pollTimerRef.current = setInterval(poll, 550);
  };

  const handleUpload = async () => {
    if (!selectedFile) return;

    stopPolling();
    setValidationError('');
    setProcessingError('');
    setGenerationError('');
    setIsUploading(true);
    setProcessingStatus('Uploading');
    setProcessingProgress(10);
    setDocumentId(null);
    setDocumentInfo({
      filename: selectedFile.name,
      file_size: selectedFile.size,
    });

    try {
      const response = await uploadPdf(selectedFile, (pct) => {
        setProcessingProgress(Math.max(10, Math.min(20, Math.round(pct * 0.2))));
      });
      setDocumentId(response.document_id);
      setProcessingStatus(response.status);
      startPollingStatus(response.document_id);
    } catch (err) {
      setProcessingStatus('Error');
      setProcessingProgress(0);
      setProcessingError(extractErrorMessage(err, 'Failed to upload PDF.'));
    } finally {
      setIsUploading(false);
    }
  };

  const handleGenerateQuiz = async () => {
    if (!documentId || processingStatus !== 'Processing completed') return;
    setGenerationError('');
    setIsGeneratingQuiz(true);

    try {
      const quizData = await generateQuiz(documentId);
      setQuiz(quizData);
      setAnswers({});
      setSubmitError('');
      setResults(null);
      setView('quiz');
    } catch (err) {
      setGenerationError(
        extractErrorMessage(err, 'Unable to generate quiz. Please try again.')
      );
    } finally {
      setIsGeneratingQuiz(false);
    }
  };

  const handleSelectAnswer = (questionId, optionKey) => {
    if (isSubmitting) return;
    setAnswers((prev) => ({ ...prev, [questionId]: optionKey }));
  };

  const handleSubmitQuiz = async () => {
    if (!quiz || isSubmitting) return;
    setSubmitError('');
    setIsSubmitting(true);

    try {
      const evalResult = await submitQuiz(quiz.quiz_id, answers);
      setResults(evalResult);
      setView('results');
    } catch (err) {
      setSubmitError(extractErrorMessage(err, 'Failed to submit quiz answers.'));
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleRetakeQuiz = async () => {
    if (!documentId || isRetaking) return;
    setRetakeError('');
    setIsRetaking(true);

    try {
      const freshQuiz = await generateQuiz(documentId);
      setQuiz(freshQuiz);
      setAnswers({});
      setSubmitError('');
      setResults(null);
      setView('quiz');
    } catch (err) {
      setRetakeError(extractErrorMessage(err, 'Failed to generate a new quiz.'));
    } finally {
      setIsRetaking(false);
    }
  };

  const handleResetAll = () => {
    stopPolling();
    setView('home');
    setSelectedFile(null);
    setValidationError('');
    setIsUploading(false);
    setDocumentId(null);
    setDocumentInfo(null);
    setProcessingStatus('Waiting for upload');
    setProcessingProgress(0);
    setProcessingError('');
    setIsGeneratingQuiz(false);
    setGenerationError('');
    setQuiz(null);
    setAnswers({});
    setIsSubmitting(false);
    setSubmitError('');
    setResults(null);
    setRetakeError('');
  };

  const isProcessing =
    !TERMINAL_STATUSES.has(processingStatus) &&
    processingStatus !== 'Waiting for upload';

  const activeNavStep =
    view === 'results'
      ? 'results'
      : view === 'quiz'
      ? 'quiz'
      : processingStatus === 'Waiting for upload'
      ? 'upload'
      : 'process';

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Navbar activeStep={activeNavStep} health={health} onReset={handleResetAll} />

      <main className="mx-auto max-w-5xl px-4 py-8 sm:px-6">
        {view === 'home' && (
          <HomePage
            selectedFile={selectedFile}
            onSelectFile={setSelectedFile}
            onUpload={handleUpload}
            isUploading={isUploading}
            isProcessing={isProcessing}
            validationError={validationError}
            setValidationError={setValidationError}
            processingStatus={processingStatus}
            processingProgress={processingProgress}
            documentInfo={documentInfo}
            processingError={processingError}
            canGenerateQuiz={processingStatus === 'Processing completed'}
            isGeneratingQuiz={isGeneratingQuiz}
            generationError={generationError}
            onGenerateQuiz={handleGenerateQuiz}
          />
        )}

        {view === 'quiz' && quiz && (
          <QuizPage
            quiz={quiz}
            answers={answers}
            onSelectAnswer={handleSelectAnswer}
            onSubmitQuiz={handleSubmitQuiz}
            isSubmitting={isSubmitting}
            submitError={submitError}
          />
        )}

        {view === 'results' && results && (
          <ResultsPage
            results={results}
            onRetakeQuiz={handleRetakeQuiz}
            onUploadNew={handleResetAll}
            isRetaking={isRetaking}
            retakeError={retakeError}
          />
        )}
      </main>
    </div>
  );
}
