import { useEffect, useMemo, useState } from "react";

import DetailsPanel from "../components/DetailsPanel";
import FindingsPanel from "../components/FindingsPanel";
import ProductsOverview from "../components/ProductsOverview";
import QuestionsPanel from "../components/QuestionsPanel";
import ResumeHero from "../components/ResumeHero";
import SummaryPanel from "../components/SummaryPanel";
import UploadPanel from "../components/UploadPanel";
import { analyzeResume, getApiStatus } from "../services/api";
import useDocumentTitle from "../../../shared/hooks/useDocumentTitle";
import { createEmptyReport, getStatusLabel } from "../../../shared/utils/report";


export default function Home() {
  useDocumentTitle("Home | Resume Analyzer");

  // Track the resume file selected for analysis.
  const [selectedFile, setSelectedFile] = useState(null);

  // Track in-flight request state for the dashboard.
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Track any API error message.
  const [error, setError] = useState("");

  // Keep the latest backend report available for all dashboard panels.
  const [report, setReport] = useState(() => createEmptyReport());

  // Show a lightweight backend health message near the top of the page.
  const [apiStatus, setApiStatus] = useState("Checking backend status...");

  const statusLabel = useMemo(
    () => getStatusLabel(error, isSubmitting, report.confidence),
    [error, isSubmitting, report.confidence]
  );

  useEffect(() => {
    let isMounted = true;

    async function loadApiStatus() {
      try {
        const payload = await getApiStatus();
        if (isMounted) {
          setApiStatus(payload.message || "Backend reachable");
        }
      } catch (requestError) {
        if (isMounted) {
          setApiStatus("Backend is not reachable right now.");
        }
      }
    }

    loadApiStatus();

    return () => {
      isMounted = false;
    };
  }, []);

  async function handleSubmit(event) {
    event.preventDefault();

    if (!selectedFile) {
      setError("Please choose a resume file before running the analysis.");
      return;
    }

    setIsSubmitting(true);
    setError("");

    try {
      const payload = await analyzeResume(selectedFile);
      setReport(payload.report);
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "The analyzer could not be reached. Please try again."
      );
    } finally {
      setIsSubmitting(false);
    }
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
