import DetailsPanel from "../components/DetailsPanel";
import FindingsPanel from "../components/FindingsPanel";
import ProductsOverview from "../components/ProductsOverview";
import QuestionsPanel from "../components/QuestionsPanel";
import ResumeHero from "../components/ResumeHero";
import SummaryPanel from "../components/SummaryPanel";
import UploadPanel from "../components/UploadPanel";
import useResumeAnalysis from "../hooks/useResumeAnalysis";
import useDocumentTitle from "../../../shared/hooks/useDocumentTitle";


export default function Home() {
  useDocumentTitle("Home | Resume Analyzer");

  const {
    apiStatus,
    error,
    isSubmitting,
    report,
    selectedFile,
    setSelectedFile,
    statusLabel,
    submitAnalysis
  } = useResumeAnalysis();

  async function handleSubmit(event) {
    event.preventDefault();
    await submitAnalysis();
  }

  function handleFileChange(event) {
    setSelectedFile(event.target.files?.[0] || null);
  }

  return (
    <>
      <ResumeHero />
      <ProductsOverview apiStatus={apiStatus} />

      <main className="dashboard">
        <UploadPanel
          error={error}
          isSubmitting={isSubmitting}
          onFileChange={handleFileChange}
          onSubmit={handleSubmit}
          selectedFile={selectedFile}
          statusLabel={statusLabel}
        />
        <SummaryPanel report={report} />
        <FindingsPanel findings={report.findings} />
        <DetailsPanel report={report} />
        <QuestionsPanel questions={report.ai_questions} />
      </main>
    </>
  );
}
